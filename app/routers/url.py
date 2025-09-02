"""
API routes for the URL shortener.

This router exposes endpoints for shortening URLs, resolving slugs,
fetching metadata and analytics, and generating QR codes.  It also serves
a minimal HTML form at the root path for manual testing.
"""

from __future__ import annotations

import base64
from typing import Optional

from fastapi import APIRouter, Depends, BackgroundTasks, Request, Response, status
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse, StreamingResponse
from fastapi.exceptions import HTTPException

from ..schemas import url as schemas
from ..services.url_service import UrlService
from ..core.dependencies import get_url_service

import io  # used for QR streaming


router = APIRouter()


@router.post(
    "/api/shorten",
    response_model=schemas.ShortenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Shorten a long URL",
    tags=["urls"],
)
async def shorten_url(
    payload: schemas.ShortenRequest,
    url_service: UrlService = Depends(get_url_service),
) -> schemas.ShortenResponse:
    """Create a new short URL.

    Accepts a JSON body with the long URL and optional custom alias and expiry.
    Returns the generated slug, full short URL, original URL, expiry and
    optionally a QR code.
    """
    data = await url_service.create_short_url(
        target_url=str(payload.url),
        custom_alias=payload.custom_alias,
        expires_in_days=payload.expires_in_days,
        generate_qr=False,
    )
    return schemas.ShortenResponse(**data)


@router.get(
    "/{slug}",
    include_in_schema=False,
)
async def redirect_slug(
    slug: str,
    request: Request,
    background_tasks: BackgroundTasks,
    url_service: UrlService = Depends(get_url_service),
) -> Response:
    """Redirect to the original URL for the given slug.

    This endpoint is deliberately excluded from the OpenAPI schema because it
    overlaps with `/api` paths.  It performs a lookup in Redis/MongoDB and
    returns an HTTP 307 redirect.  Click analytics are recorded
    asynchronously.
    """
    target_url = await url_service.resolve_slug(slug)
    # Record click in the background
    background_tasks.add_task(url_service.record_click, slug, request)
    return RedirectResponse(url=target_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


@router.get(
    "/api/info/{slug}",
    response_model=schemas.URLInfo,
    status_code=status.HTTP_200_OK,
    tags=["urls"],
    summary="Get information about a shortened URL",
)
async def get_url_info(
    slug: str,
    url_service: UrlService = Depends(get_url_service),
) -> schemas.URLInfo:
    """Return metadata about the specified slug.

    Includes the original URL, creation and expiration timestamps, and total
    click count.
    """
    doc = await url_service.get_url_info(slug)
    from ..core.config import settings
    # Build the full short URL from the slug and base URL
    short_url = f"{settings.base_url.rstrip('/')}/{doc.slug}"
    return schemas.URLInfo(
        slug=doc.slug,
        short_url=short_url,
        target_url=doc.target_url,
        created_at=doc.created_at,
        expires_at=doc.expires_at,
        click_count=doc.click_count,
    )


@router.get(
    "/api/qr/{slug}",
    responses={200: {"content": {"image/png": {}}}},
    tags=["urls"],
    summary="Generate a QR code for a short URL",
)
async def get_qr_code(
    slug: str,
    url_service: UrlService = Depends(get_url_service),
) -> StreamingResponse:
    """Return a QR code PNG image for the specified slug."""
    # Resolve slug to ensure it exists
    target_url = await url_service.resolve_slug(slug)
    # Build the short URL
    from ..core.config import settings

    short_url = f"{settings.base_url.rstrip('/')}/{slug}"
    from ..utils.qr import generate_qr_code
    img_bytes = generate_qr_code(short_url)
    return StreamingResponse(io.BytesIO(img_bytes), media_type="image/png")


@router.get(
    "/api/analytics/{slug}",
    response_model=schemas.AnalyticsResponse,
    tags=["analytics"],
    summary="Fetch click analytics for a slug",
)
async def get_analytics(
    slug: str,
    limit: int = 100,
    url_service: UrlService = Depends(get_url_service),
) -> schemas.AnalyticsResponse:
    """Return recent analytics events and total click count."""
    data = await url_service.get_analytics(slug, limit=limit)
    # Convert events to response model
    return schemas.AnalyticsResponse(
        slug=data["slug"],
        total_clicks=data["total_clicks"],
        events=data["events"],
    )


@router.get(
    "/",
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def index() -> HTMLResponse:
    """Serve a minimal HTML form for manual testing."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>URL Shortener</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 2rem; }
            form { margin-bottom: 2rem; }
            input[type=text] { width: 400px; padding: 0.5rem; }
            button { padding: 0.5rem 1rem; }
            .result { margin-top: 1rem; }
        </style>
    </head>
    <body>
        <h1>URL Shortener</h1>
        <form id="shorten-form">
            <input type="text" id="url" placeholder="Enter a long URL" required />
            <input type="text" id="custom" placeholder="Custom alias (optional)" />
            <button type="submit">Shorten</button>
        </form>
        <div id="output" class="result"></div>
        <script>
        const form = document.getElementById('shorten-form');
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const url = document.getElementById('url').value;
            const custom = document.getElementById('custom').value;
            const body = { url };
            if (custom) body.custom_alias = custom;
            const resp = await fetch('/api/shorten', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            const data = await resp.json();
            if (resp.ok) {
                document.getElementById('output').innerHTML =
                    `<p><strong>Short URL:</strong> <a href="${data.short_url}">${data.short_url}</a></p>`;
            } else {
                document.getElementById('output').innerHTML =
                    `<p style="color:red;">Error: ${data.detail}</p>`;
            }
        });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)