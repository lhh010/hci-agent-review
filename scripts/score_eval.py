"""Recompute complete-case paired estimates and expose every missing observation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from gate import load, signature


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


def collect(case, base, label, root):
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
    times = {a["stage"]: a["seconds"] for a in attempts if a["completed"]}
    baseline = result["baseline"]
    added = result["probe"]["seconds"] + times["review_packet"] + times["run_agent"] + times["gate"]
    return dict(id=case["id"], split=case["split"], head=case["head"], label=label,
                baseline=baseline["decision"], probe=result["probe"]["decision"],
                deterministic=result["automated_decision"],
                agent=agent["decision"], improved=final["decision"],
                baseline_seconds=baseline["seconds"], improved_seconds=round(baseline["seconds"]+added, 3),
                deterministic_seconds=round(baseline["seconds"]+result["probe"]["seconds"], 3),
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
    args = parser.parse_args()
    registry = load(ROOT / "fixtures/cases.json")
    labels = load(args.labels)
    rows, missing = [], {}
    for case in registry["cases"]:
        try:
            rows.append(collect(case, registry["base"], label_for(labels, case["id"]), args.runs))
        except (OSError, KeyError, ValueError, TypeError) as exc:
            missing[case["id"]] = str(exc)
    analysis = {}
    for group in ("all", "development", "holdout"):
        part = [row for row in rows if group == "all" or row["split"] == group]
        analysis[group] = {arm: summarize(part, arm) for arm in ("baseline", "deterministic", "improved")}
    source = ("preregistered initial labels; independent human review pending"
              if args.labels == ROOT / "fixtures/initial-labels.json"
              else "labels loaded from " + str(args.labels))
    report = dict(label_source=source,
                  planned=len(registry["cases"]), complete=len(rows), missing=missing, summary=analysis, rows=rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Paired observations: {len(rows)} / {report['planned']}")


if __name__ == "__main__":
    main()
