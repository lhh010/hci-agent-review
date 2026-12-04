"""Decide pass, block or review for a pair of exact subject commits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import targeted
import targeted_v4

from review_packet import ROOT, build


HIGH_RISK = {"src/typeset_mcp/server.py", "src/typeset_mcp/errors.py", "src/typeset_mcp/jsonio.py"}
EXPECTED_CASES = {"directory", "encoding", "missing-pdf"}


def load(path):
    return json.loads(path.read_text("utf-8"))


def signature(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args]).decode("utf-8").strip()


def verify_run(directory, repo, base, head):
    result = load(directory / "result.json")
    packet = build(repo, base, head, directory / "result.json")
    changed = git(repo, "diff", "--name-only", base, head).splitlines()
    require(changed == result["changed_files"], "changed-file list differs from Git")
    lock = subprocess.check_output(["git", "-C", str(repo), "show", head + ":uv.lock"])
    require(hashlib.sha256(lock).hexdigest() == result["lock_sha256"], "dependency lock changed")
    module = {"v3": targeted, "v4": targeted_v4}.get(result.get("policy"))
    extra = module is not None and bool(module.selected(changed))
    stages = ["setup", "baseline", "probe"]
    if extra:
        stages.append("targeted")
    for stage in stages:
        log = (directory / (stage + ".log")).read_text("utf-8")
        require(hashlib.sha256(log.encode()).hexdigest() == result[stage]["log_sha256"],
                f"{stage} log does not match receipt")
    require(result["setup"]["exit_code"] == 0, "dependency installation incomplete")
    baseline = result["baseline"]
    summary = re.search(r"^Ran (\d+) tests? in ", packet["tests"]["log"], re.M)
    require(summary and int(summary[1]) == baseline["tests"], "test count disagrees with log")
    expected_summary = r"^OK(?:\s*\(.*\))?\s*$" if baseline["decision"] == "pass" else r"^FAILED \("
    require(re.search(expected_summary, packet["tests"]["log"], re.M), "test outcome disagrees with log")
    require(baseline["tests"] > 0 and
            (baseline["decision"], baseline["exit_code"]) in {("pass", 0), ("block", 1)},
            "full test suite incomplete")
    probe = result["probe"]
    cases = probe["cases"]
    recorded_cases, _ = json.JSONDecoder().raw_decode((directory / "probe.log").read_text("utf-8").lstrip())
    require(recorded_cases == cases, "probe responses disagree with log")
    require(probe["exit_code"] == 0 and len(cases) == len(EXPECTED_CASES)
            and {c["case"] for c in cases} == EXPECTED_CASES
            and all(type(c["passed"]) is bool for c in cases), "required probe cases incomplete")
    require(probe["decision"] == ("pass" if all(c["passed"] for c in cases) else "block"),
            "probe summary inconsistent")
    require(("targeted" in result) == extra, "change-specific evidence does not match policy")
    if extra:
        stage = result["targeted"]
        observed, _ = json.JSONDecoder().raw_decode((directory / "targeted.log").read_text("utf-8").lstrip())
        require(stage["exit_code"] == 0 and observed == stage["observations"],
                "change-specific check incomplete or inconsistent with log")
        refs = {"base": base, "head": head}
        derived = module.assess(observed, changed, lambda side: git(repo, "show", refs[side]+":"+targeted.JSONIO))
        require(all(stage[k] == v for k, v in derived.items()), "change-specific decision inconsistent")
    return result, packet


def human_record(event, env):
    if env.get("GITHUB_ACTIONS") == "true":
        if env.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
            return None
        inputs = event.get("inputs", {})
        if inputs.get("human_decision") not in {"approve", "reject"}:
            return None
        return dict(base_sha=inputs.get("reviewed_base"), head_sha=inputs.get("reviewed_head"),
                    reviewer=env["GITHUB_ACTOR"], reason=inputs.get("reason"),
                    decision=inputs["human_decision"], source="github.workflow_dispatch",
                    run_id=env["GITHUB_RUN_ID"])
    return None


def meaningful(value):
    return isinstance(value, str) and bool(value.strip())


def evaluate(repo, submission, run, outcome, human, require_v3=False):
    base, head = outcome["base_sha"], outcome["head_sha"]
    require(all(len(s) == 40 and git(repo, "rev-parse", s + "^{commit}") == s for s in (base, head)),
            "target must contain full Git commit IDs")
    live, _ = verify_run(run, repo, base, head)
    require(not require_v3 or live.get("policy") == "v3", "current gate requires a v3 replay")
    high_risk = HIGH_RISK.intersection(live["changed_files"])
    extra = live.get("targeted", {})
    if extra:
        outcome["targeted"] = {k: extra[k] for k in ("checks", "failures", "format_only", "decision", "policy_sha256")}
        if extra["format_only"]:
            high_risk.discard(targeted.JSONIO)
    outcome["rule_version"] = "gate-" + live.get("policy", "v2")
    high_risk = sorted(high_risk)
    outcome.update(changed_files=live["changed_files"], high_risk_files=high_risk,
                   ci_run=live["ci_run"], baseline=live["baseline"]["decision"], probe=live["probe"]["decision"])
    hard_failure = "block" in (outcome["baseline"], outcome["probe"], extra.get("decision"))
    # A known deterministic failure remains blocked even if review evidence is missing.
    if hard_failure:
        outcome.update(decision="block", reason="required automated check failed")
    archived, packet = verify_run(submission / "run", repo, base, head)
    for key in ("policy_sha256", "checks", "format_only", "failures", "decision"):
        require(archived.get("targeted", {}).get(key) == extra.get(key), "agent lacks current change-specific evidence")
    require(signature(packet) == signature(load(submission / "input.json")), "archived review input is stale")
    require(archived["baseline"]["decision"] == live["baseline"]["decision"]
            and archived["baseline"]["tests"] == live["baseline"]["tests"]
            and {c["case"]: c["passed"] for c in archived["probe"]["cases"]}
            == {c["case"]: c["passed"] for c in live["probe"]["cases"]}, "replay outcomes changed")
    agent = load(submission / "agent.json")
    require(agent["input_sha256"] == signature(packet) and agent["base_sha"] == base
            and agent["head_sha"] == head, "agent reviewed different input or commits")
    require(all(meaningful(agent[k]) for k in ("agent", "model", "reason", "mode"))
            and agent["decision"] in {"pass", "block", "review"}
            and isinstance(agent["findings"], list), "invalid agent review")
    require(agent["decision"] == "pass" or agent["findings"], "missing actionable findings")
    for finding in agent["findings"]:
        require(finding["file"] in live["changed_files"] and type(finding["line"]) is int
                and 1 <= finding["line"] <= len(git(repo, "show", head + ":" + finding["file"]).splitlines())
                and all(meaningful(finding[k]) for k in ("type", "severity", "evidence", "action")),
                "invalid finding or target location")
    outcome.update(agent_review=agent, reviewed_input_sha256=signature(packet))
    if hard_failure or agent["decision"] == "block":
        return "block", "required test or agent review identified a regression"
    if human is not None:
        require(human["head_sha"] == head and human["base_sha"] == base and meaningful(human["reviewer"])
                and meaningful(human["reason"]) and human["decision"] in {"approve", "reject"},
                "human review is incomplete or belongs to another change")
        outcome["human_review"] = human
        return ("pass" if human["decision"] == "approve" else "block"), human["reason"]
    if high_risk or agent["decision"] == "review":
        return "review", "human decision required for this commit"
    return "pass", "current test and agent evidence complete"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True, help="fresh replay directory")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--human", type=Path, help="locally supplied human decision")
    parser.add_argument("--require-v3", action="store_true")
    args = parser.parse_args()
    outcome = dict(base_sha=args.base, head_sha=args.head, decision="review", agent_review=None,
                   human_review=None, rule_version="gate-v3" if args.require_v3 else "gate-v2", ci_run=os.getenv("GITHUB_RUN_ID"),
                   rules_sha256=signature((ROOT / "review.md").read_text("utf-8")),
                   gate_sha256=signature(Path(__file__).read_text("utf-8")))
    try:
        event_path = os.getenv("GITHUB_EVENT_PATH")
        event = load(Path(event_path)) if event_path else {}
        pr = event.get("pull_request", {})
        outcome.update(course_sha=os.getenv("GITHUB_SHA"), pr_base=pr.get("base", {}).get("sha"),
                       pr_head=pr.get("head", {}).get("sha"))
        human = human_record(event, os.environ)
        if args.human:
            require(os.getenv("GITHUB_ACTIONS") != "true", "CI human decisions must come from GitHub")
            human = load(args.human)
        outcome["decision"], outcome["reason"] = evaluate(args.repo, args.submission, args.run, outcome, human, args.require_v3)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        outcome["evidence_error"] = str(exc)
        outcome.setdefault("reason", "required evidence missing, inconsistent or stale")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(outcome, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(outcome["decision"], outcome["reason"], outcome.get("evidence_error", ""))
    return {"pass": 0, "block": 1, "review": 2}[outcome["decision"]]


if __name__ == "__main__":
    sys.exit(main())
