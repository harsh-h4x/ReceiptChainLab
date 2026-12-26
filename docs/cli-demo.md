# Synthetic CLI demonstration

Captured from the published source and example fixtures, fetched from the GitHub repository and executed on Linux using Python. The source was run in memory and the fixture bytes were passed through Bash pipes/process substitutions because the execution workspace is read-only. The commands shown here are equivalent commands for a local checkout; the output lines and exit statuses are the actual observed results. This is a text transcript, not a native screen capture or recording.

## Terminal transcript

```console
$ python receipt_chain.py create examples/events.jsonl | python receipt_chain.py verify /dev/stdin
{"anchored": false, "checkpoint": {"count": 2, "head": "88d72c0fbbe0f64fa73dab1632b9d8cbc7a63804ffbeefa3d51aff73d51fecfa", "version": 1}, "valid": true}
Exit status: 0
$ python receipt_chain.py verify examples/ledger.jsonl --checkpoint examples/checkpoint.json
{"anchored": true, "checkpoint": {"count": 2, "head": "88d72c0fbbe0f64fa73dab1632b9d8cbc7a63804ffbeefa3d51aff73d51fecfa", "version": 1}, "valid": true}
Exit status: 0
$ python receipt_chain.py verify examples/tampered.jsonl --checkpoint examples/checkpoint.json
invalid: digest mismatch at record 0
Exit status: 1
```

The first run demonstrates internal hash-chain validation; the second confirms a separately supplied demonstration checkpoint. The final run rejects the changed record. The checkpoint is a synthetic lab fixture, not an external attestation. No real incident evidence, wallets, keys, blockchain nodes or networks are involved.

To reproduce, clone the repository and execute the displayed commands in a Linux/Bash shell. On Windows or another shell without /dev/stdin, follow the file-based commands in the README instead.
