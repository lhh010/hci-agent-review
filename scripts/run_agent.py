"""Run a packet-only Codex review, or archive a response from an interactive Coding Agent."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from gate import load, signature


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--effort", choices=("low", "medium", "high"))
    parser.add_argument("--response", type=Path, help="JSON actually returned by an interactive reviewer")
    args = parser.parse_args()
    packet = load(args.input)
    started = time.monotonic()
    if args.response:
        response = load(args.response)
        metadata = dict(agent="Codex Desktop", mode="interactive", seconds=None)
    else:
        with tempfile.TemporaryDirectory() as name:
            executable = shutil.which("codex")
            if not executable:
                parser.error("Codex CLI is required for unattended review")
            answer = Path(name) / "answer.json"
            cmd = [executable, "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check",
                   "--ignore-user-config", "--disable", "shell_tool", "--disable", "apps",
                   "-c", 'web_search="disabled"', "--model", args.model]
            if args.effort:
                cmd.extend(["-c", f'model_reasoning_effort="{args.effort}"'])
            cmd.extend(["--output-last-message", str(answer), "-"])
            subprocess.run(cmd, cwd=name, input="Review the input below using review_rules. Return only JSON.\n"
                           + json.dumps(packet, ensure_ascii=False), encoding="utf-8", check=True, timeout=300)
            response = load(answer)
            metadata = dict(agent="Codex CLI", mode="cli", effort=args.effort,
                            seconds=round(time.monotonic()-started, 3))
    for key in ("base_sha", "head_sha"):
        if response[key] != packet[key]:
            parser.error(f"review does not match {key}")
    response.update(metadata, model=args.model, input_sha256=signature(packet),
                    recorded_utc=datetime.now(timezone.utc).isoformat())
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(response, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
