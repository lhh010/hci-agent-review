"""Recompute complete-case paired estimates and expose every missing observation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

import math
import subprocess
import sys
import tempfile

from gate import evaluate, load, require, signature


ROOT = Path(__file__).resolve().parents[1]


def summarize(rows, arm):
    counts = Counter()
    for row in rows:
        truth = row["label"] == "block"
        intercept = row[arm] in {"review", "block"}
        counts[("TP" if intercept else "FN") if truth else ("FP" if intercept else "TN")] += 1
    tp, fn, fp, tn = (counts[k] for k in ("TP", "FN", "FP", "TN"))
    times = [row[arm + "_seconds"] for row in rows]
    return dict(TP=tp, FN=fn, FP=fp, TN=tn,
                miss=dict(n=fn, denominator=tp+fn, rate=fn/(tp+fn) if tp+fn else None),
                false_block=dict(n=fp, denominator=fp+tn, rate=fp/(fp+tn) if fp+tn else None),
                median_seconds=round(median(times), 3) if times else None,
                manual=sum(row[arm] == "review" for row in rows),
                manual_rate=(sum(row[arm] == "review" for row in rows)/len(rows) if rows else None),
                total=len(rows))


def duration(value):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, "invalid duration")
    return value


def check_labels(labels, registry):
    ids = [c["id"] for c in registry["cases"]]
    require(len(ids) == len(set(ids)) == 12 and set(labels) == set(ids), "case list mismatch")
    values = {key: label_for(labels, key) for key in ids}
    require(Counter(values.values()) == {"pass": 6, "block": 6}, "invalid label distribution")
    require(values == load(ROOT / "fixtures/reviewed-labels.json")
            and signature(values) == load(ROOT / "evaluation/receipts.json")["labels"],
            "labels differ from the reviewed registry")
    return values


def collect(case, base, label, root, repo, policy, digest=None):
    d = root / case["id"]
    result = load(d / "run/result.json")
    agent = load(d / "agent.json")
    final = load(d / "final.json")
    if any((v["base_sha"], v["head_sha"]) != (base, case["head"]) for v in (result, agent, final)):
        raise ValueError("SHA mismatch")
    if (final.get("evidence_error") or final.get("agent_review") != agent
            or agent["input_sha256"] != signature(load(d / "input.json"))
            or result["automated_decision"] == "infrastructure_error"):
        raise ValueError("missing or inconsistent evidence")
    attempts = [json.loads(line) for line in (d / "attempts.jsonl").read_text("utf-8").splitlines()]
    require(result.get("policy", "v2") == policy, "wrong replay policy")
    outcome = dict(base_sha=base, head_sha=case["head"])
    decision, reason = evaluate(repo, d, d / "run", outcome, None)
    outcome.update(decision=decision, reason=reason, human_review=None)
    require(all(final[k] == v for k, v in outcome.items()), "stored gate differs from recomputation")
    stages = [result[k] for k in ("baseline", "probe", "targeted") if k in result]
    deterministic = "block" if any(s["decision"] == "block" for s in stages) else "pass"
    require(result["automated_decision"] == deterministic, "inconsistent automated decision")
    expected = {"replay": int(deterministic == "block"), "review_packet": 0,
                "run_agent": 0, "gate": {"pass": 0, "block": 1, "review": 2}[decision]}
    times = {}
    for a in attempts:
        name = a["stage"]
        require(name in expected and a["completed"] is (a["exit_code"] == expected[name]),
                "inconsistent attempt")
        duration(a["seconds"])
        if a["completed"]:
            require(name not in times, "duplicate completed stage")
            times[name] = a["seconds"]
    require(times.keys() == expected.keys(), "missing completed stage")
    runtime = sum(duration(stage["seconds"]) for stage in stages)
    require(duration(agent["seconds"]) <= times["run_agent"] + .01 and
            duration(result["setup"]["seconds"]) + runtime <= times["replay"] + .01, "inconsistent timing")
    if digest is not None:
        require(signature([result, attempts, agent, final]) == digest, "archived receipt changed")
    baseline = result["baseline"]
    added = sum(times[k] for k in ("review_packet", "run_agent", "gate"))
    return dict(id=case["id"], split=case["split"], head=case["head"], label=label,
                baseline=baseline["decision"], probe=result["probe"]["decision"],
                deterministic=result["automated_decision"],
                agent=agent["decision"], improved=final["decision"],
                baseline_seconds=baseline["seconds"], improved_seconds=round(runtime+added, 3),
                deterministic_seconds=round(runtime, 3),
                setup_seconds=result["setup"]["seconds"], agent_seconds=agent["seconds"],
                high_risk_files=final["high_risk_files"])


def label_for(labels, case_id):
    entry = labels[case_id]
    return entry["initial"] if isinstance(entry, dict) else entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", type=Path, default=ROOT / "evaluation/runs")
    parser.add_argument("--labels", type=Path, default=ROOT / "fixtures/initial-labels.json",
                        help="label file; entries may use the initial-labels shape or plain pass/block strings")
    parser.add_argument("--repo", type=Path, help="prepared repository including holdout")
    parser.add_argument("--policy", choices=("v2", "v4"), default="v2")
    parser.add_argument("--replication", action="store_true", help="fresh runs only, without archive pin")
    args = parser.parse_args()
    registry = load(ROOT / "fixtures/cases.json")
    labels = check_labels(load(args.labels), registry)
    pins = load(ROOT / "evaluation/receipts.json")
    require(signature(registry) == pins["registry"], "registry changed")
    rows, missing = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        repo = args.repo or Path(tmp) / "subject.git"
        if not args.repo:
            subprocess.run([sys.executable, str(ROOT / "scripts/prepare.py"), str(repo),
                            "--include-holdout"], check=True)
        for case in registry["cases"]:
            key = case["id"]
            try:
                digest = None if args.replication else pins[args.policy][key]
                rows.append(collect(case, registry["base"], labels[key], args.runs, repo, args.policy, digest))
            except (OSError, KeyError, ValueError, TypeError, subprocess.CalledProcessError) as exc:
                missing[key] = str(exc)
    analysis = {}
    for group in ("all", "development", "holdout"):
        part = [row for row in rows if group == "all" or row["split"] == group]
        analysis[group] = {arm: summarize(part, arm) for arm in ("baseline", "deterministic", "improved")}
    source = ("preregistered initial labels; independent human review pending"
              if args.labels == ROOT / "fixtures/initial-labels.json"
              else "labels loaded from " + str(args.labels))
    if args.replication:
        source = "new replication / " + args.policy + " / reviewed labels"
    elif args.policy == "v4":
        source = "post hoc v4 / reviewed labels"
    report = dict(label_source=source,
                  planned=len(registry["cases"]), complete=len(rows), missing=missing, summary=analysis, rows=rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Paired observations: {len(rows)} / {report['planned']}")
    if missing:
        raise SystemExit(str(missing))


if __name__ == "__main__":
    main()
