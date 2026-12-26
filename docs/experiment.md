# Reproducible synthetic pilot

Question: how quickly can a dependency-free, sequential hash-link implementation create and verify a small synthetic dataset, and which classes of modification does a checkpoint detect?

## Method

```sh
python -m unittest -v
python benchmark.py --count 10000 --repetitions 3
```

Each of three repetitions creates 10,000 distinct fictional review events in a list of receipts, then verifies the resulting list and checks its count. Durations measured via monotonic perf_counter; report medians. Unit tests cover edits, order, truncation, replacement, invalid values, canonicalization and bounds. CLI smoke pipes two fixture events through create and verify, and verifies that a malformed receipt is rejected.

## Observed local pilot

- Python 3.12.16, Linux x86_64 (cloud execution environment); 20/20 unit tests passed.
- Build: median 0.404 s, approximately 24,779 records/s.
- Verify: median 1.084 s, approximately 9,225 records/s.
- Positive CLI result: count 2, valid true, anchored false; malformed receipt rejected.

These are one small run's measured values, not target claims. Hardware load is not controlled. No disk I/O or production workload, comparison with a distributed ledger, independent cryptographic audit, or statistical generalization. This is not a novel blockchain protocol. Rerunning may produce different results.
