"""
Database and cache connection management.

This module provides global connection objects for MongoDB and Redis and helper
functions to initialise and close those connections.  During application
startup FastAPI will call `connect_to_mongo` and `connect_to_redis`, and on
shutdown it will call `close_mongo_connection` and `close_redis_connection`.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import redis.asyncio as redis
from pymongo import ReturnDocument

from .config import settings

# Global variables for database and cache connections.  They are set during
# application startup.  Access them via `get_mongodb()` and
# `get_redis()` rather than importing directly.
mongo_client: Optional[AsyncIOMotorClient] = None
mongodb: Optional[AsyncIOMotorDatabase] = None
redis_client: Optional[redis.Redis] = None


async def connect_to_mongo() -> None:
    """Establish a connection to MongoDB and initialise collections.

    This function creates the global `mongo_client` and `mongodb` objects.
    It also ensures that the slug counter document exists and indexes are
    created on the URL collection for uniqueness and expiration.
    """
    global mongo_client, mongodb
    mongo_client = AsyncIOMotorClient(settings.mongo_uri)
    mongodb = mongo_client[settings.mongo_db]
    # Initialise the counter document if it doesn't exist
    counters = mongodb[settings.counter_collection]
    await counters.update_one(
        {"_id": settings.counter_name},
        {"$setOnInsert": {"value": 1}},
        upsert=True,
    )
    # Create indexes on the URLs collection: unique slug and TTL on expiration
    urls = mongodb[settings.urls_collection]
    await urls.create_index("slug", unique=True)
    # TTL index: documents expire when `expires_at` is reached; MongoDB will
    # automatically delete expired documents.  0 means expire exactly at
    # `expires_at`.
    await urls.create_index("expires_at", expireAfterSeconds=0)
    # Index for quick lookup by target URL (optional).  Not unique because
    # multiple slugs may point to the same target.
    await urls.create_index("target_url")
    # Index for click count (optional).  This isn't strictly necessary but
    # helps when sorting or aggregating.
    await urls.create_index("click_count")


async def connect_to_redis() -> None:
    """Establish a connection to Redis using the configured URI."""
    global redis_client
    redis_client = redis.from_url(settings.redis_uri, decode_responses=True)


async def close_mongo_connection() -> None:
    """Close the MongoDB connection."""
    global mongo_client
    if mongo_client:
        mongo_client.close()
        mongo_client = None


async def close_redis_connection() -> None:
    """Close the Redis connection."""
    global redis_client
    if redis_client:
        try:
            await redis_client.close()
        except Exception:
            # Redis closing isn't critical; ignore errors during shutdown
            pass
        redis_client = None


def get_mongodb() -> AsyncIOMotorDatabase:
    """Return the active MongoDB database.

    Raises:
        RuntimeError: if the database has not been initialised.
    """
    if not mongodb:
        raise RuntimeError("MongoDB has not been initialised; call connect_to_mongo() first.")
    return mongodb


def get_redis() -> redis.Redis:
    """Return the active Redis client.

    Raises:
        RuntimeError: if the cache has not been initialised.
    """
    if not redis_client:
        raise RuntimeError("Redis has not been initialised; call connect_to_redis() first.")
    return redis_client