"""Recompute first decisions and paired metrics from recorded functional evidence."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score(root, first_run=False):
    labels = read(HERE / "formal/labels.json")
    freeze = read(root / "environment.json")["freeze"]
    suites = {r["id"]: r for r in read(root / "suite/runs.json")["cases"]}
    sources = {r["id"]: r for r in read(HERE / "sources/index.json")}
    cases = []
    for label in labels:
        name = label["id"]
        folder = root / name
        prior = folder / "before-recovery.json"
        r = read(prior if first_run and prior.exists() else folder / "result.json")
        suite = suites[name]
        log = (root / "suite" / suite["log"]).read_text("utf-8")
        require(hashlib.sha256(log.encode()).hexdigest() == suite["logSha256"], f"{name}: suite log changed")
        require(r["freeze"] == freeze and r["head"] == suite["head"] == label["head"] == sources[name]["head"]
                and r["base"] == sources[name]["base"] and suite["tree"] == sources[name]["tree"],
                f"{name}: stale evidence")
        observations = r["probe"]["observations"]
        a = "block" if suite["exitCode"] else "pass"
        b = "pass" if a == "pass" and all(row["meets"] for row in observations) else "block"
        require((a, b) == (r["A"]["decision"], r["B"]["decision"]), f"{name}: A/B disagree")
        item = dict(id=name, label=label["label"], A=a, B=b, C=None, seconds={k:r[k]["seconds"] for k in "AB"})
        if "C" in r:
            packet, agent = read(folder/"input.json"), read(folder/r["agentFile"])
            encoded = json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()
            with ZipFile(HERE / "review-packets" / (name + ".zip")) as z:
                require(packet["diff"] == z.read("change.diff").decode()
                        and packet["requirement"] == z.read("review.md").decode().splitlines()[2],
                        f"{name}: review input differs from candidate")
            require(agent["input_sha256"] == hashlib.sha256(encoded).hexdigest()
                    and agent["head_sha"] == packet["head_sha"] == r["head"]
                    and agent["base_sha"] == packet["base_sha"] == r["base"]
                    and packet["tests"]["log"] == log and packet["observations"] == observations,
                    f"{name}: agent evidence mismatch")
            extra = r["supplement"]
            require(bool(extra) == (agent["supplemental"]=="run"), f"{name}: missing supplemental evidence")
            failed = extra and not all(row["meets"] for row in extra["observations"])
            c = "block" if b=="block" or failed else ("pass" if agent["decision"]=="pass" else "review")
            require(c == r["C"]["decision"], f"{name}: C disagrees")
            item.update(C=c, agent=agent["decision"], human=r["human"], supplemental=bool(extra))
            item["seconds"]["C"] = r["C"]["seconds"]
            require(r["C"]["seconds"] == round(r["B"]["seconds"] + r["attempts"][-1]["seconds"]
                    + (extra["seconds"] if extra else 0), 3), f"{name}: C timing differs")
        require(r["A"]["seconds"] == suite["seconds"] and r["B"]["seconds"] ==
                round(suite["seconds"] + r["probe"]["seconds"], 3), f"{name}: A/B timing differs")
        item["firstInterception"] = next((k for k in "ABC" if item[k] in ("block","review")), None)
        cases.append(item)
    metrics = {}
    for group in "ABC":
        rows = [r for r in cases if r[group] is not None]
        negative = [r for r in rows if r["label"]=="pass"]
        positive = [r for r in rows if r["label"]=="block"]
        metrics[group] = dict(completed=len(rows), eligible=len(labels),
            missed=[sum(r[group]=="pass" for r in positive),len(positive)],
            falseInterceptions=[sum(r[group]!="pass" for r in negative),len(negative)],
            humanQueue=[sum(r[group]=="review" for r in rows),len(rows)],
            medianSeconds=round(median(r["seconds"][group] for r in rows),3) if rows else None)
    return dict(freeze=freeze, cases=cases, metrics=metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("--first-run",action="store_true", help="use the receipts before quota recovery")
    args=parser.parse_args()
    print(json.dumps(score(args.results, args.first_run),indent=2,ensure_ascii=False))
