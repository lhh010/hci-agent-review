import unittest

from scripts.review_comments import apply_responses, parse_comments


PATCH = """diff --git a/test.py b/test.py
--- a/test.py
+++ b/test.py
@@ -4,2 +4,2 @@
-old
+new
 same
"""
CASE = dict(id="F01", base="a", head="b")


class CommentTests(unittest.TestCase):
    def test_sides_priorities_and_resolution(self):
        markup = PATCH.replace("-old", "# [REVIEW][P1][已复现] wrong result\n-old").replace(
            " same", "# [REVIEW][P2][待验证] verify cleanup\n# [REVIEW][说明][对照] same output\n same"
        )
        comments = parse_comments(PATCH, markup, CASE)
        self.assertEqual([(c["side"], c["line"], c["status"]) for c in comments],
                         [("base", 4, "open"), ("head", 5, "open"), ("head", 5, "note")])
        response = dict(id=comments[0]["id"], status="addressed", reviewer="reviewer",
                        reason="fixed", evidence="new commit and test receipt")
        apply_responses(comments, [response])
        self.assertEqual(comments[0]["status"], "addressed")
        with self.assertRaises(ValueError):
            apply_responses(comments, [response])
        newer = parse_comments(PATCH, markup, dict(CASE, head="c"))
        with self.assertRaises(ValueError):
            apply_responses(newer, [response])

    def test_reject_changed_patch_or_unanchored_comment(self):
        for markup in (PATCH.replace("+new", "+other"), PATCH + "# [REVIEW][P0][risk] missing line\n",
                       PATCH.replace("+new", "# [REVIEW][P9][risk] typo\n+new")):
            with self.subTest(markup=markup), self.assertRaises(ValueError):
                parse_comments(PATCH, markup, CASE)
