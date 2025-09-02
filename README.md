# URL Shortener

This repository contains a production‑ready, planet‑scale URL shortener similar to [Bit.ly](https://bitly.com/).  It is built using **FastAPI**, **MongoDB**, **Redis**, and **Docker**, and is designed to handle billions of URLs with high throughput, low latency and horizontal scalability.  The service exposes a JSON HTTP API with full OpenAPI documentation, and includes optional features such as custom aliases, QR code generation, expirations and click analytics.

## 🧭 Project Structure

```
url‑shortener/
├── app/                 # Python package containing the web service
│   ├── main.py          # FastAPI application factory and router registration
│   ├── core/            # Configuration and startup code
│   ├── models/          # Database models and Pydantic schemas
│   ├── routers/         # API route definitions
│   ├── services/        # Business logic (slug generation, analytics, etc.)
│   └── utils/           # Helper modules (base62, QR codes, spam filters)
├── docker-compose.yml   # One‑click local deployment (API + MongoDB + Redis)
├── Dockerfile           # Container image for the API
├── requirements.txt     # Python dependencies
├── tests/               # Unit and integration tests
└── docs/                # Additional documentation (API, architecture)
```

## ✨ Features

This project implements the core features expected of a modern URL shortener and offers a foundation for further scaling and customization:

| Feature                                   | Description |
|-------------------------------------------|-------------|
| **URL shortening**                        | Convert long URLs into short, unique slugs using a Base62 encoded counter. Supports optional custom aliases and expiration times. |
| **Planet‑scale design**                   | Designed to handle billions of URLs through MongoDB sharding, horizontal scaling, and careful slug allocation. |
| **Collision avoidance**                   | Uses an atomic counter in the database to ensure each slug is globally unique.  Custom aliases are checked for conflicts. |
| **Fast redirects**                        | Uses Redis to cache popular slugs and includes optional CDN integration to serve redirects from edge locations. |
| **Analytics**                             | Records every click with timestamp, referrer, IP address, user agent and (optionally) geolocation.  Data can be queried via the API. |
| **Abuse prevention**                      | Contains a basic spam/malware domain filter and optional rate limiting to mitigate abuse.  Extendable to integrate with external threat feeds. |
| **Extensible API**                        | RESTful endpoints with JSON responses. Automatically documented using OpenAPI/Swagger. |
| **Simple UI (optional)**                  | A very simple HTML page is included for manual testing.  A full React frontend can be added easily. |
| **Dockerized deployment**                 | Includes `docker-compose.yml` to run the API, MongoDB and Redis with a single command.  Ready to deploy to any cloud platform. |
| **CI/CD ready**                           | Provides an example GitHub Actions workflow for linting, testing and building the Docker image. |

### Bonus Features

* **QR code generation** — The API can return a QR code (PNG) for any shortened URL.
* **Custom aliases** — Users may specify their own slug if it does not already exist.
* **Expiration times** — Optionally set an expiry date; expired slugs are purged automatically.
* **Multi‑region deployment guidance** — The README discusses strategies for distributing counters and data across multiple regions.

## 🛠️ Tech Stack & Justification

| Component     | Choice        | Rationale |
|---------------|--------------|-----------|
| **Language**  | Python 3.11  | Modern syntax, rich ecosystem, strong async support. |
| **Framework** | FastAPI      | Lightweight, asynchronous, built‑in OpenAPI docs, easy testing. |
| **Database**  | MongoDB      | Schema‑less flexibility, horizontal scalability via sharding, atomic counters for unique IDs. |
| **Cache**     | Redis        | In‑memory caching for low‑latency slug lookups and rate limiting. |
| **Container** | Docker       | Portable deployment; `docker-compose` orchestrates API, Mongo, and Redis. |
| **CI/CD**     | GitHub Actions | Lints, tests and builds the Docker image on push. |

Alternative stacks (e.g., Go/Fiber, Rust/Actix, PostgreSQL) can be swapped in; the architecture is layered to make such changes straightforward.

## 🏗️ Architecture

### High Level Design

1. **Request** – The client calls `POST /api/shorten` with the long URL and optional parameters (custom alias, expiry).  The API validates the input and checks against a spam/malware domain list.
2. **Slug generation** – The `UrlService` atomically increments a counter in MongoDB, encodes the number in Base62 and uses the result as the slug.  If a custom alias is provided, a uniqueness check is performed instead.
3. **Persistence** – The original URL, slug, creation timestamp, expiration and metadata are stored in MongoDB.  Frequently accessed slugs are cached in Redis with a TTL matching their expiry.
4. **Redirect** – Clients access `/{slug}`; the API looks up the slug in Redis first (cache‑aside).  On a hit, it returns a 307 redirect to the original URL.  On a miss, it queries MongoDB and updates the cache.  Click analytics are recorded asynchronously.
5. **Analytics** – Each redirect triggers an analytics event containing the slug, timestamp, referer, IP address, user agent and geolocation.  These events are stored in a separate collection.  Aggregations (e.g. total clicks per slug) are exposed via the API.
6. **Scaling** – MongoDB shards store different ranges of the counter, allowing independent write throughput.  Additional API instances connect to a shared Redis cluster for caching and rate limiting.

An architecture diagram and more details are available in [docs/architecture.md](docs/architecture.md).

## 🚀 Getting Started

### Prerequisites

* **Docker and Docker Compose** installed
* Optional: **Python 3.11** if running locally without Docker

### Quick Start with Docker

The simplest way to run the entire stack locally is via `docker-compose`.  This starts the API server, MongoDB and Redis.

```bash
git clone https://github.com/your‑username/url‑shortener.git
cd url‑shortener
cp .env.example .env  # customise environment variables
docker compose up --build
```

The API will be available at <http://localhost:8000>.  Open <http://localhost:8000/docs> to explore the Swagger UI.

### Running Without Docker

If you prefer to run directly on your host machine:

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

export MONGO_URI="mongodb://localhost:27017"
export REDIS_URI="redis://localhost:6379"
export BASE_URL="http://localhost:8000"

uvicorn app.main:app --reload --port 8000
```

You'll need a local MongoDB and Redis instance.  `brew install redis mongodb-community` on macOS or use the official Docker images.

## 📚 Documentation

* **API** – Detailed API documentation with request/response examples is available in [docs/api.md](docs/api.md) and automatically at `/docs` via Swagger.
* **Architecture** – Design decisions, scaling strategies, and diagrams are explained in [docs/architecture.md](docs/architecture.md).
* **Testing** – Run `pytest -q` to execute unit and integration tests.

## ✅ Development Practices

* **Clean Architecture** – Business logic is isolated in service classes (`app/services`) and routes simply orchestrate requests and responses.
* **Asynchronous I/O** – The API uses asynchronous drivers for MongoDB (`motor`) and Redis (`redis.asyncio`) to support high concurrency.
* **Test Coverage** – Unit tests validate slug generation and edge cases; integration tests hit the API endpoints.  See [tests/](tests/) for examples.
* **Static Analysis** – Type hints throughout the codebase and optional mypy checking ensure type safety.
* **Observability** – Logging configuration in `app/core/logging.py` outputs structured logs.  Metrics endpoints can be added via Prometheus exporters.

## 🧪 Running Tests

Install dependencies and run the test suite:

```bash
pip install -r requirements.txt
pytest -q
```

Integration tests spin up temporary MongoDB and Redis services using `mongomock` and `fakeredis` so they run offline.

## 📦 Deployment

The provided `Dockerfile` produces a lightweight container image.  See [docs/deployment.md](docs/deployment.md) for guidance on deploying to Kubernetes, AWS ECS, GCP, or multi‑region setups.  Key recommendations:

* Use a managed MongoDB service with sharding enabled (e.g. Atlas, DocumentDB).
* Deploy Redis in cluster mode across regions and enable persistence.
* Place a CDN (e.g. Cloudflare) in front of your API for faster global redirects.
* Configure auto‑scaling on the API layer based on CPU and latency metrics.

---

### ⚠️ Disclaimer

This project is for educational purposes and provides a strong foundation for a production URL shortener.  It is **not a drop‑in replacement** for commercial services like Bitly.  Security hardening, advanced abuse prevention, compliance and operational considerations should be carefully assessed before deploying to production.