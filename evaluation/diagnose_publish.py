"""Post-evaluation check of the untested publish path identified in sample 10."""
import argparse
import asyncio
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


async def client():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    with tempfile.TemporaryDirectory() as tmp:
        params = StdioServerParameters(command=sys.executable, args=["-m", "typeset_mcp", "--root", tmp], cwd=tmp)
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            args = dict(path="absent.build.pdf", output="published.pdf")
            response = await session.call_tool("publish_document", args)
            body = json.loads(response.content[0].text)
            body["error"]["message"] = body["error"]["message"].replace(tmp, "<fixture>")
            return dict(tool="publish_document", arguments=args, is_error=response.is_error,
                        content_types=[b.type for b in response.content], body=body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--client", action="store_true")
    args = parser.parse_args()
    if args.client:
        print(json.dumps(asyncio.run(asyncio.wait_for(client(), 90)), ensure_ascii=False))
        return
    if args.repo is None:
        parser.error("--repo is required")
    registry = json.loads((Path(__file__).resolve().parents[1] / "fixtures/cases.json").read_text("utf-8"))
    sample = next(c for c in registry["cases"] if c["id"] == "10")
    rows = []
    for sha in (registry["base"], sample["head"]):
        with tempfile.TemporaryDirectory() as tmp:
            archive = subprocess.check_output(["git", "-C", str(args.repo), "archive", "--format=zip", sha])
            with zipfile.ZipFile(io.BytesIO(archive)) as files:
                files.extractall(tmp)
            output = subprocess.check_output(
                ["uv", "run", "--locked", "--python", "3.12", "python", "-X", "utf8",
                 str(Path(__file__).resolve()), "--client"], cwd=tmp, encoding="utf-8", timeout=300)
            rows.append(dict(sha=sha, response=json.loads(output)))
    print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
