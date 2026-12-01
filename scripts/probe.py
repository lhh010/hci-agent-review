"""Call a candidate installed in this interpreter via the real stdio transport."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(root):
    (root / "invalid.md").write_bytes(b"\xff")
    requests = [
        ("directory", "validate_document", {"path": str(root)}, "INTERNAL_ERROR"),
        ("missing-pdf", "render_pages", {"path": str(root / "missing.pdf")}, "FILE_NOT_FOUND"),
        ("encoding", "validate_document", {"path": str(root / "invalid.md")}, "ENCODING_NOT_UTF8"),
    ]
    server = StdioServerParameters(command=sys.executable, args=[
        "-X", "utf8", "-m", "typeset_mcp", "--root", str(root), "--cache-dir", str(root / "cache"),
    ], cwd=str(root))
    records = []
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            for name, tool, args, expected in requests:
                response = await session.call_tool(tool, args)
                kinds = [b.type for b in response.content]
                raw = response.content[0].text if kinds == ["text"] else None
                try:
                    body = json.loads(raw) if raw is not None else None
                except ValueError:
                    body = None
                error = body.get("error") if isinstance(body, dict) else None
                valid = (not response.is_error and isinstance(error, dict)
                         and body.get("ok") is False and error.get("code") == expected
                         and isinstance(error.get("message"), str) and bool(error["message"].strip())
                         and (tool != "render_pages" or body.get("pages") == []))
                records.append(dict(case=name, tool=tool, expected_code=expected, passed=valid,
                                    is_error=response.is_error, content_types=kinds, response_text=raw))
    return records


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        results = asyncio.run(asyncio.wait_for(check(root), timeout=90))
        text = json.dumps(results, ensure_ascii=False, indent=2)
        # Normalize nested JSON escaping in server messages as well as plain paths.
        variants = {directory, repr(directory)[1:-1]}
        for _ in range(2):
            variants.update(json.dumps(v)[1:-1] for v in list(variants))
        for value in sorted(variants, key=len, reverse=True):
            text = text.replace(value, "<fixture>")
        print(text)
