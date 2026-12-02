"""Replay Office error responses over stdio using the product's locked Python environment."""
import argparse
import asyncio
import io
import json
import platform
import subprocess
import sys
import tempfile
import zipfile
from importlib.metadata import version
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BASE = "190af69b323e2b662fa6ff26a25a3947550eddd4"
TARGET = "72e451436f13c419607657cff61f52c8dfbf9a30"


async def replay(repo, scratch):
    inputs = scratch / "inputs"
    inputs.mkdir()
    files = ["broken.docx", "broken.pptx", "broken.pdf", "missing.pdf"]
    for name in files[:3]:
        (inputs / name).write_bytes(b"wrong format")
    report = {"python": platform.python_version(), "mcp": version("mcp"), "runs": []}
    for sha in [BASE, TARGET]:
        checkout = scratch / sha
        archive = subprocess.check_output(["git", "-C", str(repo), "archive", "--format=zip", sha, "src"])
        with zipfile.ZipFile(io.BytesIO(archive)) as source:
            source.extractall(checkout)
        src = checkout / "src"
        # Insert the archived source before installed packages, including editable installs.
        launcher = (
            "import sys; sys.path.insert(0,sys.argv.pop(1)); "
            "from typeset_mcp.__main__ import main; sys.exit(main())"
        )
        params = StdioServerParameters(command=sys.executable, args=[
            "-c", launcher, str(src), "--root", str(inputs), "--restrict-paths"
        ])
        rows = []
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                for name in files:
                    for tool in ["audit_document", "render_pages"]:
                        response = await session.call_tool(tool, {"path": name})
                        assert not response.is_error, (tool, name)
                        body = json.loads(response.content[0].text)
                        expect = "NOT_A_PDF"
                        if name == "missing.pdf":
                            expect = "FILE_NOT_FOUND"
                        elif sha == TARGET and name.endswith((".docx", ".pptx")):
                            expect = "INVALID_OFFICE_DOCUMENT"
                        assert body["ok"] is False and body["error"]["code"] == expect, body
                        row = {"file": name, "tool": tool, "ok": body["ok"], "code": body["error"]["code"]}
                        if tool == "render_pages":
                            assert body["pages"] == [], body
                            row["pages"] = body["pages"]
                        rows.append(row)
        report["runs"].append({"commit": sha, "responses": rows})
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        result = asyncio.run(replay(args.repo.resolve(), Path(tmp)))
    print(json.dumps(result, indent=2))
