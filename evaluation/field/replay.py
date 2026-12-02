"""Check render_pages receipt consistency on either side of the round-eight change."""
import argparse
import asyncio
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pypdf import PdfWriter

COMMITS = ["b21c64daf2ecf3ca12c47b78b9d8a90ccf5c67ff", "963924be1800610a46d59722791c7ace21a4b400"]


async def replay(repo, root):
    pdf = root / "pages.pdf"
    writer = PdfWriter()
    for _ in range(25):
        writer.add_blank_page(72, 72)
    writer.write(pdf)
    results = []
    for commit in COMMITS:
        archive = subprocess.check_output(["git", "-C", str(repo), "archive", "--format=zip", commit, "src"])
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(root / commit)
        launch = "import sys;sys.path.insert(0,sys.argv.pop(1));from typeset_mcp.__main__ import main;sys.exit(main())"
        params = StdioServerParameters(command=sys.executable, args=[
            "-c", launch, str(root / commit / "src"), "--root", str(root), "--restrict-paths"
        ])
        async with stdio_client(params) as (rd, wr):
            async with ClientSession(rd, wr) as session:
                await session.initialize()
                for count in (24, 25):
                    requested = list(range(1, count + 1))
                    call = await session.call_tool("render_pages", {"path": pdf.name, "pages": requested, "dpi": 24})
                    assert not call.is_error
                    body = json.loads(call.content[0].text)
                    assert body["ok"] and body["requested"] == count
                    actual = [page["page"] for page in body["pages"]]
                    omitted = sorted(set(requested) - set(actual))
                    declared = body["unrenderedPages"]
                    results.append(dict(commit=commit, requested=count, rendered=actual,
                                        declaredOmittedCount=body["omitted"], unrenderedPages=declared,
                                        actualOmissions=omitted, consistent=omitted == declared))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(asyncio.run(replay(args.repo.resolve(), Path(tmp))), indent=2))
