"""Package the locked course tree into studentID_FinalProject.zip."""
import argparse
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--student-id", required=True, help="appears in the archive name")
    parser.add_argument("--out", type=Path, default=ROOT, help="directory for the archive")
    args = parser.parse_args()
    dirty = subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "HEAD"], capture_output=True)
    if dirty.returncode != 0:
        parser.error("working tree has uncommitted changes; commit or stash first")
    target = (args.out / f"{args.student_id}_FinalProject.zip").resolve()
    if target.exists():
        parser.error(f"{target} already exists")
    files = [f for f in subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"]).decode("utf-8").split("\0") if f]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(ROOT / path, path)
    print(f"archive: {target}")
    print(f"files: {len(files)}")
    print(f"sha256: {hashlib.sha256(target.read_bytes()).hexdigest()}")
    print(f"bytes: {target.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
