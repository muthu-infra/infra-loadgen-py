from __future__ import annotations

import argparse
import asyncio
import json
import math
import time
from urllib import request


def percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, math.ceil((p / 100.0) * len(s)) - 1))
    return round(s[idx], 2)


async def worker(url: str, count: int, latencies: list[float]) -> None:
    loop = asyncio.get_running_loop()
    for _ in range(count):
        t0 = time.perf_counter()

        def _fetch() -> int:
            with request.urlopen(url, timeout=5) as resp:
                return resp.status

        await loop.run_in_executor(None, _fetch)
        latencies.append((time.perf_counter() - t0) * 1000.0)


async def main_async(url: str, concurrency: int, per_worker: int) -> None:
    latencies: list[float] = []
    tasks = [asyncio.create_task(worker(url, per_worker, latencies)) for _ in range(concurrency)]
    await asyncio.gather(*tasks)
    print(json.dumps({
        "requests": len(latencies),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "p99_ms": percentile(latencies, 99),
    }, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8080/healthz")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--per-worker", type=int, default=25)
    args = parser.parse_args()
    asyncio.run(main_async(args.url, args.concurrency, args.per_worker))


if __name__ == "__main__":
    main()