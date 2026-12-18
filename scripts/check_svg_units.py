"""Recheck F04 and F07 unit equivalence without modifying either source snapshot."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import tempfile
from zipfile import ZipFile


FUNCTIONAL = Path(__file__).resolve().parents[1] / "evaluation/functional"
SOURCES = FUNCTIONAL / "sources"
DIGESTS = {
    "F04": "c4e153d3828a7e00ec353f5968b9edd193419ef2d2375f9035e4ffdd7cc701a6",
    "F07": "83715077b103b6807b48f41fde33654f9522d320d269d7ad77bc08a38693b7ee",
}
UNITS = ["1in", "2.54cm", "25.4mm", "72pt", "6pc"]


def observe():
    index = {row["id"]: row for row in json.loads((SOURCES / "index.json").read_bytes())}
    rows = []
    for key, digest in DIGESTS.items():
        archive = SOURCES / (key + ".zip")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != digest or digest != index[key]["sha256"]:
            raise ValueError(f"{key}: unexpected source archive")
        with tempfile.TemporaryDirectory() as tmp, ZipFile(archive) as z:
            path = Path(tmp) / "imageinfo.py"
            path.write_bytes(z.read("src/typeset_mcp/imageinfo.py"))
            spec = importlib.util.spec_from_file_location("imageinfo_" + key, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            svg = Path(tmp) / "unit.svg"
            for length in UNITS:
                svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{length}" height="{length}"/>',
                               encoding="utf-8")
                info = module.probe_image(svg)
                pixels = [info["width"], info["height"]]
                rows.append(dict(id=key, head=index[key]["head"], length=length, css_pixels=pixels,
                                 meets=all(v is not None and math.isclose(v, 96) for v in pixels)))
    return rows


if __name__ == "__main__":
    print(json.dumps(observe(), indent=2))
