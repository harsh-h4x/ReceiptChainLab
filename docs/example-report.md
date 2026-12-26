# Example integrity review (synthetic)

Case SIM-001, fictional event history. The input contains two sample records: review and close. A trusted checkpoint with the exact chain head and count is supplied solely for demonstration.

Expected clean result: 2 receipts, valid true, anchored true. Expected tampered result: digest mismatch at record 0 and exit code 1. The tampered example modifies one event without recomputing its digest.

The checksum behavior illustrates byte integrity, not whether the fictional actions occurred. A malicious producer could generate a perfectly consistent ledger describing false events. Truncation and whole-chain replacement can also appear consistent without an independent checkpoint. No real systems or evidence were accessed.
