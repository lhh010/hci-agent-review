import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import targeted
import targeted_v4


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

class TargetedV4ChecksTest(unittest.TestCase):
    def test_routes_guide_and_render_checks(self):
        self.assertEqual(targeted_v4.selected(["README.md"]), [])
        self.assertEqual(targeted_v4.selected([targeted_v4.GUIDES]), [targeted_v4.GUIDE_TOOL])
        self.assertEqual(targeted_v4.selected([targeted_v4.RENDER]), [targeted_v4.RENDER_TOOL])
        self.assertEqual(targeted_v4.selected([targeted.AUDIT, targeted_v4.GUIDES]),
                         ["inspect_document", "audit_document", targeted_v4.GUIDE_TOOL])
        with self.assertRaisesRegex(ValueError, "missing"):
            targeted_v4.assess({}, [targeted_v4.GUIDES], None)

    def test_entry_point_contract(self):
        body = {"ok": False, "error": {"code": "GUIDE_NOT_FOUND", "message": "no guide"}}
        row = dict(arguments={"name": "no-such-guide"}, is_error=False, content_types=["text"], text=json.dumps(body))
        self.assertTrue(targeted_v4.error_contract_ok(row, "GUIDE_NOT_FOUND"))
        for bad in (dict(is_error=True), dict(content_types=["text", "image"]), dict(text="{"),
                    dict(text=json.dumps(dict(body, error={"code": "FILE_NOT_FOUND", "message": "x"})))):
            self.assertFalse(targeted_v4.error_contract_ok(dict(row, **bad), "GUIDE_NOT_FOUND"))
        render_body = {"ok": False, "pages": [], "error": {"code": "NOT_A_PDF", "message": "bad"}}
        render_row = dict(arguments={"path": "corrupt.pdf"}, is_error=False, content_types=["text"],
                          text=json.dumps(render_body))
        self.assertTrue(targeted_v4.error_contract_ok(render_row, "NOT_A_PDF", targeted_v4.RENDER_TOOL))
        self.assertFalse(targeted_v4.error_contract_ok(
            dict(render_row, text=json.dumps(dict(render_body, pages=None))), "NOT_A_PDF", targeted_v4.RENDER_TOOL))

    def test_assess_combines_v3_and_v4_checks(self):
        guide = dict(arguments={"name": "no-such-guide"}, is_error=False, content_types=["text"],
                     text=json.dumps({"ok": False, "error": {"code": "GUIDE_NOT_FOUND", "message": "no guide"}}))
        render = dict(arguments={"path": "corrupt.pdf"}, is_error=False, content_types=["text"],
                      text=json.dumps({"ok": False, "pages": [], "error": {"code": "NOT_A_PDF", "message": "bad"}}))
        data = {targeted_v4.GUIDE_TOOL: guide, targeted_v4.RENDER_TOOL: render}
        result = targeted_v4.assess(data, [targeted_v4.GUIDES, targeted_v4.RENDER], None)
        self.assertEqual(result["decision"], "pass")
        self.assertEqual(result["checks"], [targeted_v4.GUIDE_TOOL, targeted_v4.RENDER_TOOL])
        broken = dict(render, text=json.dumps({"ok": False, "pages": [], "error": {"code": "FILE_NOT_FOUND", "message": "x"}}))
        blocked = targeted_v4.assess({**data, targeted_v4.RENDER_TOOL: broken}, [targeted_v4.GUIDES, targeted_v4.RENDER], None)
        self.assertEqual(blocked["decision"], "block")
        self.assertEqual(blocked["failures"], [targeted_v4.RENDER_TOOL])
