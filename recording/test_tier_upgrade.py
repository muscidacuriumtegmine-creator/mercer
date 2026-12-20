"""Regression test for incident INC-2481.  # ADD: new test file, written during recording to prove the fix

Northwind upgraded from 100 to 1000 requests/minute, but Redis still held
the old tier limit. The middleware must not enforce that stale cached value.
"""  # ADD: docstring explains what this test proves and why

import fakeredis  # ADD: fake Redis, so test needs no real Redis server

from app.rate_limit import RateLimitMiddleware  # ADD: the class being tested


def make_middleware(fake):  # ADD: helper, builds middleware with fake Redis
    return RateLimitMiddleware(app=lambda scope, receive, send: None, redis_client=fake)  # ADD: dummy app, only limit logic is tested


def test_stale_cached_limit_is_refreshed_after_upgrade():  # ADD: main test - upgraded tenant must get new limit
    fake = fakeredis.FakeRedis(decode_responses=True)  # ADD: fresh fake Redis for this test
    fake.set("rl:tier_limit:northwind", 100)  # ADD: stale pre-upgrade value left in Redis, this is the incident
    middleware = make_middleware(fake)  # ADD: middleware wired to that fake Redis
    northwind = {"customer_id": "northwind", "rate_limit_per_minute": 1000}  # ADD: registry says 1000 after upgrade

    assert middleware._resolve_limit(northwind) == 1000  # ADD: must return 1000, not stale 100 - this failed before fix
    assert fake.get("rl:tier_limit:northwind") == "1000"  # ADD: cache must also be refreshed to 1000


def test_other_customer_limit_is_unchanged():  # ADD: safety test - fix must not break other customers
    fake = fakeredis.FakeRedis(decode_responses=True)  # ADD: fresh fake Redis
    fake.set("rl:tier_limit:acme", 100)  # ADD: Acme cached limit, correct already
    middleware = make_middleware(fake)  # ADD: middleware wired to fake Redis
    acme = {"customer_id": "acme", "rate_limit_per_minute": 100}  # ADD: Acme registry limit is also 100

    assert middleware._resolve_limit(acme) == 100  # ADD: unchanged customer still gets 100
