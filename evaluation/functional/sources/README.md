# 运行分配给自己的候选

每份 ZIP 包含对应提交的完整源码、产品自带测试和依赖锁。下载与审查包相同的编号，解压到新的空目录。每份归档的文件清单及内容均已与对应 Git 树逐文件核对。[提交号与压缩包 SHA-256](index.json)

[F01](F01.zip) · [F02](F02.zip) · [F03](F03.zip) · [F04](F04.zip) · [F05](F05.zip) · [F06](F06.zip) · [F07](F07.zip) · [F08](F08.zip)

在含有 `pyproject.toml` 的解压目录中执行下列命令。需要 uv 和 Python 3.12，首次安装依赖和首次使用部分 Typst 包需要联网。

```sh
uv sync --locked --python 3.12
uv run --locked python -c "from pathlib import Path; Path('.tmp').mkdir(exist_ok=True); Path('.typst/cache').mkdir(parents=True, exist_ok=True)"
uv run --locked python -X utf8 -m unittest discover -s tests -v
```

在判定表的 `verification` 中记录运行平台、实际执行的测试数、跳过或失败的项目，以及你对需求做的额外检查。需要验证桌面 Office 原生渲染时，请记录使用的操作系统以及 Word 或 PowerPoint 的可用情况。
