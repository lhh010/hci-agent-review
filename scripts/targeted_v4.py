"""Extend change-specific checks to the guide and render entry points (gate v4).

Routing mirrors targeted.py: changed files select the checks that run. v4 keeps every
v3 check and adds a GUIDE_NOT_FOUND probe for guides.py and a NOT_A_PDF probe for
render.py. targeted.py itself stays untouched so archived v3 evidence keeps verifying.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import targeted


GUIDES = "src/typeset_mcp/guides.py"
RENDER = "src/typeset_mcp/render.py"
GUIDE_TOOL = "read_guide"
RENDER_TOOL = "render_pages"
GUIDE_CODE = "GUIDE_NOT_FOUND"
RENDER_CODE = "NOT_A_PDF"


def selected(files):
    checks = targeted.selected(files)
    if GUIDES in files:
        checks.append(GUIDE_TOOL)
    if RENDER in files:
        checks.append(RENDER_TOOL)
    return checks


def version():
    parts = (Path(targeted.__file__).read_bytes(), Path(__file__).read_bytes())
    return hashlib.sha256(b"".join(parts)).hexdigest()


async def entry_point_errors(root, calls):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=["-X", "utf8", "-m", "typeset_mcp",
                                   "--root", str(root), "--cache-dir", str(root / "cache")], cwd=str(root))
    rows = {}
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        for tool, arguments in calls:
            result = await session.call_tool(tool, arguments)
            kinds = [b.type for b in result.content]
            raw = result.content[0].text if kinds == ["text"] else None
            if raw is not None:
                raw = raw.replace(json.dumps(str(root))[1:-1], "<fixture>")
            rows[tool] = dict(arguments=arguments, is_error=result.is_error, content_types=kinds, text=raw)
    return rows


def error_contract_ok(row, code, tool=None):
    if row["arguments"] == {} or row["is_error"] is not False or row["content_types"] != ["text"]:
        return False
    try:
        body = json.loads(row["text"])
    except (ValueError, TypeError):
        return False
    error = body.get("error") if isinstance(body, dict) else None
    valid = (isinstance(error, dict) and body.get("ok") is False and error.get("code") == code
             and isinstance(error.get("message"), str) and bool(error["message"].strip()))
    if tool == RENDER_TOOL:
        valid = valid and body.get("pages") == []
    return valid


def assess(data, files, source):
    checks = selected(files)
    if set(data) != set(checks):
        raise ValueError("change-specific observations missing or unexpected")
    v3_checks = targeted.selected(files)
    core = targeted.assess({key: data[key] for key in v3_checks}, files, source)
    failures = list(core["failures"])
    if GUIDE_TOOL in data and not error_contract_ok(data[GUIDE_TOOL], GUIDE_CODE):
        failures.append(GUIDE_TOOL)
    if RENDER_TOOL in data and not error_contract_ok(data[RENDER_TOOL], RENDER_CODE, RENDER_TOOL):
        failures.append(RENDER_TOOL)
    return dict(checks=checks, failures=failures, format_only=core["format_only"],
                decision="block" if failures else "pass")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--serializer", nargs=2, type=Path)
    parser.add_argument("--guide", action="store_true")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    observations = {}
    if args.pdf or args.guide or args.render:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = [(tool, {"path": "missing.pdf"}) for tool in targeted.TOOLS] if args.pdf else []
            if args.guide:
                calls.append((GUIDE_TOOL, {"name": "no-such-guide"}))
            if args.render:
                (root / "corrupt.pdf").write_bytes(b"not a pdf")
                calls.append((RENDER_TOOL, {"path": "corrupt.pdf"}))
            observations.update(asyncio.run(asyncio.wait_for(entry_point_errors(root, calls), 90)))
    if args.serializer:
        observations["json_text"] = dict(zip(("base", "head"), map(targeted.serialize, args.serializer)))
    print(json.dumps(observations, ensure_ascii=False))
