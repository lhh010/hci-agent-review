"""Materialize fixed sibling commits and self-contained, label-free review packets."""

import argparse
import json
import os
import shutil
from pathlib import Path
import subprocess

FAMILIES = [
    (
        "pages",
        "F06",
        "F03",
        "963924be1800610a46d59722791c7ace21a4b400",
        "render.py",
        "unrendered = requested[MAX_PAGES:]",
        "rendered_set = set(rendered)\n    unrendered = [page for page in requested if page not in rendered_set]",
        "最多返回 24 个请求页。超限时保留最后一个请求页，实际页、漏页清单和数量须一致。",
    ),
    (
        "chapters",
        "F02",
        "F08",
        "b2a12bd7fb9b01c917e8b85f4e501727de26ceb1",
        "project.py",
        None,
        None,
        "单文档和多章节入口均须保留斜杠相邻加粗的内容及后续文本，普通加粗继续工作。",
    ),
    (
        "svg",
        "F07",
        "F04",
        "e50c6cac672aa9445baf758caef0bea84940039e",
        "imageinfo.py",
        '"in": 96',
        '"in": 1',
        "PDF 中 SVG 使用根元素尺寸和 CSS 物理单位；小图标、1 英寸图形及普通 PNG 均按预期绘制。",
    ),
    (
        "office",
        "F05",
        "F01",
        "8c86ff564726fc2be7602635a13064164bed27f4",
        "server.py",
        "renderer = render_office if source.suffix.lower() in OFFICE_FORMATS else _render_pages\n        receipt = renderer(source, pages, dpi)",
        "receipt = _render_pages(source, pages, dpi)",
        "DOCX/PPTX 通过 audit_document 和 render_pages 原生审查与选页预览，保留源文件和原有 PDF 调用契约。",
    ),
]


def build(product, dest):
    dest.mkdir(parents=True, exist_ok=False)
    repo = dest / "objects.git"
    subprocess.run(["git", "init", "--bare", "-q", str(repo)], check=True)
    env = dict(
        os.environ,
        GIT_INDEX_FILE=str(dest / "index"),
        GIT_AUTHOR_NAME="Course Builder",
        GIT_AUTHOR_EMAIL="builder@example.invalid",
        GIT_COMMITTER_NAME="Course Builder",
        GIT_COMMITTER_EMAIL="builder@example.invalid",
        GIT_AUTHOR_DATE="2026-12-03T08:00:00Z",
        GIT_COMMITTER_DATE="2026-12-03T08:00:00Z",
    )

    def git(*args, data=None):
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], input=data, env=env
        )

    manifest = []
    for (
        family,
        original,
        variant,
        historical,
        filename,
        old,
        new,
        requirement,
    ) in FAMILIES:
        git("fetch", "-q", "--no-tags", str(product), historical)
        base = git("rev-parse", historical + "^").decode().strip()
        path = "src/typeset_mcp/" + filename
        git("read-tree", historical)
        if old is None:
            blob = git("show", base + ":" + path)
        else:
            blob = git("show", historical + ":" + path)
            if blob.count(old.encode()) != 1:
                raise ValueError(path)
            blob = blob.replace(old.encode(), new.encode())
        oid = git("hash-object", "-w", "--stdin", data=blob).decode().strip()
        git("update-index", "--cacheinfo", "100644," + oid + "," + path)
        tree = git("write-tree").decode().strip()
        sibling = (
            git(
                "commit-tree",
                tree,
                "-p",
                base,
                "-m",
                "Functional review candidate " + variant,
            )
            .decode()
            .strip()
        )
        assert git("rev-parse", historical + ":tests") == git(
            "rev-parse", sibling + ":tests"
        )
        assert git("rev-parse", historical + ":uv.lock") == git(
            "rev-parse", sibling + ":uv.lock"
        )
        for identifier, head in [(original, historical), (variant, sibling)]:
            git("update-ref", "refs/heads/" + identifier, head)
            patch = git("diff", "--no-ext-diff", "--no-renames", base, head)
            assert patch and git("rev-parse", head + "^").decode().strip() == base
            packet = dest / "packets" / identifier
            packet.mkdir(parents=True)
            (packet / "change.diff").write_bytes(patch)
            (packet / "decision.json").write_text(
                json.dumps(
                    {
                        "id": identifier,
                        "base": base,
                        "head": head,
                        "reviewer": None,
                        "started_at": None,
                        "finished_at": None,
                        "expected": None,
                        "reason": None,
                        "verification": None,
                        "prior_exposure": None,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            (packet / "review.md").write_text(
                f"# {identifier}\n\n{requirement}\n\n基线 `{base}`，目标 `{head}`。\n\n"
                "审阅 change.diff，独立记录判定、需求依据、验证行为、疑点、起止时间及已接触的材料。\n",
                encoding="utf-8",
            )
            manifest.append(
                dict(
                    id=identifier,
                    family=family,
                    base=base,
                    head=head,
                    testsTree=git("rev-parse", head + ":tests").decode().strip(),
                    lockBlob=git("rev-parse", head + ":uv.lock").decode().strip(),
                )
            )
    (dest / "manifest.json").write_text(
        json.dumps(sorted(manifest, key=lambda x: x["id"]), indent=2) + "\n",
        encoding="utf-8",
    )
    reference = Path(__file__).parent / "constructor" / "manifest.json"
    if json.loads(reference.read_text("utf-8")) != sorted(
        manifest, key=lambda x: x["id"]
    ):
        raise ValueError("Rebuilt Git objects differ from the construction manifest.")
    shutil.copytree(Path(__file__).parent / "inputs", dest / "inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.product.resolve(), args.destination.resolve())
