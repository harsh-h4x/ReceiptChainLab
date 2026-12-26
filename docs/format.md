# Format and threat model

## Receipt schema v1

Object: `version` fixed integer 1, `index` zero-based integer, `previous` 64-character lowercase SHA-256 hex string, `event` object, `digest` 64-character lowercase SHA-256 hex string.

A receipt body is the object without its digest. The genesis previous digest is 64 zeroes. The function encodes the body as UTF-8 compact JSON, with object keys lexicographically ordered according to Python's Unicode ordering and non-ASCII text preserved, then hashes the domain prefix `ReceiptChainLab:v1\0` followed by the bytes. This is a lab-specific encoding profile, not RFC 8785/JCS.

Accepted types: strings (well-formed Unicode), booleans, null, arrays, objects with unique string keys, and integers in the interoperable range ±(2^53−1). Floats are excluded. Limits: 65,536 bytes per JSONL record, 100,000 records, depth 12. Unicode is not normalized. A missing final newline is accepted; blank lines are invalid. The same format should be used by all producers and verifiers.

## Trusted checkpoint

A checkpoint is `{"version":1,"count":2,"head":"<sha256>"}`. It pins an exact whole chain, not an arbitrary prefix of a future chain. A verifier must receive the checkpoint through an independent trusted channel. A checkpoint stored beside a replaceable ledger is not independently trusted. There are no signatures, remote anchors, external witness protocols or timestamp guarantees.

## Integrity scenarios

| Scenario | Bare verification | Independent exact checkpoint |
|---|---|---|
| Edit an event without rebuilding | Fails | Fails |
| Swap two receipts | Fails | Fails |
| Remove a suffix | May pass | Fails |
| Rebuild a whole alternative chain | May pass | Fails |
| Record a false statement correctly | May pass | May pass |

Cryptographic integrity, provenance and truth are different properties. Never put secrets or real personal evidence in the lab. Output contains event values as supplied.
