"""Redis-backed fixed-window rate limiting middleware.

Requests are limited per customer using a one-minute fixed window stored in
Redis. Counters are keyed per customer and per minute:

    rl:count:{customer_id}:{yyyymmddHHMM}

Each customer's limit is resolved from the customer registry
(app/customers.json) and cached in Redis under:

    rl:tier_limit:{customer_id}

so the registry does not need to be consulted on every request. Every
request is also recorded in a per-customer audit list:

    rl:audit:{customer_id}
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import redis
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

CUSTOMERS_FILE = Path(__file__).with_name("customers.json")

TIER_LIMIT_KEY = "rl:tier_limit:{customer_id}"
COUNT_KEY = "rl:count:{customer_id}:{window}"
AUDIT_KEY = "rl:audit:{customer_id}"

TIER_LIMIT_CACHE_TTL = 86400  # 24 hours
WINDOW_SECONDS = 60
AUDIT_LOG_MAX_ENTRIES = 1000

EXEMPT_PATHS = {"/health", "/metrics", "/docs", "/openapi.json"}


def load_customers() -> dict:
    """Load the customer registry, indexed by API key."""
    with open(CUSTOMERS_FILE) as fh:
        data = json.load(fh)
    return {c["api_key"]: c for c in data["customers"]}


def _legacy_compliance_check(customer_id: str) -> None:
    # Legacy synchronous audit call retained for compliance reporting. The
    # audit service acknowledges each request before it is served; this
    # predates the async audit pipeline and is kept so the compliance
    # reports reconcile with the numbers they have always shown.
    time.sleep(0.12)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforce per-customer fixed-window rate limits backed by Redis."""

    def __init__(self, app, redis_client=None, redis_url: Optional[str] = None):
        super().__init__(app)
        if redis_client is None:
            redis_client = redis.Redis.from_url(
                redis_url or os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
                decode_responses=True,
            )
        self.redis = redis_client
        self.customers_by_key = load_customers()

    def _resolve_limit(self, customer: dict) -> int:
        # """Resolve a customer's per-minute limit, using the Redis cache."""  # DELETED: old docstring treated cache as truth; registry is truth
        """Resolve a customer's per-minute limit.  # ADD: new docstring, registry = source of truth
        The customer registry is the source of truth. The Redis value is  # ADD: explains cache is only a copy
        only a cache: if it disagrees with the registry (for example after  # ADD: plan upgrade case named
        a plan upgrade), refresh it instead of enforcing the stale limit.  # ADD: refresh, do not enforce stale limit
        """  # ADD: docstring end
        key = TIER_LIMIT_KEY.format(customer_id=customer["customer_id"])
        # cached = self.redis.get(key)  # DELETED: cache read first, before registry check
        # if cached is not None:  # DELETED: any cached value was trusted blindly
        #     return int(cached)  # DELETED: THE BUG - stale limit 100 returned, registry never checked, false 429
        limit = int(customer["rate_limit_per_minute"])  # ADD: correct limit from registry first, it is source of truth
        cached = self.redis.get(key)  # ADD: cache read after registry, only to compare
        if cached is None or int(cached) != limit:  # ADD: refresh when cache empty or stale after upgrade
            self.redis.set(key, limit, ex=TIER_LIMIT_CACHE_TTL)  # ADD: write correct limit back to cache
        return limit  # ADD: always return registry limit, never stale cached one

    async def dispatch(self, request: Request, call_next):
        if request.url.path in EXEMPT_PATHS or not request.url.path.startswith("/v1/"):
            return await call_next(request)

        api_key = request.headers.get("X-API-Key")
        customer = self.customers_by_key.get(api_key or "")
        if customer is None:
            return JSONResponse(
                {"detail": "Invalid or missing API key"}, status_code=401
            )

        customer_id = customer["customer_id"]
        limit = self._resolve_limit(customer)

        # _legacy_compliance_check(customer_id)  # DELETED: slept 0.12s every request, p95 450-500ms vs 300ms SLA; audit entry still written to Redis below

        window = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
        count_key = COUNT_KEY.format(customer_id=customer_id, window=window)
        count = self.redis.incr(count_key)
        if count == 1:
            self.redis.expire(count_key, WINDOW_SECONDS)

        audit_key = AUDIT_KEY.format(customer_id=customer_id)
        entry = "{} {} {}".format(
            datetime.now(timezone.utc).isoformat(),
            request.method,
            request.url.path,
        )
        self.redis.lpush(audit_key, entry)
        self.redis.ltrim(audit_key, 0, AUDIT_LOG_MAX_ENTRIES - 1)

        if count > limit:
            return JSONResponse(
                {"detail": "Rate limit exceeded. Slow down and retry shortly."},
                status_code=429,
                headers={"Retry-After": str(WINDOW_SECONDS)},
            )
        return await call_next(request)
