# ReceiptChainLab

A Python teaching lab that creates hash-linked receipts from local JSON Lines, verifies every link and optionally compares the chain head and count with an independently trusted checkpoint. Runs offline with synthetic fixtures and the Python 3.10+ standard library. It checks integrity, not whether events really occurred, and is not a blockchain network or production ledger.

## Install

From a checkout with Python 3.10 or newer:

```sh
python -m pip install .
receiptchainlab --help
receiptchainlab create examples/events.jsonl > demo-ledger.jsonl
receiptchainlab checkpoint demo-ledger.jsonl > demo-checkpoint.json
receiptchainlab verify demo-ledger.jsonl --checkpoint demo-checkpoint.json
```

The same command is available from a wheel built with `python -m build`. The Python module `receipt_chain` remains importable. The distribution is not claimed to be published to PyPI.

## Quick start

From the repository directory:

```sh
python receipt_chain.py create examples/events.jsonl > demo-ledger.jsonl
python receipt_chain.py verify demo-ledger.jsonl
python receipt_chain.py checkpoint demo-ledger.jsonl > demo-checkpoint.json
python receipt_chain.py verify demo-ledger.jsonl --checkpoint demo-checkpoint.json
python receipt_chain.py verify examples/ledger.jsonl --checkpoint examples/checkpoint.json
python receipt_chain.py verify examples/tampered.jsonl --checkpoint examples/checkpoint.json
python -m unittest -v
python benchmark.py --count 10000 --repetitions 3
```

The checkpoint command emits a standalone checkpoint JSON only after verifying every receipt. Keep the checkpoint separately and protect it from unauthorized replacement; a checkpoint copied from an already untrusted chain is not an independent trust anchor.

The deliberate tampered-fixture verification fails with an integrity error and exit status 1. The first verification confirms internal consistency only; the separately supplied checkpoint adds an exact-chain comparison. Treat redirected create output as invalid if create exits nonzero; the CLI streams and may have written earlier valid receipts before it encounters a bad event. Do not overwrite original inputs.

## CLI demonstration

Read the [captured synthetic CLI transcript](docs/cli-demo.md) for successful verification with and without a checkpoint and rejection of a modified fixture. The transcript contains real command output from an in-memory execution, not a screenshot or video.

## Design

```mermaid
flowchart LR
  E[Local synthetic JSONL] --> C[Canonical encoding]
  G[Genesis / prior digest] --> H[SHA-256 receipt]
  C --> H
  H --> L[Local ledger]
  L --> V[Verify links and recomputed hashes]
  T[Separately trusted checkpoint] -. optional .-> V
  V --> R[Count, head, anchor match]
```

Receipts contain a schema version, zero-based index, previous SHA-256 digest, event object and current digest. SHA-256 is computed over a versioned domain prefix followed by the deterministic UTF-8 JSON encoding of the body. The CLI reads only explicitly supplied local files and does not use keys, wallets, contracts or network services.

See [format notes](docs/format.md), [experiment results](docs/experiment.md), and [synthetic report](docs/example-report.md).

## What it cannot prove

- A valid chain is not proof that event claims are true or that any particular person authored them.
- Anyone who can replace the whole ledger can rebuild a consistent chain. Verification can detect that only if a genuinely independent, trusted checkpoint is available.
- Truncation is undetectable without such an exact checkpoint.
- This is one linear sequence, not distributed consensus, smart contracts, secure timestamping, transaction processing, or atomic append storage. No authenticity, confidentiality, or availability guarantee.
- It is an educational prototype, not a production evidence, compliance, or forensic custody system.

## Reproducibility

All fixtures are fictional. Local validation on Linux/Python 3.12.16: 20 unit tests passed; a CLI pipeline verified two records and rejected a malformed receipt. The benchmark measures creation and verification of a list-backed synthetic workload, not disk or production performance.

Development used AI assistance. See `LICENSE`.

## Verified local terminal demo

Published synthetic ledger verifies; separately provided checkpoint anchors the demonstration. Edited fixture correctly rejects. All 20 local tests pass.

![Actual captured terminal output rendered for readability](assets/terminal-demo.png)

[Silent animated transcript replay](assets/terminal-demo.gif) · [Exact command transcript](assets/terminal-demo.txt)

The PNG and GIF are rendered from a real Linux/Python execution on synthetic examples, not a native screen recording. No network or external credentials were used.

**Verification checked 29 December 2026:** [4/4 CI jobs passed](https://github.com/harsh-h4x/ReceiptChainLab/actions/runs/52415496770) for Linux and Windows Python 3.10/3.12 installed CLI checks. This records the tested revision, not a new production-readiness certification.
