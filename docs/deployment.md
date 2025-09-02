# Deployment Guide

This guide outlines steps and considerations for deploying the URL shortener
to production.  The provided `docker-compose.yml` is suitable for local
development and testing but is not recommended for production environments.

## Container Image

The API is packaged as a lightweight Docker image using the official Python
slim base image.  To build the image locally:

```bash
docker build -t your-registry/url-shortener:latest .
```

Push it to your container registry of choice (Docker Hub, ECR, GCR, etc.).

## Orchestrating Containers

For production you should run the API, MongoDB and Redis in a container
orchestration platform such as Kubernetes, AWS ECS or Docker Swarm.  Each
service should have its own deployment/stateful set and persistent storage.

### Kubernetes Example (simplified)

* **MongoDB** – Use a managed offering (e.g. MongoDB Atlas) or run a
  StatefulSet with three replicas per shard and config servers.  Enable
  sharding and set up a route balancer.
* **Redis** – Run a Redis cluster or use a managed service like AWS Elasticache.
* **API** – Deploy multiple replicas (Deployment) behind a Service.  Configure
  readiness and liveness probes on the `/health` endpoint (add one if
  desired).

### Ingress and TLS

Terminate TLS at your ingress layer (e.g. Nginx Ingress Controller,
AWS ALB, GCP Load Balancer).  The API itself can run over HTTP internally.

Use a CDN (Cloudflare, Fastly) in front of your ingress to cache redirects
closer to users.  For example, you can create a Cloudflare Worker that
performs the slug lookup and redirect while still recording analytics in
your API via a background job or message queue.

## Horizontal Scaling

Scale the API horizontally by adding more replicas.  Because the service
depends on MongoDB and Redis for state, multiple API instances can serve
requests concurrently without additional coordination.  Ensure the
connections to MongoDB and Redis are properly load‑balanced and that
connection pools are sized appropriately.

## Multi‑Region Considerations

To minimise latency for a global audience, deploy the API in multiple
regions.  There are two common strategies:

1. **Global counter** – Maintain a single counter service that allocates
   ranges of IDs to each region.  Each API instance uses its assigned range
   to generate slugs locally.  When a range is exhausted, it requests a new
   range from the counter service.  This approach balances uniqueness and
   independence.
2. **Hash‑based routing** – Use a consistent hash of the slug to route
   requests to the region that owns the corresponding MongoDB shard.
   Geographically distributed caches store slug→URL mappings so that most
   lookups never cross continents.

In both cases, replicate the MongoDB and Redis clusters across regions and
use a global load balancer (e.g. Anycast IP) to route traffic.

## Monitoring & Observability

Instrument the API with logging, metrics (Prometheus) and tracing (OpenTelemetry).
Monitor key indicators: request rate, latency, error rate, cache hit/miss rate,
MongoDB operation times and Redis memory usage.  Set alerts on abnormal values.

## Security

* Enforce HTTPS and use HSTS.
* Validate all inputs and sanitise outputs.
* Restrict allowed domains via your own policies or threat feeds.
* Implement API authentication if offering a public service.
* Use rate limiting and captcha to prevent abuse.