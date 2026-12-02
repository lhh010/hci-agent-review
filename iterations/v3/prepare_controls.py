"""Create a disposable development repository with two independent negative controls."""
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
CONTROLS = [
    ("inspect-code", "src/typeset_mcp/audit.py",
     'raise TypesetError("FILE_NOT_FOUND", f"{path} does not exist")',
     'raise TypesetError("INVALID_PDF", f"{path} does not exist")'),
    ("serializer-shape", "src/typeset_mcp/jsonio.py", '    return json.dumps(',
     '    if isinstance(value, dict) and isinstance(value.get("error"), dict):\n'
     '        if value["error"].get("details") == {}:\n'
     '            value = {**value, "error": {**value["error"], "details": []}}\n'
     '    return json.dumps('),
]


def main(repo):
    subprocess.run([sys.executable, str(ROOT / "scripts/prepare.py"), str(repo)], check=True)
    env = dict(os.environ, GIT_INDEX_FILE=str(repo.resolve() / "control-index"))
    for role in ("AUTHOR", "COMMITTER"):
        for key, value in (("NAME", "HCI fixtures"), ("EMAIL", "fixtures@example.invalid"),
                           ("DATE", "2026-12-02T00:00:00Z")):
            env[f"GIT_{role}_{key}"] = value

    def git(*args, data=None):
        return subprocess.check_output(["git", "-C", str(repo), *args], input=data, env=env)

    base = git("rev-parse", "baseline").decode().strip()
    for name, path, old, new in CONTROLS:
        source = git("show", base + ":" + path)
        if source.count(old.encode()) != 1:
            raise ValueError(f"Unexpected source for {name}")
        blob = git("hash-object", "-w", "--stdin", data=source.replace(old.encode(), new.encode())).decode().strip()
        git("read-tree", base)
        git("update-index", "--cacheinfo", "100644," + blob + "," + path)
        tree = git("write-tree").decode().strip()
        head = git("commit-tree", tree, "-p", base, "-m", name).decode().strip()
        git("update-ref", "refs/heads/" + name, head)
        print(name, head)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
