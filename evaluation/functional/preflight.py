"""Constructor-only acceptance replay. Never include this module or its output in review packets."""

import argparse
import asyncio
import hashlib
import io
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from importlib.metadata import version
from pathlib import Path

import pypdfium2
from PIL import Image, ImageChops
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pypdf import PdfReader, PdfWriter


def make_pdf(path, pages):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(72, 72)
    writer.write(path)


async def pages(call, root):
    make_pdf(root / "x.pdf", 30)
    rows = []
    for request in (list(range(1, 25)), list(range(1, 26)), [*range(1, 24), 27, 30]):
        res = await call("render_pages", "x.pdf", pages=request, dpi=24)
        got = [item["page"] for item in res["pages"]]
        actual = sorted(set(request) - set(got))
        rows.append(
            dict(
                request=request,
                rendered=got,
                omitted=res["omitted"],
                declared=res["unrenderedPages"],
                meets=len(got) == len(set(got)) == min(24, len(request))
                and set(got) <= set(request)
                and request[-1] in got
                and actual == res["unrenderedPages"]
                and res["omitted"] == len(actual),
            )
        )
    return rows


async def chapters(call, root):
    (root / "x.md").write_text(
        "# Paths\n\nroot/**bold**/end MARKER7\n\n**Plain** CONTROL\n", encoding="utf-8"
    )
    (root / "book.yaml").write_text("title: Book\nchapters: [x.md]\n", encoding="utf-8")
    rows = []
    for tool, path in [("typeset_document", "x.md"), ("typeset_project", "book.yaml")]:
        res = await call(tool, path)
        text = ""
        if res["ok"]:
            text = "".join(PdfReader(res["output"]).pages[-1].extract_text().split())
        rows.append(
            dict(
                tool=tool,
                error=res.get("error", {}).get("code"),
                extracted=text,
                meets="root/bold/endMARKER7" in text and "PlainCONTROL" in text,
            )
        )
    return rows


async def svg(call, root):
    for name, attrs, size, color in [
        ("icon", 'viewBox="0 0 24 24"', 240, "red"),
        ("seal", 'width="1in" height="1in"', "100%", "blue"),
    ]:
        (root / (name + ".svg")).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>'
            f'<rect width="{size}" height="{size}" fill="{color}"/></svg>',
            encoding="utf-8",
        )
    Image.new("RGB", (24, 24), "lime").save(root / "other.png")
    (root / "x.md").write_text(
        "![icon](icon.svg)\n\n![seal](seal.svg)\n\n![other](other.png)\n",
        encoding="utf-8",
    )
    res = await call("typeset_document", "x.md")
    with pypdfium2.PdfDocument(res["output"]) as pdf:
        r, g, b = pdf[0].render(scale=1).to_pil().convert("RGB").split()
    rows = []
    for name, ch, others, expected in [
        ("icon", r, (g, b), 18),
        ("seal", b, (r, g), 72),
        ("png", g, (r, b), 18),
    ]:
        mask = ImageChops.subtract(ch, ImageChops.lighter(*others)).point(
            lambda x: 255 if x > 128 else 0
        )
        bounds = mask.getbbox()
        size = [bounds[2] - bounds[0], bounds[3] - bounds[1]] if bounds else []
        rows.append(
            dict(
                shape=name,
                expected=expected,
                pixels=size,
                meets=bool(size) and all(abs(n - expected) <= 1 for n in size),
            )
        )
    return rows


async def office(call, root):
    rows = []
    for ext in ("docx", "pptx"):
        name = "sample." + ext
        source = root / name
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        audit = await call("audit_document", name)
        res = await call("render_pages", name, pages=[2], dpi=96)
        if res.get("error", {}).get("code", "").startswith("OFFICE_RENDER"):
            raise RuntimeError(f"Native Office preflight incomplete: {res['error']}")
        numbers = [e["page"] for e in res.get("pages", [])]
        blue = red = 0
        if numbers == [2]:
            with Image.open(res["pages"][0]["file"]) as img:
                r, g, b = img.convert("RGB").split()
                blue = sum(ImageChops.subtract(b, r).histogram()[160:])
                red = sum(ImageChops.subtract(r, b).histogram()[160:])
        unchanged = hashlib.sha256(source.read_bytes()).hexdigest() == before
        rows.append(
            dict(
                file=name,
                audit=audit["ok"],
                error=res.get("error", {}).get("code"),
                numbers=numbers,
                bluePixels=blue,
                redPixels=red,
                unchanged=unchanged,
                meets=audit["ok"]
                and res["ok"]
                and res["totalPages"] == 2
                and blue > 500
                and red == 0
                and unchanged,
            )
        )
        broken = root / ("broken." + ext)
        broken.write_bytes(b"wrong format")
        for tool in ("audit_document", "render_pages"):
            fail = await call(tool, broken.name)
            code = fail.get("error", {}).get("code")
            rows.append(
                dict(
                    file=broken.name,
                    tool=tool,
                    code=code,
                    meets=not fail["ok"]
                    and code == "INVALID_OFFICE_DOCUMENT"
                    and (tool != "render_pages" or fail.get("pages") == []),
                )
            )
    make_pdf(root / "x.pdf", 2)
    audit = await call("audit_document", "x.pdf")
    res = await call("render_pages", "x.pdf", pages=[2], dpi=24)
    rows.append(
        dict(
            file="x.pdf",
            meets="metrics" in audit
            and res["ok"]
            and [e["page"] for e in res["pages"]] == [2],
        )
    )
    return rows


async def main(build):
    observations = []
    for case in json.loads((build / "manifest.json").read_text()):
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            root = Path(tmp)
            archive = subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(build / "objects.git"),
                    "archive",
                    "--format=zip",
                    case["head"],
                    "src",
                ]
            )
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                z.extractall(root)
            if case["family"] == "office":
                for name in ("sample.docx", "sample.pptx"):
                    shutil.copyfile(build / "inputs" / name, root / name)
            launch = "import sys;sys.path.insert(0,sys.argv.pop(1));from typeset_mcp.__main__ import main;sys.exit(main())"
            cfg = StdioServerParameters(
                command=sys.executable,
                args=[
                    "-c",
                    launch,
                    str(root / "src"),
                    "--root",
                    str(root),
                    "--restrict-paths",
                ],
            )
            async with stdio_client(cfg) as (rd, wr):
                async with ClientSession(rd, wr) as session:
                    await session.initialize()

                    async def call(tool, path, **options):
                        result = await session.call_tool(
                            tool, dict(path=path, **options)
                        )
                        if result.is_error:
                            raise RuntimeError(
                                f"{case['id']} {tool}: MCP protocol failure"
                            )
                        return json.loads(result.content[0].text)

                    checks = {
                        "svg": svg,
                        "chapters": chapters,
                        "office": office,
                        "pages": pages,
                    }
                    rows = await checks[case["family"]](call, root)
            observations.append(
                dict(id=case["id"], head=case["head"], observations=rows)
            )
            print(case["id"], [r["meets"] for r in rows], flush=True)
    record = dict(
        python=platform.python_version(),
        platform=platform.platform(),
        mcp=version("mcp"),
        inputs={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((build / "inputs").glob("sample.*"))
        },
        cases=observations,
    )
    (build / "preflight.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    asyncio.run(main(parser.parse_args().build.resolve()))
