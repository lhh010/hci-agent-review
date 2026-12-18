import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from batch_eval import check_receipt
from score_eval import check_labels, collect, load


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.repo = Path(tmp.name) / "repo.git"
        subprocess.run([sys.executable, str(ROOT / "scripts/prepare.py"), str(cls.repo),
                        "--include-holdout"], check=True)
        cls.registry = load(ROOT / "fixtures/cases.json")
        cls.case = next(c for c in cls.registry["cases"] if c["id"] == "10")
        cls.pin = load(ROOT / "evaluation/receipts.json")["v2"]["10"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / "10"
        shutil.copytree(ROOT / "evaluation/runs/10", self.d)

    def score(self):
        return collect(self.case, self.registry["base"], "block", self.d.parent,
                       self.repo, "v2", self.pin)

    def test_hard_failure_does_not_mask_invalid_review(self):
        with self.assertRaisesRegex(ValueError, "review evidence rejected"):
            check_receipt(ROOT / "iterations/v4/full/rejected/05")

    def test_changed_final(self):
        path = self.d / "final.json"
        data = load(path)
        data["decision"] = "pass"
        path.write_text(json.dumps(data), "utf8")
        with self.assertRaisesRegex(ValueError, "stored gate"):
            self.score()

    def test_changed_log(self):
        with (self.d / "run/probe.log").open("a") as out:
            out.write("changed")
        with self.assertRaisesRegex(ValueError, "log"):
            self.score()

    def test_changed_duration(self):
        path = self.d / "attempts.jsonl"
        records = [json.loads(line) for line in path.read_text().splitlines()]
        records[-1]["seconds"] += 1
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        with self.assertRaisesRegex(ValueError, "receipt changed"):
            self.score()

    def test_swapped_or_invalid_labels(self):
        labels = load(ROOT / "fixtures/reviewed-labels.json")
        labels["01"], labels["10"] = labels["10"], labels["01"]
        with self.assertRaises(ValueError):
            check_labels(labels, self.registry)
        labels["01"] = "review"
        with self.assertRaises(ValueError):
            check_labels(labels, self.registry)
