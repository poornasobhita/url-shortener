"""
Pydantic request and response schemas for the URL shortener API.

These schemas validate incoming JSON payloads and structure the JSON
responses returned by the API.  They do not necessarily match the internal
database models 1:1; instead they present a user‑friendly representation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict

from pydantic import BaseModel, AnyHttpUrl, Field


class ShortenRequest(BaseModel):
    """Request body for creating a shortened URL."""

    url: AnyHttpUrl = Field(..., description="The long URL to shorten")
    custom_alias: Optional[str] = Field(
        None, description="Optional custom slug (must be alphanumeric and unique)"
    )
    expires_in_days: Optional[int] = Field(
        None,
        ge=1,
        le=3650,
        description="Optional number of days after which the short URL expires",
    )


class ShortenResponse(BaseModel):
    """Response returned after creating a shortened URL."""

    slug: str = Field(..., description="Generated or custom slug")
    short_url: AnyHttpUrl = Field(..., description="Full short URL including base URL")
    target_url: AnyHttpUrl = Field(..., description="Original long URL")
    expires_at: Optional[datetime] = Field(
        None, description="When the short URL will expire (ISO 8601)"
    )
    qr_code: Optional[str] = Field(
        None,
        description="Optional base64‑encoded PNG QR code representing the short URL",
    )


class URLInfo(BaseModel):
    """Detailed information about a shortened URL."""

    slug: str
    short_url: AnyHttpUrl
    target_url: AnyHttpUrl
    created_at: datetime
    expires_at: Optional[datetime]
    click_count: int


class AnalyticsEvent(BaseModel):
    """Single analytics event returned in analytics API responses."""

    timestamp: datetime
    ip: Optional[str]
    referer: Optional[str]
    user_agent: Optional[str]
    location: Optional[Dict[str, str]]


class AnalyticsResponse(BaseModel):
    """Collection of analytics events for a slug."""

    slug: str
    total_clicks: int
    events: list[AnalyticsEvent]