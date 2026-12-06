# Customer Data API

A FastAPI service that serves customer data endpoints to API customers.
Requests to the `/v1` API are authenticated with an `X-API-Key` header
and rate limited per customer by a Redis-backed fixed-window middleware
(see `app/rate_limit.py`). Customer plans and their per-minute limits
live in `app/customers.json`.

## Endpoints

| Endpoint | Description |
| --- | --- |
| `GET /health` | Liveness probe (not rate limited) |
| `GET /v1/data` | Customer data; requires `X-API-Key`; rate limited per customer |
| `GET /metrics` | Prometheus metrics (prometheus-fastapi-instrumentator) |

Example:

```bash
curl -H "X-API-Key: nw-test-key-001" http://localhost:8000/v1/data
```

## Running with Docker Compose

```bash
docker compose up --build
```

This starts:

| Service | URL | Notes |
| --- | --- | --- |
| API | http://localhost:8000 | FastAPI service |
| Redis | localhost:6379 | Rate-limit state |
| Prometheus | http://localhost:9090 | Scrapes `api:8000/metrics` |
| Grafana | http://localhost:3000 | Login `admin` / `admin`; the "API Incident — Rate Limiting & Latency" dashboard is provisioned automatically |

## Local development (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
redis-server &            # or any Redis on localhost:6379
uvicorn app.main:app --reload --port 8000
```

## Seeding Redis

Populate the tier-limit cache keys used by the middleware:

```bash
python scripts/seed_redis.py
```

Connects to `REDIS_URL` (default `redis://localhost:6379/0`).

## Load check

A repeat load check that reports the status-code mix and latency
percentiles, and PASS/FAIL against the latency SLA (p95 ≤ 300 ms) and
zero 429 responses:

```bash
python scripts/load_check.py --rate 6 --duration 60
```

Defaults target `http://localhost:8000` with the Northwind test key at
6 requests/second for 60 seconds. See `--help` for all options.

## Tests

```bash
pytest
```

The test suite uses fakeredis, so no live Redis is needed.

## Incident materials

The `incident/` folder holds the report and supporting evidence for
incident INC-2481 (Northwind Traders): `incident-report.md`,
`redis-state.txt`, and `latency-logs.csv` (regenerable with
`python scripts/make_latency_logs.py`).

## Layout

```
app/          FastAPI application and rate-limit middleware
scripts/      Seed, load-check and log-generation utilities
monitoring/   Prometheus config and Grafana provisioning/dashboards
incident/     Incident INC-2481 report and evidence
tests/        Pytest suite
```
