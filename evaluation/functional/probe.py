"""Exercise a selected public MCP entry point from the candidate's installed interpreter."""
import argparse
import asyncio
import json
from pathlib import Path
import shutil
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageChops
from pypdf import PdfReader

from preflight import chapters, make_pdf, office, pages, svg

HERE = Path(__file__).resolve().parent
CHECKS = {"pages": pages, "chapters": chapters, "svg": svg, "office": office}


async def additional(family, call, root):
    if family == "pages":
        make_pdf(root / "extra.pdf", 40)
        requested = list(range(3, 38))
        result = await call("render_pages", "extra.pdf", pages=requested, dpi=24)
        got = [p["page"] for p in result["pages"]]
        omitted = sorted(set(requested) - set(got))
        return [dict(rendered=got, omitted=result["omitted"], declared=result["unrenderedPages"],
                     meets=len(got) == len(set(got)) == 24 and 37 in got and set(got) <= set(requested)
                     and omitted == result["unrenderedPages"] and len(omitted) == result["omitted"])]
    if family == "office":
        rows = []
        for ext in ("docx", "pptx"):
            result = await call("render_pages", "sample." + ext, pages=[1], dpi=96)
            numbers = [p["page"] for p in result.get("pages", [])]
            red = blue = 0
            if numbers == [1]:
                with Image.open(result["pages"][0]["file"]) as image:
                    r, _, b = image.convert("RGB").split()
                    red = sum(ImageChops.subtract(r, b).histogram()[160:])
                    blue = sum(ImageChops.subtract(b, r).histogram()[160:])
            rows.append(dict(format=ext, numbers=numbers, red=red, blue=blue,
                             meets=result["ok"] and numbers == [1] and red > 500 and blue == 0))
        return rows
    if family == "chapters":
        (root / "a.md").write_text("# Start\n\nIntroduction", encoding="utf-8")
        (root / "b.md").write_text("# Second\n\nfolder/**entry**/name.py TAIL9", encoding="utf-8")
        (root / "book.yaml").write_text("title: Book\nchapters: [a.md, b.md]\n", encoding="utf-8")
        result = await call("typeset_project", "book.yaml")
        text = "".join(PdfReader(result["output"]).pages[-1].extract_text().split()) if result["ok"] else ""
        return [dict(text=text, meets="folder/entry/name.pyTAIL9" in text)]
    (root / "half.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="0.5in" height="0.5in">'
                                   '<rect width="100%" height="100%" fill="red"/></svg>', encoding="utf-8")
    (root / "fig.md").write_text("![half](half.svg)", encoding="utf-8")
    result = await call("typeset_document", "fig.md")
    import pypdfium2
    with pypdfium2.PdfDocument(result["output"]) as pdf:
        r, g, _ = pdf[0].render(scale=1).to_pil().convert("RGB").split()
        box = ImageChops.subtract(r, g).point(lambda x: 255 if x > 128 else 0).getbbox()
    size = [box[2] - box[0], box[3] - box[1]] if box else []
    return [dict(size=size, meets=len(size) == 2 and all(abs(n - 36) <= 1 for n in size))]


async def run(family, extra):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if family == "office":
            for ext in ("docx", "pptx"):
                shutil.copy(HERE / "inputs" / ("sample." + ext), root)
        cfg = StdioServerParameters(command=sys.executable, args=["-I", "-m", "typeset_mcp",
                                    "--root", str(root), "--restrict-paths"])
        async with stdio_client(cfg) as (rd, wr), ClientSession(rd, wr) as session:
            await session.initialize()

            async def call(tool, path, **options):
                reply = await session.call_tool(tool, dict(path=path, **options))
                if reply.is_error:
                    raise RuntimeError(f"{tool}: MCP protocol failure")
                body = json.loads(reply.content[0].text)
                if body.get("error", {}).get("code", "").startswith("OFFICE_RENDER"):
                    raise RuntimeError("Native Office infrastructure unavailable")
                return body

            return await additional(family, call, root) if extra else await CHECKS[family](call, root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=CHECKS)
    parser.add_argument("--extra", action="store_true")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.family, args.extra)), ensure_ascii=False))
