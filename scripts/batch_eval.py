"""Collect/resume the locked paired runs. Truth labels are not inputs to this command."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

from gate import load


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evaluation/runs"


def stamp():
    return datetime.now(timezone.utc).isoformat()


def step(name, args, directory, accepted):
    start = time.monotonic()
    started = stamp()
    proc = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / (name + ".py")), *map(str, args)],
                          cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    ok = proc.returncode in accepted
    record = dict(stage=name, started=started, seconds=round(time.monotonic()-start, 3),
                  exit_code=proc.returncode, completed=ok)
    with (directory / "attempts.jsonl").open("a", encoding="utf-8") as out:
        out.write(json.dumps(record) + "\n")
    print(directory.name, name, proc.returncode, flush=True)
    if not ok:
        log = directory / ("failure-" + str(time.time_ns()) + ".log")
        log.write_bytes(proc.stdout)
        raise SystemExit(f"Stopped at {directory.name}/{name}; see {log}")


def check_receipt(directory):
    """A hard failure can exit 1 even if the model response was rejected."""
    final = load(directory / "final.json")
    if (final.get("evidence_error") or not final.get("agent_review")
            or final["agent_review"] != load(directory / "agent.json")):
        raise ValueError(f"{directory.name}: review evidence rejected: {final.get('evidence_error')}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--stage", choices=("tests", "reviews"), required=True)
    p.add_argument("--out-dir", type=Path, default=OUT, help="checkpoint directory, empty for a fresh replication")
    p.add_argument("--policy", choices=("v2", "v4"), default="v2")
    args = p.parse_args()
    if args.policy != "v2" and args.out_dir.resolve() == OUT.resolve():
        p.error("use a separate --out-dir for post-hoc checks")
    manifest = load(ROOT / "fixtures/cases.json")
    for c in manifest["cases"]:
        d = args.out_dir.resolve() / c["id"]
        d.mkdir(parents=True, exist_ok=True)
        refs = ["--repo", args.repo.resolve(), "--base", manifest["base"], "--head", c["head"]]
        run = d / "run"
        result = run / "result.json"
        if result.exists() and load(result).get("policy", "v2") != args.policy:
            p.error("checkpoint policy mismatch")
        if args.stage == "tests":
            if not result.exists() or load(result)["automated_decision"] == "infrastructure_error":
                if run.exists():
                    run.rename(d / ("incomplete-run-" + str(time.time_ns())))
                step("replay", [*refs, "--policy", args.policy, "--out", run], d, (0, 1))
            if not (d / "input.json").exists():
                step("review_packet", [*refs, "--result", result, "--out", d / "input.json"], d, (0,))
            continue
        if not (d / "agent.json").exists():
            step("run_agent", ["--input", d / "input.json", "--out", d / "agent.json",
                               "--model", "gpt-6-astra", "--effort", "high"], d, (0,))
        if not (d / "final.json").exists():
            step("gate", [*refs, "--run", run, "--submission", d, "--out", d / "final.json"], d, (0, 1, 2))
        check_receipt(d)


if __name__ == "__main__":
    main()
