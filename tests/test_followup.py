import json
import unittest

from scripts.check_svg_units import FUNCTIONAL, UNITS, observe
from scripts.review_comments import collect


class FollowUpTest(unittest.TestCase):
    def test_equivalence_and_negative_control(self):
        rows = observe()
        self.assertEqual(rows, json.loads((FUNCTIONAL / "svg-units.json").read_bytes()))
        self.assertEqual(len(rows), 2 * len(UNITS))
        for row in rows:
            with self.subTest(candidate=row["id"], length=row["length"]):
                expected = 1 if (row["id"], row["length"]) == ("F04", "1in") else 96
                self.assertEqual(row["meets"], expected == 96)
                for axis in row["css_pixels"]:
                    self.assertAlmostEqual(axis, expected)

    def test_comment_resolution_preserves_original_verdict(self):
        records = collect(FUNCTIONAL / "annotations")
        candidate = next(r for r in records if r["id"] == "F04")
        self.assertEqual(candidate["expected"], "block")
        closed = {c["id"] for c in candidate["comments"] if c["status"] == "addressed"}
        self.assertEqual(closed, {"F04-93ad9291a31fab91", "F04-ebc8aed3240d3230"})
