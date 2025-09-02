"""
Business logic for the URL shortener.

The `UrlService` class encapsulates all operations required to create,
retrieve and manage shortened URLs.  It interacts with MongoDB for
persistence, Redis for caching and FastAPI for dependency injection.  By
decoupling the core logic into a service class, the API layer remains thin
and testable.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as redis
from pymongo import ReturnDocument

from ..core.config import settings
from ..utils import base62, domain_filter, qr, ip_geolocation
from ..models.url import URLDocument
from ..models.analytics import ClickEvent


class UrlService:
    """Service for handling URL shortening, lookup and analytics."""

    def __init__(self, db: AsyncIOMotorDatabase, cache: redis.Redis) -> None:
        self.db = db
        self.cache = cache
        self.counter_coll = db[settings.counter_collection]
        self.urls_coll = db[settings.urls_collection]
        self.analytics_coll = db[settings.analytics_collection]

    async def _generate_slug(self) -> str:
        """Atomically increment the counter and generate a base62 slug."""
        counter_doc = await self.counter_coll.find_one_and_update(
            {"_id": settings.counter_name},
            {"$inc": {"value": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if not counter_doc or "value" not in counter_doc:
            raise HTTPException(status_code=500, detail="Failed to generate slug")
        counter_value: int = counter_doc["value"]
        slug = base62.encode(counter_value)
        return slug

    async def create_short_url(
        self,
        target_url: str,
        custom_alias: Optional[str] = None,
        expires_in_days: Optional[int] = None,
        generate_qr: bool = False,
    ) -> Dict[str, Any]:
        """Create a new shortened URL.

        Args:
            target_url: The URL to shorten.
            custom_alias: Optional custom slug provided by the user.  Must be
                alphanumeric (case‑sensitive) and unique.
            expires_in_days: Optional number of days before the short URL
                expires.  Defaults to `settings.default_expiry_days`.
            generate_qr: Whether to include a base64‑encoded QR code in the
                response.

        Returns:
            A dictionary containing the slug, short URL, original URL,
            expiration timestamp and optionally QR code.

        Raises:
            HTTPException: If the custom alias is already in use or the
                target URL belongs to a blocked domain.
        """
        # Check the target URL against a spam/malware domain list
        if domain_filter.is_blocked(target_url):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The domain of the provided URL is blocked",
            )

        # Determine the expiry timestamp
        now = datetime.now(timezone.utc)
        if expires_in_days:
            expires_at = now + timedelta(days=expires_in_days)
        else:
            expires_at = now + timedelta(days=settings.default_expiry_days)

        # Use custom alias if provided
        if custom_alias:
            slug = custom_alias
            # Ensure slug only contains allowed characters
            if not slug.isalnum():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Custom alias must be alphanumeric",
                )
            # Check if slug already exists
            existing = await self.urls_coll.find_one({"slug": slug})
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Custom alias is already in use",
                )
        else:
            slug = await self._generate_slug()

        # Construct the document
        doc: Dict[str, Any] = {
            "slug": slug,
            "target_url": target_url,
            "created_at": now,
            "expires_at": expires_at,
            "custom_alias": custom_alias,
            "click_count": 0,
        }
        # Insert into MongoDB
        try:
            await self.urls_coll.insert_one(doc)
        except Exception as exc:
            # In rare cases there could be a race condition on custom alias
            raise HTTPException(status_code=500, detail="Failed to save short URL") from exc

        # Cache the mapping in Redis with TTL
        ttl = int((expires_at - now).total_seconds())
        try:
            await self.cache.setex(f"url:{slug}", ttl, target_url)
        except Exception:
            # Caching is best effort; ignore errors
            pass

        short_url = f"{settings.base_url.rstrip('/')}/{slug}"
        response: Dict[str, Any] = {
            "slug": slug,
            "short_url": short_url,
            "target_url": target_url,
            "expires_at": expires_at,
        }
        if generate_qr:
            # Generate a base64‑encoded QR code; FastAPI will encode bytes to
            # base64 automatically when returning the JSON
            try:
                import base64
                qr_bytes = qr.generate_qr_code(short_url)
                response["qr_code"] = base64.b64encode(qr_bytes).decode()
            except Exception:
                # ignore QR generation failures
                response["qr_code"] = None
        return response

    async def resolve_slug(self, slug: str) -> str:
        """Resolve a slug to its original URL, consulting Redis first.

        Args:
            slug: The slug to resolve.

        Returns:
            The original URL.

        Raises:
            HTTPException: If the slug does not exist or has expired.
        """
        # Check cache
        try:
            cached = await self.cache.get(f"url:{slug}")
            if cached:
                return cached
        except Exception:
            cached = None  # ignore cache errors

        # Fetch from MongoDB
        doc = await self.urls_coll.find_one({"slug": slug})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slug not found")
        # Check expiration
        expires_at: Optional[datetime] = doc.get("expires_at")
        if expires_at and expires_at < datetime.now(timezone.utc):
            # Delete from DB and cache
            await self.urls_coll.delete_one({"slug": slug})
            try:
                await self.cache.delete(f"url:{slug}")
            except Exception:
                pass
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="Short URL has expired")
        # Cache the mapping with TTL
        if expires_at:
            ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
        else:
            ttl = 24 * 3600  # cache for one day if no expiry set (shouldn't happen)
        try:
            await self.cache.setex(f"url:{slug}", ttl, doc["target_url"])
        except Exception:
            pass
        return doc["target_url"]

    async def record_click(self, slug: str, request) -> None:
        """Record a click event for analytics.

        Args:
            slug: The slug that was clicked.
            request: The incoming FastAPI request.
        """
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        referer = request.headers.get("referer")
        # Geolocation lookup (best effort)
        location = None
        try:
            location = await ip_geolocation.lookup_ip(ip_address)
        except Exception:
            location = None
        event = ClickEvent(
            slug=slug,
            timestamp=datetime.now(timezone.utc),
            ip=ip_address,
            user_agent=user_agent,
            referer=referer,
            location=location,
        )
        # Insert analytics event
        try:
            await self.analytics_coll.insert_one(event.dict())
        except Exception:
            pass
        # Increment click count on the URL document
        try:
            await self.urls_coll.update_one({"slug": slug}, {"$inc": {"click_count": 1}})
        except Exception:
            pass

    async def get_url_info(self, slug: str) -> URLDocument:
        """Retrieve metadata about a shortened URL."""
        doc = await self.urls_coll.find_one({"slug": slug})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slug not found")
        # Convert to Pydantic model
        return URLDocument(**doc)

    async def get_analytics(self, slug: str, limit: int = 100) -> Dict[str, Any]:
        """Fetch analytics events for a slug.

        Args:
            slug: The slug to retrieve analytics for.
            limit: The maximum number of events to return.

        Returns:
            A dictionary with the total click count and a list of recent events.
        """
        # Fetch total clicks from URL document
        doc = await self.urls_coll.find_one({"slug": slug}, {"click_count": 1})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slug not found")
        total_clicks: int = doc.get("click_count", 0)
        # Fetch recent analytics events
        cursor = (
            self.analytics_coll.find({"slug": slug})
            .sort("timestamp", -1)
            .limit(limit)
        )
        events: List[Dict[str, Any]] = []
        async for event in cursor:
            events.append(event)
        # Convert to Pydantic for consistent JSON serialisation
        from ..schemas.url import AnalyticsEvent

        event_models = [AnalyticsEvent(**e) for e in events]
        return {
            "slug": slug,
            "total_clicks": total_clicks,
            "events": event_models,
        }