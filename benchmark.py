"""Reproducible synthetic benchmark, no network and no dependencies."""
import argparse
import platform
import statistics
import time
import receipt_chain as rc


def run(count=10000, repetitions=3):
    result = {}
    for _ in range(repetitions):
        t = time.perf_counter()
        records = list(rc.receipts({"action": "review", "case": f"SIM-{i:06d}"} for i in range(count)))
        create = time.perf_counter() - t
        t = time.perf_counter()
        report = rc.verify(records)
        verify = time.perf_counter() - t
        assert report["checkpoint"]["count"] == count
        result.setdefault("create", []).append(create)
        result.setdefault("verify", []).append(verify)
    print(f"Python {platform.python_version()} | {platform.system()} {platform.machine()} | {count} synthetic records | {repetitions} repetitions")
    for step, values in result.items():
        median = statistics.median(values)
        print(f"{step}: median {median:.3f}s ({count/median:,.0f} records/s)")
    print("List-backed benchmark; real workloads, disk I/O and production performance not measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=10000, choices=range(1, 100001), metavar="1..100000")
    parser.add_argument("--repetitions", type=int, default=3, choices=range(1, 11), metavar="1..10")
    args = parser.parse_args()
    run(args.count, args.repetitions)
