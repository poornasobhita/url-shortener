"""
Configuration module for the URL shortener.

This file defines the application settings using Pydantic's `BaseSettings`.  Settings
can be configured via environment variables or an optional `.env` file.  The
`Settings` object is instantiated once at import time and shared throughout the
application.
"""

from functools import lru_cache
from typing import Optional
from pydantic import BaseSettings, AnyHttpUrl, Field


class Settings(BaseSettings):
    """Application configuration loaded from environment variables.

    Attributes:
        mongo_uri: Connection string for MongoDB.  Defaults to the local
            `mongo` service when running via docker‑compose.
        mongo_db: Name of the MongoDB database to use.
        redis_uri: Connection string for Redis.
        base_url: Publicly accessible base URL used when constructing short URLs.
        default_expiry_days: Number of days after which a shortened URL expires
            by default when no explicit expiry is provided.
        rate_limit: Rate limit string in the format accepted by `fastapi‑limiter`.
        counter_collection: Name of the MongoDB collection storing counters.
        urls_collection: Name of the collection storing URL mappings.
        analytics_collection: Collection storing click analytics.
        counter_name: Document key used within the counters collection for the
            slug counter.
    """

    mongo_uri: str = Field("mongodb://mongo:27017", env="MONGO_URI")
    mongo_db: str = Field("url_shortener", env="MONGO_DB")
    redis_uri: str = Field("redis://redis:6379/0", env="REDIS_URI")
    base_url: AnyHttpUrl = Field("http://localhost:8000", env="BASE_URL")
    default_expiry_days: int = Field(365, env="DEFAULT_EXPIRY_DAYS")
    rate_limit: str = Field("10/minute", env="RATE_LIMIT")

    counter_collection: str = "counters"
    urls_collection: str = "urls"
    analytics_collection: str = "analytics"
    counter_name: str = "url_counter"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Return a cached instance of Settings.

    Pydantic's BaseSettings reads environment variables at instantiation time.  By
    using `lru_cache` we ensure the settings are created only once and reused.
    """
    return Settings()


settings: Settings = get_settings()