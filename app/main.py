"""
FastAPI application entry point.

This module constructs the FastAPI application, registers routers and
configures startup and shutdown events.  It also initialises the rate
limiting middleware and CORS settings.  The application will connect to
MongoDB and Redis on startup and close those connections on shutdown.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_limiter import FastAPILimiter

from .core.config import settings
from .core.database import (
    connect_to_mongo,
    connect_to_redis,
    close_mongo_connection,
    close_redis_connection,
    get_redis,
)
from .routers.url import router as url_router


def create_app() -> FastAPI:
    """Application factory for the URL shortener."""
    app = FastAPI(
        title="Planet‑Scale URL Shortener",
        description="A production‑ready, distributed URL shortener built with FastAPI, MongoDB and Redis.",
        version="0.1.0",
    )

    # CORS settings (customise allowed origins as needed)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    async def on_startup() -> None:
        # Connect to MongoDB and Redis
        await connect_to_mongo()
        await connect_to_redis()
        # Initialise the rate limiter with the Redis client
        try:
            redis = get_redis()
            await FastAPILimiter.init(redis)
        except Exception:
            # If rate limiter initialisation fails, the API will still run
            pass

    @app.on_event("shutdown")
    async def on_shutdown() -> None:
        await close_mongo_connection()
        await close_redis_connection()

    # Register routers
    app.include_router(url_router)

    return app


app = create_app()