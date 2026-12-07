"""Run each published candidate's upstream suite in a fresh locked environment."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import time
import zipfile


def run_batch(out, typst_cache, offline, after_suite=None):
    sources = Path(__file__).resolve().parent / "sources"
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
        env.pop(key, None)
    sync = ["uv", "sync", "--locked", "--python", "3.12"]
    if offline:
        sync.append("--offline")
    suite = ["-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"]
    report = dict(
        platform=platform.platform(), setup=sync, suite=["python", *suite], cases=[]
    )
    for case in json.loads((sources / "index.json").read_text("utf-8")):
        case_id = case["id"]
        archive = sources / (case_id + ".zip")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != case["sha256"]:
            raise ValueError(f"{case_id}: source archive checksum mismatch")
        with tempfile.TemporaryDirectory(prefix=case_id + "-") as directory:
            root = Path(directory)
            with zipfile.ZipFile(archive) as source:
                source.extractall(root)
            (root / ".tmp").mkdir()
            cache = root / ".typst" / "cache"
            if typst_cache:
                shutil.copytree(typst_cache, cache)
            else:
                cache.mkdir(parents=True)
            subprocess.run(sync, cwd=root, env=env, check=True, timeout=300)
            python = root / (
                ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"
            )
            # -I ignores PYTHONPATH, as an MCP subprocess may do as well.
            check = "import sys, typeset_mcp; print(sys.version.split()[0]); print(typeset_mcp.__file__)"
            version, module = subprocess.check_output(
                [python, "-I", "-c", check], cwd=root, env=env, encoding="utf-8"
            ).splitlines()
            if not Path(module).resolve().is_relative_to(root / "src"):
                raise ValueError(f"{case_id}: imported a different installation")
            start = time.monotonic()
            name = case_id + ".log"
            with (out / name).open("wb") as stream:
                result = subprocess.run(
                    [python, *suite],
                    cwd=root,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    timeout=600,
                )
            seconds = round(time.monotonic() - start, 3)
            log = (out / name).read_text("utf-8")
            for prefix in (
                repr(str(root))[1:-1],
                root.as_uri(),
                root.as_posix(),
                str(root),
            ):
                log = log.replace(prefix, "<candidate>")
            data = log.encode("utf-8")
            (out / name).write_bytes(data)
            match = re.search(r"^Ran (\d+) tests? in ", log, re.M)
            summary = log.rstrip().splitlines()[-1]
            if (
                not match
                or not int(match[1])
                or not (
                    result.returncode == 0
                    and re.fullmatch(r"OK(?: \(.+\))?", summary)
                    or result.returncode == 1
                    and summary.startswith("FAILED (")
                )
            ):
                raise RuntimeError(f"{case_id}: incomplete suite, inspect {name}")
            report["cases"].append(
                dict(
                    id=case_id,
                    head=case["head"],
                    tree=case["tree"],
                    python=version,
                    tests=int(match[1]),
                    exitCode=result.returncode,
                    summary=summary,
                    seconds=seconds,
                    log=name,
                    logSha256=hashlib.sha256(data).hexdigest(),
                )
            )
            (out / "runs.json").write_text(json.dumps(report, indent=2) + "\n", "utf-8")
            print(case_id, match[1], summary, flush=True)
            if after_suite is not None:
                after_suite(case, root, python, report["cases"][-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--typst-cache", type=Path)
    parser.add_argument(
        "--offline", action="store_true", help="use uv's existing package cache"
    )
    args = parser.parse_args()
    run_batch(args.out.resolve(), args.typst_cache, args.offline)
