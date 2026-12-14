# 功能变更的独立标注

标注已于 2026 年 12 月 6–7 日完成，结果见 [../formal/report.md](../formal/report.md)。标注材料与分工见 [../TODO.md](../TODO.md) 与 [../annotations/](../annotations/)。本目录的 ZIP 与校验索引保留为当时的分发与完整性记录；下文说明当时的标注与评论格式。

[F01](F01.zip) · [F02](F02.zip) · [F03](F03.zip) · [F04](F04.zip) · [F05](F05.zip) · [F06](F06.zip) · [F07](F07.zip) · [F08](F08.zip)

## 收到单例后

### 记录和处理行内评论

人工或 Agent 辅助评审时，用 `decision.json` 记录整例结论、验证和接触披露。要提出具体问题，把同目录的 `change.diff` 复制为 `commented_change.diff`，紧靠被评论的代码**上一行**插入形如 `# [REVIEW][P1][已复现·功能缺失] 输入、实际影响、证据与建议动作` 的评论。同一位置可以有多条。文件顶部可以加以 `#` 开头的核验摘要。原补丁用于重建候选。

| 分级 | 何时使用 |
|---|---|
| P0 | 影响广泛且严重，需要立即处置 |
| P1 | 核心能力不可用或结果显著错误，合入前修复 |
| P2 | 局部可靠性、覆盖或维护问题，按影响排期 |
| 建议、说明 | 可选改进用“建议”，单纯记录行为证据用“说明” |

类别注明“已复现”“静态分析”或“待验证”等依据。评审人应阻断已确认的 P0/P1，在判定理由里引用对应行为；疑点写明验证动作。CI 只校验材料完整性，整例判断由评审人结合证据填写。

在课程仓库根目录运行 `python scripts/review_comments.py --out .work/review-comments.json`，或下载 GitHub Actions 中 **Functional review comments** 的同名产物 `review-comments`。每条评论绑定候选提交、文件、基线或目标行号。按 `priority` 和 `status` 查看待处理项。没有评论附件的旧判定在清单中显示 `annotated: false`。

处理者可在该例的 `comment_responses.json` 中追加处理记录。文件是 JSON 数组，每项填写清单中的 `id`、`status`、`reviewer`、`reason` 和 `evidence`。状态可填 `addressed`（已处理）、`deferred`（延期）、`dismissed`（有依据地驳回）；证据写修复提交及复验记录、跟踪事项或驳回依据。未回应的评论保持 `open`，说明标为 `note`。对另一提交或已改变内容的评论须重新核对。

### 填写整例判定

1. 解压收到的包，读 `review.md` 中的功能需求，填写 `decision.json` 的姓名和开始时间。保留编号和两个提交号。
2. 对照需求读 `change.diff`，独立写下这个改动应当通过还是应当阻断。在 `reason` 写明哪些用户可见行为决定了你的判断。在 `verification` 记录实际检查的代码、运行的输入和观察到的输出，注明只能静态检查的部分。
3. 在 `expected` 填 `pass` 或 `block`。证据不足时可以保留空值，在 `reason` 指出具体疑点，供交叉复核。在 `prior_exposure` 写明此前接触过的相关 PR、用例讨论或其他变体，没有则填“无”。
4. 填写带时区的结束时间，将判定表单独交给协调人。在所有人提交首轮判断之前，请仅查看分配给自己的材料。

## 重建候选代码

每个编号另附可运行的[完整源码 ZIP 与测试命令](../sources/README.md)。协调人可以把同一编号的两份 ZIP 一起发给标注者。直接运行源码 ZIP 可以省去查找历史基线和应用补丁的步骤。

每个补丁相对于包内指定的 `base`。需要运行产品时，在包含该基线对象的 typeset-mcp 克隆上新建独立工作树，再应用补丁。将下面三个路径替换为本机的绝对路径，并把 BASE_SHA 替换为包内的基线提交号。

```text
git -C "产品仓库路径" worktree add --detach "新工作树路径" BASE_SHA
git -C "新工作树路径" apply --index "解压目录/change.diff"
git -C "新工作树路径" write-tree
```

最后一行应与该编号的 `tree` 一致。协调人也可用 PowerShell 的 `Get-FileHash -Algorithm SHA256 F01.zip` 核对收到的压缩包。各包的 SHA-256、基线、目标提交与代码树见[校验索引](index.json)。
