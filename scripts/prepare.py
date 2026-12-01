"""Restore the fixed project and development commits without access to the upstream repo."""
import argparse
import json
from pathlib import Path
import subprocess


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="a new directory for the bare Git repository")
    parser.add_argument("--include-holdout", action="store_true", help="use only after rule freeze")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((FIXTURES / "cases.json").read_text("utf-8"))
    base = manifest["base"]
    def git(*parts, data=None):
        return subprocess.check_output(["git", "-C", str(dest), *parts], input=data).strip()

    git("init", "-q", "--bare")
    git("index-pack", "--stdin", data=(FIXTURES / "base.pack").read_bytes())
    git("cat-file", "-e", base + "^{commit}")
    (dest / "shallow").write_text(base + "\n", encoding="ascii")
    git("update-ref", "refs/heads/baseline", base)
    git("symbolic-ref", "HEAD", "refs/heads/baseline")
    splits = ["development", "holdout"] if args.include_holdout else ["development"]
    for split in splits:
        bundle = str(FIXTURES / (split + ".bundle"))
        git("bundle", "verify", bundle)
        git("bundle", "unbundle", bundle)
    for case in manifest["cases"]:
        if case["split"] in splits:
            head = case["head"]
            if git("rev-parse", head + "^").decode() != base:
                raise ValueError(f"Unexpected parent for {head}")
            git("update-ref", case["ref"], head)
    git("fsck", "--full", "--no-dangling")
    print(dest)


if __name__ == "__main__":
    main()
