"""Replay the frozen functional A/B/C experiment; use a new output directory."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from run_original_suite import run_batch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL = "gpt-6-astra"
EXTRA = {"pages": "35 shifted page numbers (3 through 37) with a 24-page budget",
         "office": "request page 1 of both two-page native source documents and verify the red marker",
         "chapters": "two-chapter project, slash-adjacent strong and a .py suffix in chapter two",
         "svg": "measure a half-inch square in the generated PDF"}


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def probe(python, family, extra=False):
    args = [str(python), "-X", "utf8", str(HERE / "probe.py"), family]
    if extra:
        args.append("--extra")
    start = time.monotonic()
    output = subprocess.run(args, capture_output=True, timeout=240)
    if output.returncode:
        raise RuntimeError(output.stderr.decode("utf-8", errors="replace")[-1600:])
    rows = json.loads(output.stdout)
    if not rows or any(type(r["meets"]) is not bool for r in rows):
        raise ValueError("invalid probe observations")
    return dict(observations=rows, seconds=round(time.monotonic()-start, 3),
                decision="pass" if all(r["meets"] for r in rows) else "block")


def run(out, cache):
    freeze = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT):
        raise ValueError("tracked files must match the frozen checkout")
    cases = {r["id"]: r for r in read(HERE / "constructor/manifest.json")}
    packets = {r["id"]: r for r in read(HERE / "review-packets/index.json")}
    rules = (HERE / "formal/rules.txt").read_text("utf-8")
    out.mkdir(parents=True, exist_ok=False)
    save(out/"environment.json", dict(freeze=freeze, started=datetime.now(timezone.utc).isoformat(),
         model=MODEL, effort="high", uv=subprocess.check_output(["uv","--version"],text=True).strip()))

    def evaluate(case, source, python, suite):
        case_id = case["id"]
        family = cases[case_id]["family"]
        record = dict(id=case_id, base=case["base"], head=case["head"], freeze=freeze,
                      A=dict(decision="block" if suite["exitCode"] else "pass", seconds=suite["seconds"]))
        folder = out / case_id
        folder.mkdir()
        save(folder/"result.json",record)
        record["probe"] = probe(python, family)
        b = "block" if "block" in (record["A"]["decision"], record["probe"]["decision"]) else "pass"
        record["B"] = dict(decision=b, seconds=round(suite["seconds"]+record["probe"]["seconds"],3))
        save(folder/"result.json",record)
        archive = HERE / "review-packets" / (case_id+".zip")
        if packets[case_id]["head"] != case["head"] or digest(archive.read_bytes()) != packets[case_id]["zipSha256"]:
            raise ValueError("candidate identity mismatch")
        with ZipFile(archive) as z:
            requirement = z.read("review.md").decode().splitlines()[2]
            diff = z.read("change.diff").decode()
        packet = dict(base_sha=case["base"], head_sha=case["head"], requirement=requirement,
                      review_rules=rules, diff=diff, tests=dict(count=suite["tests"], summary=suite["summary"],
                      log=(out/"suite"/suite["log"]).read_text("utf-8")),
                      observations=record["probe"]["observations"], available_supplement=EXTRA[family])
        save(folder/"input.json",packet)
        attempts = []
        for attempt in (1, 2):
            start = time.monotonic()
            answer = folder / f"agent-{attempt}.json"
            with (out/f".cli-{case_id}-{attempt}.log").open("wb") as stream:
                response = subprocess.run([sys.executable, str(ROOT/"scripts/run_agent.py"),
                    "--model", MODEL, "--effort","high","--input",str(folder/"input.json"),"--out",str(answer)],
                    stdout=stream,stderr=subprocess.STDOUT)
            attempts.append(dict(exit_code=response.returncode, seconds=round(time.monotonic()-start,3)))
            record["attempts"] = attempts
            save(folder/"result.json",record)
            if response.returncode:
                continue
            agent = read(answer)
            valid = agent.get("decision") in ("pass","block","review") and agent.get("supplemental") in ("none","run")
            fs = agent.get("findings")
            valid = valid and isinstance(fs,list) and bool(agent.get("reason")) and (agent["decision"]=="pass" or fs)
            for f in fs if isinstance(fs,list) else []:
                file = f.get("file","") if isinstance(f,dict) else ""
                if not file or ("+++ b/"+file+"\n") not in diff.replace("\r\n","\n"):
                    valid=False
                    break
                lines=(source/file).read_text("utf-8").splitlines()
                valid = valid and type(f.get("line")) is int and 1<=f["line"]<=len(lines) and f.get("severity") in ("P0","P1","P2") and all(isinstance(f.get(k),str) and f[k].strip() for k in ("action","evidence"))
            if valid:
                break
            attempts[-1]["error"]="invalid review schema or target location"
        else:
            record["C_error"]="no valid independent review after two attempts"
            save(folder/"result.json",record)
            return
        extra = probe(python, family, True) if agent["supplemental"]=="run" else None
        c = "block" if b=="block" or (extra and extra["decision"]=="block") else (
            "pass" if agent["decision"]=="pass" else "review")
        record.update(agentFile=answer.name, supplement=extra,
                      C=dict(decision=c, seconds=round(record["B"]["seconds"]+attempts[-1]["seconds"]+
                          (extra["seconds"] if extra else 0),3)),
                      human="pending" if c=="review" else "not_requested")
        save(folder/"result.json",record)
        print(case_id, record["A"]["decision"], b, c, flush=True)

    run_batch(out/"suite", cache, True, evaluate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--typst-cache",type=Path, required=True)
    args=parser.parse_args()
    run(args.out.resolve(),args.typst_cache.resolve())
