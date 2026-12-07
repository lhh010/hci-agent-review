"""Collect line-anchored comments from the functional candidate reviews."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1] / "evaluation" / "functional"
MARKER = re.compile(r"# \[REVIEW\]\[(P0|P1|P2|建议|说明)\]\[([^\]]+)\] (.+)")
HUNK = re.compile(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def parse_comments(original, annotated, case):
    lines = original.splitlines()
    index = 0
    old_path = new_path = None
    old = new = None
    pending, comments = [], []
    for line in annotated.splitlines():
        if line.startswith("#"):
            marker = MARKER.fullmatch(line)
            if marker:
                pending.append(marker.groups())
            elif index or "[REVIEW]" in line:
                raise ValueError(f"{case['id']}: invalid review marker: {line}")
            continue
        if index >= len(lines) or line != lines[index]:
            raise ValueError(f"{case['id']}: annotated patch differs at patch line {index + 1}")
        index += 1
        if line.startswith("diff --git "):
            old_path = new_path = old = new = None
        hunk = HUNK.match(line)
        anchor = None
        if hunk:
            old, new = map(int, hunk.groups())
        elif old is None:
            if line.startswith("--- a/"):
                old_path = line[6:]
            if line.startswith("+++ b/"):
                new_path = line[6:]
        elif line.startswith(("+", "-", " ")):
            removed = line.startswith("-")
            anchor = (old_path, "base", old) if removed else (new_path, "head", new)
            old += not line.startswith("+")
            new += not removed
        if pending and (not anchor or not anchor[0]):
            raise ValueError(f"{case['id']}: comment must precede a code line inside a hunk")
        for priority, category, body in pending:
            path, side, number = anchor
            if not category.strip() or not body.strip():
                raise ValueError("empty comment")
            key = [case["id"], case["base"], case["head"], *anchor, priority, category, body]
            digest = hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest()
            comments.append(dict(id=case["id"] + "-" + digest[:16], file=path, side=side, line=number,
                                 priority=priority, category=category, body=body,
                                 status="note" if priority == "说明" else "open"))
        pending.clear()
    if pending or index != len(lines):
        raise ValueError(f"{case['id']}: incomplete patch or dangling comment")
    return comments


def apply_responses(comments, responses):
    by_id = {c["id"]: c for c in comments}
    if len(by_id) != len(comments):
        raise ValueError("duplicate anchored comment")
    if not isinstance(responses, list):
        raise ValueError("comment responses must be a list")
    for response in responses:
        comment = by_id.get(response["id"])
        if not comment or comment["status"] != "open":
            raise ValueError(f"unknown, duplicate or informational response: {response['id']}")
        if response["status"] not in {"addressed", "deferred", "dismissed"} or not all(
            isinstance(response.get(k), str) and response[k].strip() for k in ("reviewer", "reason", "evidence")
        ):
            raise ValueError(f"incomplete disposition for {comment['id']}")
        comment.update(status=response["status"], response=response)


def collect(directory):
    records = []
    for case in json.loads((ROOT / "review-packets/index.json").read_bytes()):
        folder = directory / case["id"]
        decision = json.loads((folder / "decision.json").read_bytes())
        if any(decision[k] != case[k] for k in ("id", "base", "head")):
            raise ValueError(f"{folder.name}: decision belongs to another candidate")
        archive = ROOT / "review-packets" / (folder.name + ".zip")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != case["zipSha256"]:
            raise ValueError(f"{folder.name}: original packet checksum mismatch")
        with ZipFile(archive) as packet:
            original = packet.read("change.diff").decode("utf-8")
        if original.splitlines() != (folder / "change.diff").read_text("utf-8").splitlines():
            raise ValueError(f"{folder.name}: original patch changed")
        annotated = folder / "commented_change.diff"
        comments = parse_comments(original, annotated.read_text("utf-8"), case) if annotated.exists() else []
        responses = folder / "comment_responses.json"
        apply_responses(comments, json.loads(responses.read_bytes()) if responses.exists() else [])
        records.append(dict(id=case["id"], base=case["base"], head=case["head"], reviewer=decision["reviewer"],
                            expected=decision["expected"], annotated=annotated.exists(), comments=comments))
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", type=Path, default=ROOT / "annotations")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    records = collect(args.annotations)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for record in records:
        if record["annotated"]:
            print(record["id"], {level: sum(c["priority"] == level for c in record["comments"])
                                 for level in ("P0", "P1", "P2", "建议", "说明")})
