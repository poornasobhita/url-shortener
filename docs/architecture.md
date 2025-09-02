# Architecture

This document details the architecture of the planet‑scale URL shortener and
explains how it achieves scalability, reliability and collision avoidance.

## Components

The system consists of several cooperating components:

| Component      | Purpose |
|---------------|---------|
| **API Server** | Handles HTTP requests (shorten, redirect, analytics).  Built with FastAPI and runs asynchronously. |
| **MongoDB**    | Stores URL mappings, counters and analytics.  Uses a sharded cluster to scale writes and queries horizontally. |
| **Redis**      | Caches slug→URL mappings for fast redirects and stores rate limiting tokens. |
| **Counter**    | A document in MongoDB that maintains an ever‑increasing integer used to generate unique slugs.  Increment operations are atomic. |
| **Client**     | Any consumer of the API: web browsers, mobile apps, backend services. |

### Sequence of Operations

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Redis
    participant Mongo

    Client->>API: POST /api/shorten
    API->>Mongo: Check counter and insert document
    Mongo-->>API: Confirmation
    API->>Redis: Cache slug->URL with TTL
    Redis-->>API: OK
    API-->>Client: Return slug and short URL

    Client->>API: GET /{slug}
    API->>Redis: Get slug
    alt Cache hit
        Redis-->>API: URL
        API->>Client: 307 Redirect
        API->>Mongo: Record click (async)
    else Cache miss
        Redis-->>API: nil
        API->>Mongo: Find slug
        Mongo-->>API: Document
        API->>Redis: Cache slug->URL
        API->>Client: 307 Redirect
        API->>Mongo: Record click (async)
    end
```

### Collision Avoidance

To ensure that no two slugs map to different URLs, the system uses a single
counter stored in MongoDB.  Each time a new short URL is created without a
custom alias, the counter document is incremented atomically using
`findOneAndUpdate` with `$inc`.  The resulting integer is then encoded as a
Base62 string.  Because the counter only ever increases and the increment
operation is atomic, each slug is guaranteed to be unique.

For custom aliases, the API checks if the desired slug already exists; if so
it returns a `409 Conflict` error.  Custom aliases can be arbitrarily long
alphanumeric strings but should remain reasonably short for usability.

### Caching Strategy

The API uses Redis as a cache for slug lookups.  When a slug is resolved for
the first time, it is stored in Redis with a TTL equal to its remaining
lifespan (difference between `expires_at` and the current time).  Subsequent
lookups hit Redis directly, bypassing MongoDB and reducing latency.  Cache
entries expire automatically when their underlying URL has expired.

Rate limiting also uses Redis.  Each client IP is given a fixed number of
tokens per minute (configurable via `RATE_LIMIT`).  Requests that exceed
this limit return a `429 Too Many Requests` response.

### Analytics

Every redirect triggers an asynchronous logging operation.  A `ClickEvent`
document is inserted into the `analytics` collection containing the slug,
timestamp, IP address, user agent, referer and (best‑effort) geolocation.  A
counter in the URL document (`click_count`) is also incremented for quick
retrieval.  Analytics data can be queried via the `/api/analytics/{slug}`
endpoint.

### Sharding and High Availability

To reach planet‑scale, the MongoDB deployment should be a sharded cluster.
Each shard owns a range of counter values.  When the counter nears the end
of a shard’s range, a new range is allocated on another shard.  Alternatively,
multiple independent counters can be maintained and their values interleaved
(e.g. even numbers on shard A, odd on shard B).  This allows horizontal
scaling of write throughput.

Redis should be deployed in clustered mode with persistence enabled.  For
global low latency, place caches in multiple regions and use a CDN to
terminate TLS and forward requests to the nearest API instance.  Use
consistent hashing on the slug to route requests to the appropriate region
when necessary.

### Abuse Prevention

The service includes a small in‑memory list of blocked domains to prevent
malware and spam links from being shortened.  In production, integrate with
external threat feeds (e.g. Google Safe Browsing) and implement captcha and
API key authentication.  Rate limiting helps mitigate abuse by limiting the
number of shorten operations per IP per minute.