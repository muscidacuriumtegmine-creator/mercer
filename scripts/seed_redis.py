#!/usr/bin/env python3
"""Seed Redis with the tier-limit cache entries for the local environment.

Populates the rl:tier_limit:{customer_id} cache keys so a local stack
behaves like the deployed environment without waiting for the cache to
warm up request by request. Values are the ones captured in the current
cache export (see incident/redis-state.txt).

Usage:
    python scripts/seed_redis.py

Connects to REDIS_URL (default redis://localhost:6379/0).
"""

import os

import redis

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

SEED_ENTRIES = {
    "northwind": 1000,
    "acme": 100,
}
TTL_SECONDS = 82800  # 23 hours


def main() -> None:
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    for customer_id, limit in SEED_ENTRIES.items():
        key = "rl:tier_limit:{}".format(customer_id)
        client.set(key, limit, ex=TTL_SECONDS)
        print("SET {} = {} (TTL {}s)".format(key, limit, TTL_SECONDS))
    print("Seed complete.")


if __name__ == "__main__":
    main()
