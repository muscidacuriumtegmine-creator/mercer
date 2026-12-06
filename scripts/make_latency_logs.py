#!/usr/bin/env python3
"""Generate incident/latency-logs.csv.

Reconstructs roughly two hours of per-request log rows for the northwind
customer from the incident window: traffic averaging ~300-400 requests
per minute with bursts, where requests beyond the first 100 in any
minute were answered 429 and end-to-end latencies are inflated.

Deterministic: a fixed random seed is used so the file is reproducible.

Usage:
    python scripts/make_latency_logs.py [output_path]
"""

import csv
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 20261128
START = datetime(2026, 11, 28, 8, 0, 0, tzinfo=timezone.utc)
MINUTES = 120
ENFORCED_PER_MINUTE = 100

DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "incident" / "latency-logs.csv"


def percentile(values, pct):
    ordered = sorted(values)
    idx = max(0, int(round(pct / 100.0 * len(ordered))) - 1)
    return ordered[idx]


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    rng = random.Random(SEED)

    rows = []
    for minute in range(MINUTES):
        minute_start = START + timedelta(minutes=minute)
        volume = rng.uniform(300, 400)
        if rng.random() < 0.18:
            volume *= rng.uniform(1.2, 1.4)  # traffic burst
        count = int(volume)
        offsets = sorted(rng.uniform(0, 59.999) for _ in range(count))
        for i, offset in enumerate(offsets):
            ts = minute_start + timedelta(seconds=offset)
            status = 429 if i >= ENFORCED_PER_MINUTE else 200
            latency = rng.gauss(300, 100)
            latency = max(40.0, min(latency, 1600.0))
            rows.append((ts, "northwind", "/v1/data", status, round(latency, 1)))

    rows.sort(key=lambda r: r[0])

    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["timestamp", "customer_id", "endpoint", "status", "latency_ms"])
        for ts, customer_id, endpoint, status, latency in rows:
            stamp = ts.strftime("%Y-%m-%dT%H:%M:%S.") + "{:03d}Z".format(
                ts.microsecond // 1000
            )
            writer.writerow([stamp, customer_id, endpoint, status, latency])

    latencies = [r[4] for r in rows]
    count_429 = sum(1 for r in rows if r[3] == 429)
    print("Wrote {} rows to {}".format(len(rows), output))
    print("429 responses: {}".format(count_429))
    print("p50 latency: {:.1f} ms".format(percentile(latencies, 50)))
    print("p95 latency: {:.1f} ms".format(percentile(latencies, 95)))
    print("p99 latency: {:.1f} ms".format(percentile(latencies, 99)))


if __name__ == "__main__":
    main()
