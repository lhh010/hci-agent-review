import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from gate import evaluate, human_record, load


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.repo = Path(tmp.name) / "subject.git"
        subprocess.run([sys.executable, str(ROOT / "scripts/prepare.py"), str(cls.repo)], check=True)

    def decide(self, sample, human=None, submission=None):
        original = ROOT / "submissions" / ("dev" + sample)
        result = load(original / "run/result.json")
        outcome = {k: result[k] for k in ("base_sha", "head_sha")}
        return evaluate(self.repo, submission or original, original / "run", outcome, human)[0]

    def test_three_outcomes(self):
        self.assertEqual(self.decide("01"), "pass")
        self.assertEqual(self.decide("05"), "block")
        self.assertEqual(self.decide("06"), "review")

    def test_human_must_review_current_commit(self):
        human = load(ROOT / "submissions/dev06/human.json")
        self.assertEqual(self.decide("06", human), "pass")
        self.assertEqual(self.decide("06", dict(human, decision="reject")), "block")
        with self.assertRaisesRegex(ValueError, "another change"):
            self.decide("06", dict(human, head_sha="0" * 40))
        self.assertEqual(self.decide("05", human), "block")

    def test_missing_review_and_modified_log_cannot_pass(self):
        original = ROOT / "submissions/dev01"
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "submission"
            shutil.copytree(original, sub, ignore=shutil.ignore_patterns("agent.json"))
            with self.assertRaises(FileNotFoundError):
                self.decide("01", submission=sub)
            shutil.copyfile(original / "agent.json", sub / "agent.json")
            agent = load(sub / "agent.json")
            (sub / "agent.json").write_text(json.dumps(dict(agent, input_sha256="stale")), "utf-8")
            with self.assertRaisesRegex(ValueError, "different input"):
                self.decide("01", submission=sub)
            (sub / "run/baseline.log").write_text("OK", "utf-8")
            with self.assertRaisesRegex(ValueError, "log does not match"):
                self.decide("01", submission=sub)

    def test_pr_cannot_supply_dispatch_approval(self):
        inputs = {"human_decision": "approve", "reviewed_base": "base", "reviewed_head": "head", "reason": "checked"}
        env = dict(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="pull_request", GITHUB_ACTOR="tester", GITHUB_RUN_ID="123")
        self.assertIsNone(human_record({"inputs": inputs}, env))
        env["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.assertEqual(human_record({"inputs": inputs}, env)["reviewer"], "tester")

    def test_formatting_waiver_needs_review_of_current_evidence(self):
        submission = ROOT / "submissions/dev04"
        result = load(submission / "run/result.json")
        outcome = {k: result[k] for k in ("base_sha", "head_sha")}
        self.assertEqual(evaluate(self.repo, submission, submission / "run", outcome, None, True)[0], "pass")
        self.assertEqual(outcome["high_risk_files"], [])
        old = ROOT / "evaluation/runs/04"
        with self.assertRaisesRegex(ValueError, "lacks current"):
            evaluate(self.repo, old, submission / "run", outcome, None, True)
        with self.assertRaisesRegex(ValueError, "requires a v3"):
            evaluate(self.repo, old, old / "run", outcome, None, True)
