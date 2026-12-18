"""Verify archived experiments and two live v3 decisions, including from an unpacked ZIP."""
import argparse
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FORMAL = Path("evaluation/functional/formal")


def read(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory, default .work/verify-<random>")
    parser.add_argument("--archive-only", action="store_true", help="skip live uv environments")
    args = parser.parse_args()
    if args.out:
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        (ROOT / ".work").mkdir(exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix="verify-", dir=ROOT / ".work"))
    print("Evidence:", out, flush=True)
    checks = []

    def run(name, *parts, code=0):
        print(name, flush=True)
        log = out / (name + ".log")
        result = subprocess.run([sys.executable, "-X", "utf8", *map(str, parts)], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log.write_bytes(result.stdout)
        require(result.returncode == code, f"{name}: expected exit {code}, got {result.returncode}, see {log}")
        checks.append(dict(step=name, exit=result.returncode))
        return log

    repo = out / "subject.git"
    run("prepare", "scripts/prepare.py", repo, "--include-holdout")
    run("tests", "-m", "unittest", "discover", "-s", "tests", "-v")
    for policy, runs, reference in [
        ("v2", "evaluation/runs", "evaluation/results.json"),
        ("v4", "iterations/v4/full/runs", "iterations/v4/full/results.json"),
    ]:
        score = out / (policy + ".json")
        run(policy, "scripts/score_eval.py", "--repo", repo, "--policy", policy,
            "--runs", runs, "--out", score)
        actual = read(score)
        require(actual["complete"] == 12 and actual == read(ROOT / reference), f"{policy} report differs")
        if policy == "v2":
            reviewed = read(ROOT / "evaluation/results-reviewed.json")
            require(all(reviewed[k] == v for k, v in actual.items() if k != "label_source"),
                    "reviewed report differs")
    formal = ROOT / FORMAL
    archive = {file.relative_to(formal).as_posix(): read(file)
               for file in [formal / "labels.json", *(formal / "runs").rglob("*.json")]}
    digest = hashlib.sha256(json.dumps(archive, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(digest == read(ROOT / "evaluation/receipts.json")["functional"], "functional archive changed")
    for name, flags in [("summary", []), ("first-run", ["--first-run"])]:
        result = run(name, "evaluation/functional/score_paired.py", FORMAL / "runs", *flags)
        require(read(result) == read(ROOT / FORMAL / (name + ".json")), f"{name} differs")
    run("comments", "scripts/review_comments.py", "--out", out / "comments.json")
    run("developer-view", "scripts/review_status.py")
    if not args.archive_only:
        registry = read(ROOT / "fixtures/cases.json")
        for key, decision, code in [("01", "pass", 0), ("05", "block", 1)]:
            head = next(c["head"] for c in registry["cases"] if c["id"] == key)
            refs = ["--repo", repo, "--base", registry["base"], "--head", head]
            fresh = out / ("fresh" + key)
            gate = out / ("final" + key + ".json")
            run("replay" + key, "scripts/replay.py", *refs, "--policy", "v3", "--out", fresh, code=code)
            run("gate" + key, "scripts/gate.py", *refs, "--require-v3", "--submission", "submissions/dev" + key,
                "--run", fresh, "--out", gate, code=code)
            record = read(gate)
            require(not record.get("evidence_error") and record["decision"] == decision
                    and record["head_sha"] == head and record["base_sha"] == registry["base"]
                    and record["baseline"] == "pass" and record["probe"] == decision
                    and record["agent_review"] and record["rule_version"] == "gate-v3",
                    f"unexpected gate receipt for {key}")
            checks[-1].update(head=head, decision=decision, reason=record["reason"])
    result = dict(archive_only=args.archive_only, checks=checks)
    (out / "verified.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("OK:", out / "verified.json")


if __name__ == "__main__":
    main()
