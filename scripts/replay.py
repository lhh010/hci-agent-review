"""Replay the original suite and the supplemental probe on one immutable snapshot."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "scripts/probe.py"


def invoke(command, snapshot, env, timeout):
    start = time.monotonic()
    try:
        run = subprocess.run(command, cwd=snapshot, env=env, capture_output=True,
                             timeout=timeout, encoding="utf-8", errors="replace")
        return run.returncode, run.stdout, run.stderr, round(time.monotonic() - start, 3)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, "", str(exc), round(time.monotonic() - start, 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    def git(*command):
        return subprocess.check_output(["git", "-C", str(args.repo), *command])

    base, head = [git("rev-parse", "--verify", ref + "^{commit}").decode().strip()
                  for ref in (args.base, args.head)]
    git("merge-base", "--is-ancestor", base, head)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    def digest(content):
        return hashlib.sha256(content).hexdigest()

    report = dict(base_sha=base, head_sha=head,
                  changed_files=git("diff", "--name-only", base, head).decode().splitlines(),
                  lock_sha256=digest(git("show", head + ":uv.lock")),
                  rule_sha256=digest((ROOT / "protocol.md").read_bytes().replace(b"\r\n", b"\n")),
                  probe_sha256=digest(PROBE.read_bytes().replace(b"\r\n", b"\n")),
                  ci_run=os.environ.get("GITHUB_RUN_ID"), agent_review="pending", human_review="pending")
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(git("archive", "--format=zip", head))) as archive:
            archive.extractall(snapshot)
        # Several upstream setUpClass methods expect this ignored directory to exist.
        (snapshot / ".tmp").mkdir(exist_ok=True)
        env = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
            env.pop(key, None)
        env["PYTHONUTF8"] = "1"
        python = snapshot / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
        def run(stage, command, timeout):
            code, stdout, stderr, seconds = invoke(command, snapshot, env, timeout)
            log = "\n".join(part.rstrip("\r\n") for part in (stdout, stderr) if part) + "\n"
            for prefix in (repr(str(snapshot))[1:-1], snapshot.as_uri(), str(snapshot), snapshot.as_posix()):
                log = log.replace(prefix, "<snapshot>")
            (out / (stage + ".log")).write_text(log, encoding="utf-8")
            report[stage] = dict(exit_code=code, seconds=seconds, log=stage + ".log",
                                 log_sha256=digest(log.encode("utf-8")),
                                 command=[str(s).replace(str(snapshot), "<snapshot>").replace(str(ROOT), "<course>")
                                          for s in command])
            return code, stdout, stderr

        code, _, _ = run("setup", ["uv", "sync", "--locked", "--python", "3.12"], 300)
        if code == 0:
            code, stdout, stderr = run("baseline", [python, "-X", "utf8", "-m", "unittest",
                                                     "discover", "-s", "tests", "-v"], 300)
            tests = re.search(r"^Ran (\d+) tests? in ", stdout + stderr, re.M)
            report["baseline"]["tests"] = int(tests[1]) if tests else 0
            state = "infrastructure_error"
            if tests and int(tests[1]) > 0:
                if code == 0:
                    state = "pass"
                elif code == 1 and "FAILED (" in stdout + stderr:
                    state = "block"
            report["baseline"]["decision"] = state
            code, stdout, _ = run("probe", [python, "-X", "utf8", PROBE], 120)
            if code == 0:
                cases = json.loads(stdout)
                report["probe"]["cases"] = cases
                report["probe"]["decision"] = "pass" if all(c["passed"] for c in cases) else "block"
            else:
                report["probe"]["decision"] = "infrastructure_error"
    states = {report.get(s, {}).get("decision", "infrastructure_error") for s in ("baseline", "probe")}
    report["automated_decision"] = ("infrastructure_error" if "infrastructure_error" in states
                                    else "block" if "block" in states else "pass")
    report["improved_decision"] = "block" if report["automated_decision"] == "block" else "review"
    (out / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(report.get("baseline", {}).get("decision"), report.get("probe", {}).get("decision"), out)
    return {"infrastructure_error": 2, "block": 1, "pass": 0}[report["automated_decision"]]


if __name__ == "__main__":
    sys.exit(main())
