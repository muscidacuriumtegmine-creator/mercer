#!/usr/bin/env python3
"""Repeat load check for the Customer Data API.

Sends GET /v1/data requests at a steady rate for a fixed duration and
reports the status-code mix and latency percentiles. The check PASSES
only when there are zero 429 responses and p95 latency is at or below
the 300 ms SLA.

Usage:
    python scripts/load_check.py [--base-url URL] [--api-key KEY]
                                 [--rate RPS] [--duration SECONDS]
                                 [--concurrency N] [--csv PATH]
"""

import argparse
import csv
import math
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

SLA_P95_MS = 300.0


def percentile(values, pct):
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, math.ceil(pct / 100.0 * len(ordered)) - 1)
    return ordered[idx]


def main() -> int:
    parser = argparse.ArgumentParser(description="Repeat load check for /v1/data")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--api-key", default="nw-test-key-001")
    parser.add_argument("--rate", type=float, default=6,
                        help="target requests per second (default 6)")
    parser.add_argument("--duration", type=float, default=60,
                        help="test duration in seconds (default 60)")
    parser.add_argument("--concurrency", type=int, default=10,
                        help="max in-flight requests (default 10)")
    parser.add_argument("--csv", default=None,
                        help="optional path to write per-request results as CSV")
    args = parser.parse_args()

    results = []  # (epoch_seconds, status_code, latency_ms)
    lock = threading.Lock()

    def do_request(client):
        started = time.perf_counter()
        try:
            resp = client.get("/v1/data", headers={"X-API-Key": args.api_key})
            status = resp.status_code
        except Exception:
            status = 0
        latency_ms = (time.perf_counter() - started) * 1000.0
        with lock:
            results.append((time.time(), status, latency_ms))

    print("Load check: {} rps for {}s against {}/v1/data (concurrency {})".format(
        args.rate, args.duration, args.base_url.rstrip("/"), args.concurrency))

    with httpx.Client(base_url=args.base_url, timeout=30.0) as client:
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            futures = []
            start = time.perf_counter()
            sent = 0
            while time.perf_counter() - start < args.duration:
                futures.append(pool.submit(do_request, client))
                sent += 1
                next_at = start + sent / args.rate
                delay = next_at - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
            for fut in futures:
                fut.result()

    total = len(results)
    by_status = Counter(status for _, status, _ in results)
    latencies = [lat for _, _, lat in results]
    count_429 = by_status.get(429, 0)
    p50 = percentile(latencies, 50)
    p95 = percentile(latencies, 95)
    p99 = percentile(latencies, 99)

    print("")
    print("Total requests: {}".format(total))
    print("Responses by status code:")
    for status in sorted(by_status):
        print("  {}: {}".format(status, by_status[status]))
    print("429 count: {}".format(count_429))
    print("Latency p50: {:.1f} ms".format(p50))
    print("Latency p95: {:.1f} ms".format(p95))
    print("Latency p99: {:.1f} ms".format(p99))

    passed = count_429 == 0 and p95 <= SLA_P95_MS
    if passed:
        print("RESULT: PASS (0 x 429, p95 {:.1f} ms <= {:.0f} ms SLA)".format(p95, SLA_P95_MS))
    else:
        reasons = []
        if count_429 != 0:
            reasons.append("{} x 429 responses".format(count_429))
        if p95 > SLA_P95_MS:
            reasons.append("p95 {:.1f} ms > {:.0f} ms SLA".format(p95, SLA_P95_MS))
        print("RESULT: FAIL ({})".format("; ".join(reasons)))

    if args.csv:
        with open(args.csv, "w", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["timestamp", "status", "latency_ms"])
            for ts, status, lat in results:
                writer.writerow([ts, status, "{:.1f}".format(lat)])
        print("Per-request results written to {}".format(args.csv))

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
