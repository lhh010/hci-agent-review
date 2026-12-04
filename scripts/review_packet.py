"""Build the label-free input for a reviewer from a completed replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import targeted
import targeted_v4


ROOT = Path(__file__).resolve().parents[1]


def build(repo, base_ref, head_ref, result_path):
    result = json.loads(result_path.read_text(encoding="utf-8"))
    def git(*parts):
        return subprocess.check_output(["git", "-C", str(repo), *parts]).decode("utf-8")

    base, head = [git("rev-parse", "--verify", ref + "^{commit}").strip() for ref in (base_ref, head_ref)]
    contract = (ROOT / "protocol.md").read_text("utf-8")
    if (base, head) != (result["base_sha"], result["head_sha"]):
        raise ValueError("test evidence belongs to a different change")
    if result["rule_sha256"] != hashlib.sha256(contract.encode()).hexdigest():
        raise ValueError("protocol changed since replay")
    if result["probe_sha256"] != hashlib.sha256((ROOT / "scripts/probe.py").read_text("utf-8").encode()).hexdigest():
        raise ValueError("probe changed since replay")
    baseline = result["baseline"]
    # Supply actual unittest failure details as well as the aggregate result.
    log = (result_path.parent / "baseline.log").read_text("utf-8")
    packet = dict(review_rules=(ROOT / "review.md").read_text("utf-8"),
                  contract=contract.partition("## 对照与标注")[0], base_sha=base, head_sha=head,
                  diff=git("diff", "--no-ext-diff", "--no-color", "--unified=6", base, head),
                  tests={"decision": baseline["decision"], "tests": baseline["tests"],
                         "log": log, "probe": result["probe"]})
    files = git("diff", "--name-only", base, head).splitlines()
    module = {"v3": targeted, "v4": targeted_v4}.get(result.get("policy"))
    if module is not None and module.selected(files):
        stage = result["targeted"]
        if stage["policy_sha256"] != module.version():
            raise ValueError("change-specific policy changed since replay")
        packet["tests"]["targeted"] = {key: stage[key] for key in
                                      ("policy_sha256", "observations", "checks", "decision", "failures", "format_only")}
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        packet = build(args.repo, args.base, args.head, args.result)
    except ValueError as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(packet, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
