"""
Dependency injection helpers for FastAPI.

These functions return instances of services or clients.  They are used
with `fastapi.Depends` to inject resources into route handlers.
"""

from fastapi import Depends

from .database import get_mongodb, get_redis
from ..services.url_service import UrlService


def get_url_service() -> UrlService:
    """Return an instance of `UrlService` using the global database and cache."""
    db = get_mongodb()
    cache = get_redis()
    return UrlService(db, cache)