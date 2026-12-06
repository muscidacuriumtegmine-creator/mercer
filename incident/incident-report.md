# Incident Report — INC-2481

**Status:** Open — under investigation
**Severity:** SEV-2
**Customer:** Northwind Traders (customer_id: `northwind`)
**Service:** Customer Data API (`GET /v1/data`)
**Reported:** 2026-11-28 09:12 UTC by the Northwind Traders API platform team
**Incident deadline:** Resolution target 2026-11-29 18:00 UTC

## Summary

Since their plan upgrade, Northwind Traders are seeing intermittent
`429 Too Many Requests` responses from the Customer Data API, together
with a breach of the p95 latency SLA. Their measured usage is well below
the limit of their new plan, so the 429 responses are unexpected.

## Background

| Item | Detail |
| --- | --- |
| Previous plan | Growth — 100 requests/minute |
| New plan | Enterprise — 1000 requests/minute |
| Plan upgrade effective | 2026-11-27 14:32 UTC |
| Contracted limit (current plan) | 1000 requests/minute |
| Observed usage | ~300–400 requests/minute, bursts to ~500 |
| Latency SLA | p95 ≤ 300 ms |

## Symptoms

- Intermittent 429 responses on `GET /v1/data` starting shortly after
  the plan upgrade took effect (first customer report 2026-11-27
  ~14:40 UTC), continuing since.
- 429s occur throughout the day, not only at peak traffic.
- p95 end-to-end latency measured at ~450–500 ms against the 300 ms
  SLA (see `latency-logs.csv` for the reconstructed request log for
  2026-11-28 08:00–10:00 UTC).
- A Redis state snapshot taken during the incident window is attached
  as `redis-state.txt`.
- Other customers on the same service (e.g. Acme Retail, Growth plan)
  report no issues.

## Impact

Northwind Traders' integration retries aggressively on 429, which
amplifies their request volume and degrades their own downstream
reporting pipeline. Continued SLA breach past the incident deadline
triggers service credits under the Enterprise agreement.

## What is known so far

- The customer registry shows the Enterprise plan and the 1000/min
  limit for Northwind Traders — the upgrade itself was applied.
- Observed usage (~300–400 req/min) is comfortably under the contracted
  1000/min limit, so simple overuse does not explain the 429s.
- The latency degradation affects successful (200) responses as well,
  not only rejected ones.

## Next steps

1. Reconstruct the incident from the metrics dashboards, the Redis
   rate-limiting state and the middleware code.
2. Identify and patch the root cause.
3. Verify with the automated test suite and a repeat load check that
   429 responses are eliminated and p95 latency is back within SLA.
4. Record the verified outcome in the incident record and the customer
   delivery note.
