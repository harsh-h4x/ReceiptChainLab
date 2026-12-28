import copy
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
import receipt_chain as rc


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.events = [{"action": "reviewed", "case": "SIM-001"}, {"action": "closed", "case": "SIM-001"}]
        self.records = list(rc.receipts(self.events))
        self.anchor = rc.verify(self.records)["checkpoint"]

    def test_valid(self):
        result = rc.verify(self.records, self.anchor)
        self.assertTrue(result["anchored"])
        self.assertEqual(result["checkpoint"]["count"], 2)

    def test_empty(self):
        self.assertEqual(rc.verify([])["checkpoint"], rc.checkpoint(0, rc.GENESIS))

    def test_mutated(self):
        records = copy.deepcopy(self.records)
        records[0]["event"]["action"] = "changed"
        with self.assertRaises(rc.LedgerError): rc.verify(records)

    def test_reordered(self):
        with self.assertRaises(rc.LedgerError): rc.verify(list(reversed(self.records)))

    def test_truncated_with_anchor(self):
        self.assertTrue(rc.verify(self.records[:1])["valid"])
        with self.assertRaises(rc.LedgerError): rc.verify(self.records[:1], self.anchor)

    def test_rebuilt_with_anchor(self):
        rebuilt = list(rc.receipts([{"changed": True}, self.events[1]]))
        self.assertTrue(rc.verify(rebuilt)["valid"])
        with self.assertRaises(rc.LedgerError): rc.verify(rebuilt, self.anchor)

    def test_extra_field(self):
        self.records[0]["extra"] = 1
        with self.assertRaises(rc.LedgerError): rc.verify(self.records)

    def test_boolean_index(self):
        self.records[0]["index"] = False
        with self.assertRaises(rc.LedgerError): rc.verify(self.records)

    def test_nonobject_event(self):
        with self.assertRaises(rc.LedgerError): list(rc.receipts([[]]))

    def test_float(self):
        with self.assertRaises(rc.LedgerError): list(rc.receipts([{"rate": 1.5}]))

    def test_large_integer(self):
        with self.assertRaises(rc.LedgerError): list(rc.receipts([{"value": 2**53}]))

    def test_duplicate_keys(self):
        with self.assertRaises(rc.LedgerError): rc.decode_line(b'{"a":1,"a":2}')

    def test_oversize(self):
        with self.assertRaises(rc.LedgerError): list(rc.read_jsonl(io.BytesIO(b"x" * 65537)))

    def test_nonobject_record(self):
        with self.assertRaises(rc.LedgerError): rc.decode_line(b"[]")

    def test_invalid_utf8(self):
        with self.assertRaises(rc.LedgerError): rc.decode_line(b'{"a":"\xff"}')

    def test_surrogate(self):
        with self.assertRaises(rc.LedgerError): rc.decode_line(b'{"a":"\\ud800"}')

    def test_canonical_ordering(self):
        self.assertEqual(list(rc.receipts([{"a":1,"b":2}])), list(rc.receipts([{"b":2,"a":1}])))

    def test_roundtrip(self):
        encoded = b"".join(rc.canonical(record) + b"\n" for record in self.records)
        self.assertEqual(rc.verify(rc.read_jsonl(io.BytesIO(encoded)))["checkpoint"], self.anchor)

    def test_depth(self):
        value = 0
        for _ in range(rc.MAX_DEPTH+1): value = [value]
        with self.assertRaises(rc.LedgerError): list(rc.receipts([{"deep": value}]))

    def test_checkpoint_type(self):
        bad = dict(self.anchor, count=True)
        with self.assertRaises(rc.LedgerError): rc.verify(self.records, bad)


    def test_checkpoint_cli_roundtrip(self):
        encoded = b"".join(rc.canonical(record) + b"\n" for record in self.records)
        output = io.StringIO()
        with patch("builtins.open", return_value=io.BytesIO(encoded)):
            with redirect_stdout(output):
                self.assertEqual(rc.main(["checkpoint", "fixture.jsonl"]), 0)
        self.assertEqual(json.loads(output.getvalue()), self.anchor)
        output = io.StringIO()
        with patch("builtins.open", side_effect=[io.BytesIO(encoded), io.BytesIO(json.dumps(self.anchor).encode())]):
            with redirect_stdout(output):
                self.assertEqual(rc.main(["verify", "fixture.jsonl", "--checkpoint", "anchor.json"]), 0)
        self.assertTrue(json.loads(output.getvalue())["anchored"])

    def test_checkpoint_cli_tampered_no_output(self):
        self.records[-1]["event"]["action"] = "changed"
        encoded = b"".join(rc.canonical(record) + b"\n" for record in self.records)
        output, errors = io.StringIO(), io.StringIO()
        with patch("builtins.open", return_value=io.BytesIO(encoded)):
            with redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(rc.main(["checkpoint", "fixture.jsonl"]), 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("digest mismatch", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
