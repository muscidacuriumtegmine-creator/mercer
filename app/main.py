"""Customer Data API service.

A small FastAPI service exposing customer data endpoints. Requests to the
/v1 API are rate limited per customer by the Redis-backed middleware in
app.rate_limit.
"""

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.rate_limit import RateLimitMiddleware

_instrumented = False


def create_app(redis_client=None) -> FastAPI:
    """Build the FastAPI application.

    ``redis_client`` can be injected (e.g. fakeredis in tests); when omitted
    the middleware creates a client from the REDIS_URL environment variable.
    """
    global _instrumented
    app = FastAPI(title="Customer Data API", version="1.4.0")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/v1/data")
    def get_data():
        return {
            "data": [
                {"id": 1, "name": "sample-record-1", "value": 42},
                {"id": 2, "name": "sample-record-2", "value": 43},
            ],
            "count": 2,
        }

    app.add_middleware(RateLimitMiddleware, redis_client=redis_client)

    if not _instrumented:
        # Instrument once per process; re-instrumenting raises duplicate
        # timeseries errors in the Prometheus registry.
        # Keep exact status codes (e.g. "429") instead of grouping them into
        # "4xx", so the dashboard's 429 panel can filter on them.
        Instrumentator(should_group_status_codes=False).instrument(app).expose(app)
        _instrumented = True

    return app


app = create_app()
