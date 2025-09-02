# API Documentation

This document describes the HTTP API exposed by the URL shortener.  All
endpoints return JSON responses except where noted.  The base URL of the
service is referred to as **`BASE_URL`** (e.g. `http://localhost:8000`).

For an interactive, auto‑generated specification, open `/docs` on a running
instance of the service.

## Endpoints

### Shorten a URL

* **Endpoint**: `POST /api/shorten`
* **Description**: Create a new short URL.
* **Request Body**:
  * `url` (string, required) – the long URL to shorten.
  * `custom_alias` (string, optional) – an alphanumeric slug chosen by the
    caller.  Must be unique.
  * `expires_in_days` (integer, optional) – number of days before the
    shortened URL expires (1–3650).  Defaults to the server’s configured
    expiry.
* **Response** (201 Created):
  ```json
  {
    "slug": "abc123",
    "short_url": "http://localhost:8000/abc123",
    "target_url": "https://example.com/a/very/long/path",
    "expires_at": "2025-09-02T12:34:56.789Z",
    "qr_code": null
  }
  ```
  The `qr_code` field is omitted unless QR code generation is enabled.
* **Errors**:
  * `400 Bad Request` – invalid input or blocked domain.
  * `409 Conflict` – custom alias already exists.

### Redirect

* **Endpoint**: `GET /{slug}`
* **Description**: Redirect to the original URL.  This endpoint returns an HTTP
  307 response with the `Location` header set to the target URL.
* **Path Parameters**:
  * `slug` – the unique identifier for the short URL.
* **Responses**:
  * `307 Temporary Redirect` – redirects to the original URL.
  * `404 Not Found` – slug not found.
  * `410 Gone` – slug has expired.

### Fetch URL Information

* **Endpoint**: `GET /api/info/{slug}`
* **Description**: Retrieve metadata about a shortened URL, including creation
  and expiry timestamps and click count.
* **Path Parameters**:
  * `slug` – the slug to look up.
* **Response** (200 OK):
  ```json
  {
    "slug": "abc123",
    "short_url": "http://localhost:8000/abc123",
    "target_url": "https://example.com/a/very/long/path",
    "created_at": "2025-09-02T12:00:00Z",
    "expires_at": "2025-12-31T12:00:00Z",
    "click_count": 42
  }
  ```
* **Errors**:
  * `404 Not Found` – slug not found.

### Generate QR Code

* **Endpoint**: `GET /api/qr/{slug}`
* **Description**: Return a PNG image of a QR code representing the short URL.
* **Responses**:
  * `200 OK` – returns an image/png payload.
  * `404 Not Found` – slug not found.

### Fetch Analytics

* **Endpoint**: `GET /api/analytics/{slug}`
* **Description**: Retrieve click analytics for the given slug.
* **Query Parameters**:
  * `limit` (integer, optional) – maximum number of events to return.  Defaults to 100.
* **Response** (200 OK):
  ```json
  {
    "slug": "abc123",
    "total_clicks": 42,
    "events": [
      {
        "timestamp": "2025-09-02T13:00:00Z",
        "ip": "203.0.113.1",
        "referer": "https://example.com",
        "user_agent": "Mozilla/5.0",
        "location": {
          "country": "India",
          "region": "Telangana",
          "city": "Hyderabad"
        }
      },
      { "…" }
    ]
  }
  ```
* **Errors**:
  * `404 Not Found` – slug not found.

### Root HTML Form

* **Endpoint**: `GET /`
* **Description**: A basic HTML form for testing the API manually.  Enter a long URL and an optional custom alias to generate a short URL.

## Rate Limiting

Endpoints can be rate limited using Redis.  By default the provided
implementation enforces a limit of **10 requests per minute per client IP** on
the `/api/shorten` endpoint.  The limit can be customised via the
`RATE_LIMIT` environment variable and by adding `RateLimiter` dependencies
within route definitions.