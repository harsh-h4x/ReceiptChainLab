"""ReceiptChainLab: offline hash-linked audit receipts for education."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys
from typing import Iterable, Any

VERSION = 1
GENESIS = "0" * 64
MAX_LINE = 65536
MAX_RECORDS = 100000
MAX_DEPTH = 12
HEX = re.compile(r"^[0-9a-f]{64}$")
FIELDS = {"version", "index", "previous", "event", "digest"}


class LedgerError(ValueError):
    """Invalid, inconsistent or unreasonably large input."""


def validate_json(value: Any, depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        raise LedgerError("JSON nesting exceeds limit")
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if not -(2**53 - 1) <= value <= 2**53 - 1:
            raise LedgerError("integer outside interoperable range")
        return
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise LedgerError("invalid Unicode string") from exc
        return
    if type(value) is list:
        for item in value:
            validate_json(item, depth + 1)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise LedgerError("JSON object keys must be strings")
            validate_json(key, depth + 1)
            validate_json(item, depth + 1)
        return
    raise LedgerError("only interoperable JSON types are accepted; floats excluded")


def canonical(value: Any) -> bytes:
    validate_json(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise LedgerError("duplicate JSON object key")
        obj[key] = value
    return obj


def decode_line(line: bytes) -> dict[str, Any]:
    if len(line) > MAX_LINE:
        raise LedgerError("record exceeds byte limit")
    try:
        value = json.loads(line.decode("utf-8"), object_pairs_hook=object_pairs)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise LedgerError("invalid JSON record") from exc
    if type(value) is not dict:
        raise LedgerError("record must be a JSON object")
    validate_json(value)
    return value


def read_jsonl(stream) -> Iterable[dict[str, Any]]:
    """Bounded reader: one object per newline, including final newline optional."""
    for index in range(MAX_RECORDS + 1):
        line = stream.readline(MAX_LINE + 1)
        if not line:
            return
        if index == MAX_RECORDS:
            raise LedgerError("record count exceeds limit")
        yield decode_line(line)


def is_digest(value: Any) -> bool:
    return type(value) is str and HEX.fullmatch(value) is not None


def digest_body(body: dict[str, Any]) -> str:
    return hashlib.sha256(b"ReceiptChainLab:v1\0" + canonical(body)).hexdigest()


def receipts(events: Iterable[dict[str, Any]]) -> Iterable[dict[str, Any]]:
    """Generate a single linear chain, not a database append transaction."""
    previous = GENESIS
    for index, event in enumerate(events):
        if index >= MAX_RECORDS:
            raise LedgerError("record count exceeds limit")
        if type(event) is not dict:
            raise LedgerError("event must be an object")
        body = {"version": VERSION, "index": index, "previous": previous, "event": event}
        record = {**body, "digest": digest_body(body)}
        if len(canonical(record)) + 1 > MAX_LINE:
            raise LedgerError("generated receipt exceeds byte limit")
        yield record
        previous = record["digest"]


def checkpoint(count: int, head: str) -> dict[str, Any]:
    return {"version": VERSION, "count": count, "head": head}


def verify(records: Iterable[dict[str, Any]], trusted: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate every receipt, and optionally a separately trusted exact checkpoint."""
    if trusted is not None and (
        type(trusted) is not dict or set(trusted) != {"version", "count", "head"}
        or type(trusted["version"]) is not int or trusted["version"] != VERSION
        or type(trusted["count"]) is not int or not 0 <= trusted["count"] <= MAX_RECORDS
        or not is_digest(trusted["head"])
    ):
        raise LedgerError("invalid checkpoint")
    previous = GENESIS
    count = 0
    for record in records:
        if count >= MAX_RECORDS:
            raise LedgerError("record count exceeds limit")
        if type(record) is not dict or set(record) != FIELDS:
            raise LedgerError(f"invalid receipt fields at record {count}")
        body = {key: value for key, value in record.items() if key != "digest"}
        if (type(body["version"]) is not int or body["version"] != VERSION
                or type(body["index"]) is not int or body["index"] != count
                or not is_digest(body["previous"]) or body["previous"] != previous
                or type(body["event"]) is not dict or not is_digest(record["digest"])):
            raise LedgerError(f"invalid receipt structure/link at record {count}")
        if len(canonical(record)) + 1 > MAX_LINE:
            raise LedgerError(f"receipt exceeds byte limit at record {count}")
        if not hmac.compare_digest(digest_body(body), record["digest"]):
            raise LedgerError(f"digest mismatch at record {count}")
        previous = record["digest"]
        count += 1
    result = checkpoint(count, previous)
    if trusted is not None and result != trusted:
        raise LedgerError("verified chain does not match trusted checkpoint")
    return {"valid": True, "checkpoint": result, "anchored": trusted is not None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("create", "verify", "checkpoint"):
        cmd = sub.add_parser(command)
        cmd.add_argument("input", help="local JSONL file")
        if command == "verify":
            cmd.add_argument("--checkpoint", help="separate trusted JSON checkpoint file")
    args = parser.parse_args(argv)
    try:
        with open(args.input, "rb") as input_file:
            records = read_jsonl(input_file)
            if args.command == "create":
                # CLI create streams, so a caller must discard output when exit code is nonzero.
                for record in receipts(records):
                    sys.stdout.buffer.write(canonical(record) + b"\n")
                sys.stdout.buffer.flush()
            elif args.command == "checkpoint":
                # Only emit an anchor after the entire chain validates.
                print(json.dumps(verify(records)["checkpoint"], sort_keys=True))
            else:
                trusted = None
                if args.checkpoint:
                    with open(args.checkpoint, "rb") as file:
                        trusted = decode_line(file.read(MAX_LINE + 1))
                print(json.dumps(verify(records, trusted), sort_keys=True))
    except (OSError, LedgerError, RecursionError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
