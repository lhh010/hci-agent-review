"""Resolve the subjects selected by a course PR or an explicit workflow dispatch."""
import json
import os
from pathlib import Path
import re
import subprocess


def targets(event, kind, cases):
    known = {c["id"]: c for c in cases["cases"] if c["split"] == "development"}
    if kind == "workflow_dispatch":
        ids = {event["inputs"]["sample"]}
    else:
        pr = event["pull_request"]
        changes = subprocess.check_output(["git", "diff", "--no-renames", "--name-only",
                                           pr["base"]["sha"] + "..." + pr["head"]["sha"]], encoding="utf-8")
        ids = set()
        for path in changes.splitlines():
            if path.startswith("requests/") and Path(path).is_file():
                request = json.loads(Path(path).read_text("utf-8"))
                i = request["sample"]
                if request["base_sha"] != cases["base"] or request["head_sha"] != known[i]["head"]:
                    raise ValueError("requested commits differ from registered subject")
                ids.add(i)
            if path.startswith("submissions/"):
                match = re.fullmatch(r"submissions/dev(\d\d)/.+", path)
                if not match:
                    raise ValueError("unrecognized course submission: " + path)
                ids.add(match[1])
    return [dict(sample=i, base=cases["base"], head=known[i]["head"]) for i in sorted(ids)]


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text("utf-8"))
    cases = json.loads(Path("fixtures/cases.json").read_text("utf-8"))
    rows = targets(event, os.environ["GITHUB_EVENT_NAME"], cases)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        print("matrix=" + json.dumps(rows), file=out)
