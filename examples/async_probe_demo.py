from __future__ import annotations

import asyncio
import json
import time

from app.services.probe import simulate_device_probe


async def probe_sequentially(device_ids: list[str]) -> list[dict[str, str | bool]]:
    results = []
    for device_id in device_ids:
        results.append(await simulate_device_probe(device_id))
    return results


async def probe_concurrently(device_ids: list[str]) -> list[dict[str, str | bool]]:
    return await asyncio.gather(
        *(simulate_device_probe(device_id) for device_id in device_ids)
    )


def main() -> None:
    device_ids = ["RTR-101", "SW-102", "SRV-103"]

    started = time.perf_counter()
    sequential_results = asyncio.run(probe_sequentially(device_ids))
    sequential_seconds = time.perf_counter() - started

    started = time.perf_counter()
    concurrent_results = asyncio.run(probe_concurrently(device_ids))
    concurrent_seconds = time.perf_counter() - started

    print("Sequential results:")
    print(json.dumps(sequential_results, indent=2))
    print("Sequential elapsed: {:.3f} seconds".format(sequential_seconds))
    print("Concurrent results:")
    print(json.dumps(concurrent_results, indent=2))
    print("Concurrent elapsed: {:.3f} seconds".format(concurrent_seconds))


if __name__ == "__main__":
    main()
