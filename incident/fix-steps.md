# INC-2481: steps to fix the 429s and the latency breach

Line numbers refer to the code as it is now, before any of these changes.
Commands are run from the `repo/` folder.

## Step 0: Set up Python

macOS has no `python` command, only `python3`. Create a virtual environment
and install the dependencies:

```zsh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt httpx
```

With the environment active, `python` works.

## Step 1: Make the 429 panel show data (optional, monitoring only)

**Problem:** on the Grafana dashboard, the "429 responses per second" panel
shows "No data".

**Cause:** the panel queries `http_requests_total{status="429"}`
(`monitoring/grafana/dashboards/incident-dashboard.json`, panel id 2). The app
sets up its metrics in `app/main.py`, line 44, with
`Instrumentator().instrument(app).expose(app)`. By default that groups status
codes into `2xx`, `4xx` and `5xx`, so no series ever has `status="429"`.

**Change** `app/main.py`, line 44:

```python
# before
Instrumentator().instrument(app).expose(app)

# after
Instrumentator(should_group_status_codes=False).instrument(app).expose(app)
```

This only changes the dashboard. It doesn't fix the 429s themselves.

## Step 2: Fix the 429s (stale plan limit cached in Redis)

**Cause:** `_resolve_limit` (`app/rate_limit.py`, lines 72–80) caches each
customer's limit in Redis under `rl:tier_limit:{customer_id}` for 24 hours. If
that key exists, `customers.json` is never read. Northwind's key still holds
`100` from the old Growth plan, so the Enterprise limit of 1000 never takes
effect. At about 342 requests a minute, everything after the 100th request each
minute is rejected with a 429.

Evidence:

- `incident/redis-state.txt` shows `GET rl:tier_limit:northwind` → `"100"`.
- `app/customers.json` shows Northwind at `rate_limit_per_minute: 1000`.

**Change** `app/rate_limit.py`, lines 72–80. Replace the cached lookup with a
direct read of the registry, which is already loaded into memory at startup:

```python
# before
def _resolve_limit(self, customer: dict) -> int:
    """Resolve a customer's per-minute limit, using the Redis cache."""
    key = TIER_LIMIT_KEY.format(customer_id=customer["customer_id"])
    cached = self.redis.get(key)
    if cached is not None:
        return int(cached)
    limit = int(customer["rate_limit_per_minute"])
    self.redis.set(key, limit, ex=TIER_LIMIT_CACHE_TTL)
    return limit

# after
def _resolve_limit(self, customer: dict) -> int:
    """Return the customer's per-minute limit from the registry."""
    return int(customer["rate_limit_per_minute"])
```

Also update the module docstring (`app/rate_limit.py`, lines 8–13), which
still says the limit is cached in Redis.

## Step 3: Stop the seed script writing the stale value back

`scripts/seed_redis.py`, line 22 writes `"northwind": 100` into the same
cache key. After Step 2 the app no longer reads that key, but correct the
value so the script doesn't mislead anyone:

```python
# before
"northwind": 100,

# after
"northwind": 1000,
```

## Step 4: Fix the latency breach (blocking sleep in async code)

**Cause:** `_legacy_compliance_check` calls `time.sleep(0.12)`
(`app/rate_limit.py`, line 56). The middleware calls it from inside the async
`dispatch` method (line 96). A blocking call there freezes the whole server for
120 ms, so concurrent requests queue behind each other. That is why p95 is
about 450–500 ms and why successful (200) responses are slow too.

**Change** `app/rate_limit.py`:

1. Add the import after line 27:

   ```python
   from starlette.concurrency import run_in_threadpool
   ```

2. Replace line 96:

   ```python
   # before
   _legacy_compliance_check(customer_id)

   # after
   await run_in_threadpool(_legacy_compliance_check, customer_id)
   ```

The compliance call still runs on every request, so compliance reporting is
unchanged. It just no longer blocks the other requests.

## Step 5: Add regression tests

Create `tests/test_inc2481.py` with tests that:

1. Put the stale value in Redis (`rl:tier_limit:northwind = 100`) and the
   Northwind counter at 342, then check that a request returns **200**.
2. Set the Northwind counter to 1000, then check that a request returns
   **429**, so the Enterprise limit is still enforced.
3. Set the Acme counter to 100, then check that a request returns **429**, so
   the Growth limit is still enforced.
4. Send 10 Northwind requests at once through `httpx.ASGITransport` and check
   that they finish in well under 10 × 0.12 s, which shows they weren't
   processed one after another.

Set the counters for both the current minute and the next one
(`rl:count:{customer_id}:{yyyymmddHHMM}`), so the tests still pass if they run
across a minute boundary.

Run the suite:

```zsh
python -m pytest -q
```

Tests 1 and 4 fail on the current code and pass after Steps 2 and 4.

## Step 6: Deploy and clear the stale Redis keys

```zsh
docker compose up -d --build api
docker compose exec redis redis-cli DEL rl:tier_limit:northwind rl:tier_limit:acme
```

The `DEL` isn't strictly needed after Step 2, but it removes the stale values.

## Step 7: Verify with the load check

```zsh
python scripts/load_check.py --rate 6 --duration 60
```

The check passes only with **zero 429 responses** and **p95 latency of 300 ms
or less**. Also confirm on the Grafana dashboard that:

- the 429 panel stays at zero (needs Step 1 to show data at all)
- p95 latency stays below the red 300 ms line.

## Step 8: Close out the incident

Record the root causes, the fix and the load-check result in
`incident/incident-report.md`.

## Summary

| Step | File                    | Line(s)     | Change                                                | Fixes                    |
| ---- | ----------------------- | ----------- | ----------------------------------------------------- | ------------------------ |
| 1    | `app/main.py`           | 44          | `should_group_status_codes=False`                     | Empty 429 panel          |
| 2    | `app/rate_limit.py`     | 72–80, 8–13 | Read the limit from the registry, not the Redis cache | 429s                     |
| 3    | `scripts/seed_redis.py` | 22          | `northwind: 100` → `1000`                             | Stale value written back |
| 4    | `app/rate_limit.py`     | 27, 96      | Run the compliance call in the threadpool             | p95 latency              |
| 5    | `tests/test_inc2481.py` | new file    | Regression tests                                      | Stops it coming back     |
| 6–8  | —                       | —           | Rebuild, clear keys, load check, update report        | Verification             |
