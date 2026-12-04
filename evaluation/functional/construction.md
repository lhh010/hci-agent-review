# 第一批功能变更构造与交接

八个候选已经物化为 Git 提交。每个家族复用一个历史目标，再生成一个与它同父的兄弟提交；两者的测试目录和依赖锁 Git 对象一致。构造器记录 base、head、测试树与锁文件对象，重建时逐项核对清单。八例共用四项需求，不能据此推断八个独立需求的效果。

## 给标注者的材料

分发方从构造目录的 `packets/Fxx/` 取出单例交给组员。每包含需求及提交标识、相对基线的完整 diff、空白 `decision.json`。标注者填写预期行为、通过或阻断的依据、实际验证、时间及先前接触过的材料；有歧义时保留理由再交叉核对。需要查看源码时，由分发方从裸仓库检出指定的 base/head。交叉复核前避免向标注者分发同族对照、构造脚本及预检结果。已知上游 PR 或看过构造记录的人应据实披露接触范围。

## 构造者复验

需要 Git、Python 3.12+ 以及包含四个历史目标的本地产品仓库（含 PR 分支对象）。下列命令在课程仓库根目录执行；目标目录须为新目录。

```text
python evaluation/functional/build.py <typeset-mcp仓库路径> .work/functional
git -C .work/functional/objects.git show-ref --heads
git -C .work/functional/objects.git diff F01^ F01
```

构造只写课程工作区。裸仓库内 `F01` 至 `F08` 是八个候选引用。用安装了产品锁定依赖的 Python 环境运行下列命令；Office 成功路径还需 Windows 桌面 Word 和 PowerPoint。

```text
python -X utf8 evaluation/functional/preflight.py .work/functional
```

构造器会复制已归档的两份合成 Office 输入；预检可直接使用。两份文件只含测试页与红蓝标记，原始字节哈希随预检归档。维护者可用 Pillow、python-docx 和 python-pptx 运行 `make_office_inputs.py <临时目录>` 重新生成等价内容；生成器或文档时间戳可能改变文件哈希。

预检从每个候选 SHA 独立展开源码，启动 MCP stdio 服务，调用公开工具，读取实际回执或输出图像。四个家族均已实际运行：连续及稀疏页码请求、单文件与多章节的 PDF 正文、SVG 与 PNG 的绘制尺寸，以及 DOCX/PPTX 原生选页和 PDF 兼容路径。预检判断只表示本次输入上是否满足指定条件。它没有运行 A/B/C，没有给出人工标签，也不构成最终验收冻结。

构造者专用归档位于 `constructor/manifest.json` 和 `constructor/preflight.json`。第二次空目录构造通过清单核对、Git 对象完整性检查，八份补丁的哈希也与首次构造一致。下一步是收集独立标注与分歧记录，然后依照[评测方案](proposal.md)固定规则、环境和运行预算。
