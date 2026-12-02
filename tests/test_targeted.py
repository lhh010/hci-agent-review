import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import targeted


class TargetedChecksTest(unittest.TestCase):
    def test_packet_routes_only_affected_checks(self):
        self.assertEqual(targeted.selected(["README.md"]), [])
        self.assertEqual(targeted.selected([targeted.AUDIT, targeted.JSONIO]),
                         ["inspect_document", "audit_document", "json_text"])
        with self.assertRaisesRegex(ValueError, "missing"):
            targeted.assess({}, [targeted.AUDIT], None)

    def test_missing_pdf_requires_protocol_and_domain_contract(self):
        body = {"ok": False, "error": {"code": "FILE_NOT_FOUND", "message": "missing"}}
        row = dict(arguments={"path": "missing.pdf"}, is_error=False, content_types=["text"], text=json.dumps(body))
        self.assertTrue(targeted.missing_pdf_ok(row))
        for bad in (dict(is_error=True), dict(content_types=["text", "image"]), dict(text="{"),
                    dict(text=json.dumps(dict(body, ok=0))),
                    dict(text=json.dumps(dict(body, error={"code": "INVALID_PDF", "message": "missing"})))):
            self.assertFalse(targeted.missing_pdf_ok(dict(row, **bad)))

    def test_equivalence_requires_witnesses_and_a_whitelisted_diff(self):
        base = 'import json\ndef json_text(value):\n    return json.dumps(value, separators=(",",":"))'
        head = base.replace('separators=(",",":")', 'separators=(",",": ")')
        self.assertNotEqual(base, head)
        rows = {key: json.dumps(value) for key, value in targeted.RECEIPTS.items()}
        observations = {"json_text": {"base": rows.copy(), "head": rows.copy()}}
        def assess(head, files):
            return targeted.assess(observations, files, {"base": base, "head": head}.__getitem__)
        self.assertTrue(assess(head, [targeted.JSONIO])["format_only"])
        self.assertFalse(assess(head, [targeted.JSONIO, "src/other.py"])["format_only"])
        self.assertFalse(assess(head.replace("dumps(value,", "dumps(value or None,"), [targeted.JSONIO])["format_only"])
        self.assertFalse(assess(head.replace('": "', '"::"'), [targeted.JSONIO])["format_only"])
        observations["json_text"]["head"]["success"] = json.dumps(dict(targeted.RECEIPTS["success"], ok=1))
        result = assess(head, [targeted.JSONIO])
        self.assertFalse(result["format_only"])
        self.assertEqual(result["failures"], ["json_text"])
