"""Select change-specific checks and interpret their observations (gate v3)."""
import argparse
import ast
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile


JSONIO = "src/typeset_mcp/jsonio.py"
AUDIT = "src/typeset_mcp/audit.py"
TOOLS = ("inspect_document", "audit_document")
RECEIPTS = {
    "success": {"ok": True, "pages": [{"page": 1, "label": "图: a, b"}], "meta": None},
    "domain-error": {"ok": False, "error": {"code": "FILE_NOT_FOUND", "message": "缺失", "details": {}}},
    "render-error": {"ok": False, "pages": [], "error": {"code": "INVALID_PAGE", "message": "outside range"}},
}


def selected(files):
    checks = []
    if AUDIT in files:
        checks.extend(TOOLS)
    if JSONIO in files:
        checks.append("json_text")
    return checks


def version():
    return hashlib.sha256(Path(__file__).read_text("utf-8").encode()).hexdigest()


def separator_shape(source):
    """Mask only literal JSON whitespace in the direct return from json_text."""
    try:
        module = ast.parse(source)
    except SyntaxError:
        return None
    funcs = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "json_text"]
    if len(funcs) != 1:
        return None
    body = list(funcs[0].body)
    if ast.get_docstring(funcs[0]) is not None:
        body = body[1:]
    if len(body) != 1 or not isinstance(body[0], ast.Return):
        return None
    call = body[0].value
    if not isinstance(call, ast.Call) or ast.unparse(call.func) != "json.dumps":
        return None
    for kw in call.keywords:
        if kw.arg == "separators" and isinstance(kw.value, ast.Tuple) and len(kw.value.elts) == 2:
            for item, symbol in zip(kw.value.elts, (",", ":")):
                if not isinstance(item, ast.Constant) or not isinstance(item.value, str):
                    return None
                if not re.fullmatch(r"[ \t\r\n]*" + symbol + r"[ \t\r\n]*", item.value):
                    return None
                item.value = symbol
            return ast.dump(module)
    return None


def serialize(path):
    spec = importlib.util.spec_from_file_location("candidate_jsonio", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {key: module.json_text(value) for key, value in RECEIPTS.items()}


def same_receipts(pair):
    # Canonical strings preserve JSON type distinctions such as false versus 0.
    if set(pair) != {"base", "head"} or any(set(rows) != set(RECEIPTS) for rows in pair.values()):
        raise ValueError("incomplete serializer observations")
    for rows in pair.values():
        for key, expected in RECEIPTS.items():
            try:
                if not isinstance(rows[key], str) or json.dumps(json.loads(rows[key]), sort_keys=True) != json.dumps(expected, sort_keys=True):
                    return False
            except ValueError:
                return False
    return True


async def inspect_errors(root):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=["-X", "utf8", "-m", "typeset_mcp",
                                   "--root", str(root), "--cache-dir", str(root / "cache")], cwd=str(root))
    rows = {}
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        for tool in TOOLS:
            args = {"path": "missing.pdf"}
            result = await session.call_tool(tool, args)
            kinds = [b.type for b in result.content]
            raw = result.content[0].text if kinds == ["text"] else None
            if raw is not None:
                raw = raw.replace(json.dumps(str(root))[1:-1], "<fixture>")
            rows[tool] = dict(arguments=args, is_error=result.is_error, content_types=kinds, text=raw)
    return rows


def missing_pdf_ok(row):
    if row["arguments"] != {"path": "missing.pdf"} or row["is_error"] is not False or row["content_types"] != ["text"]:
        return False
    try:
        body = json.loads(row["text"])
    except (ValueError, TypeError):
        return False
    error = body.get("error") if isinstance(body, dict) else None
    return (isinstance(error, dict) and body.get("ok") is False and error.get("code") == "FILE_NOT_FOUND"
            and isinstance(error.get("message"), str) and bool(error["message"].strip()))


def assess(data, files, source):
    checks = selected(files)
    if set(data) != set(checks):
        raise ValueError("change-specific observations missing or unexpected")
    failures = [tool for tool in TOOLS if tool in data and not missing_pdf_ok(data[tool])]
    format_only = False
    if "json_text" in data:
        if not same_receipts(data["json_text"]):
            failures.append("json_text")
        elif files == [JSONIO]:
            base = separator_shape(source("base"))
            format_only = base is not None and base == separator_shape(source("head"))
    return dict(checks=checks, failures=failures, format_only=format_only,
                decision="block" if failures else "pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pdf", action="store_true")
    p.add_argument("--serializer", nargs=2, type=Path)
    args = p.parse_args()
    observations = {}
    if args.pdf:
        with tempfile.TemporaryDirectory() as tmp:
            observations.update(asyncio.run(asyncio.wait_for(inspect_errors(Path(tmp)), 90)))
    if args.serializer:
        observations["json_text"] = dict(zip(("base", "head"), map(serialize, args.serializer)))
    print(json.dumps(observations, ensure_ascii=False))
