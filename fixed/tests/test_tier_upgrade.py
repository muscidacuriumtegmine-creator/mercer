"""Regression test for incident INC-2481.

Northwind upgraded from 100 to 1000 requests/minute, but Redis still held
the old tier limit. The middleware must not enforce that stale cached value.
"""

import fakeredis

from app.rate_limit import RateLimitMiddleware


def make_middleware(fake):
    return RateLimitMiddleware(app=lambda scope, receive, send: None, redis_client=fake)


def test_stale_cached_limit_is_refreshed_after_upgrade():
    fake = fakeredis.FakeRedis(decode_responses=True)
    fake.set("rl:tier_limit:northwind", 100)  # pre-upgrade value left in Redis
    middleware = make_middleware(fake)
    northwind = {"customer_id": "northwind", "rate_limit_per_minute": 1000}

    assert middleware._resolve_limit(northwind) == 1000
    assert fake.get("rl:tier_limit:northwind") == "1000"


def test_other_customer_limit_is_unchanged():
    fake = fakeredis.FakeRedis(decode_responses=True)
    fake.set("rl:tier_limit:acme", 100)
    middleware = make_middleware(fake)
    acme = {"customer_id": "acme", "rate_limit_per_minute": 100}

    assert middleware._resolve_limit(acme) == 100
