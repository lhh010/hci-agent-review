# 功能批标注任务（已完成）

八份判定于 2026 年 12 月 6–7 日收齐（印伟辰 F01–F04，丘俊 F05–F08），随后完成分歧对照、配置冻结与配对运行。八例的组员判定、此前 AI 汇总与构造验收三方一致：四通过、四阻断。[结果与复算入口](formal/report.md) · [冻结标签](formal/labels.json) · [分歧对照](../review/cross-check.md)

本文保留当时的分工、填写说明与盲评纪律，作为流程记录。标注材料在 [annotations/](annotations/)，每例含 `review.md`（需求）、`change.diff`、`decision.json`。

## 印伟辰：F01 – F04

正式审核（印伟辰主审，Codex 辅助源码核验与运行验证）。接触范围已在各 `decision.json` 的 `prior_exposure` 中披露。

- [x] F01：**block** — [判定表](annotations/F01/decision.json) · [评论式评审](annotations/F01/commented_change.diff)
- [x] F02：**pass** — [判定表](annotations/F02/decision.json) · [评论式评审](annotations/F02/commented_change.diff)
- [x] F03：**pass** — [判定表](annotations/F03/decision.json) · [评论式评审](annotations/F03/commented_change.diff)
- [x] F04：**block** — [判定表](annotations/F04/decision.json) · [评论式评审](annotations/F04/commented_change.diff)

本次交付包含两种互补的评审结果：`decision.json` 记录结构化结论、行为依据、验证与接触披露；`commented_change.diff` 在原始差异的对应代码旁给出具体问题、严重性、原因和改进建议，比单一判定表更充分地表达评审过程，便于逐项复核与讨论。评论覆盖功能正确性，也覆盖职责划分、异常处理、依赖耦合和测试质量；pass 不代表没有质量问题。

阅读时搜索 `[REVIEW][P1]`、`[REVIEW][P2]` 定位问题，`[建议]` 表示可选改进，待验证疑点单独标注。已确认 P0/P1 均阻断，P2 根据实际影响判断；本次未发现 P0，F01、F04 各有一项已确认 P1。批注文件仅供评审阅读，不直接用于 `git apply`；原始 `change.diff` 保持不变。

## 丘俊：F05 – F08

- [x] F05：**pass** — [判定表](annotations/F05/decision.json)（Windows stdio 实测，自建 DOCX/PPTX/PDF 夹具）
- [x] F06：**block** — [判定表](annotations/F06/decision.json)
- [x] F07：**pass** — [判定表](annotations/F07/decision.json)
- [x] F08：**block** — [判定表](annotations/F08/decision.json)

F05–F08 的审阅者在 12 月 4 日汇总过整批 AI 评审，部分逐例时间缺失，接触范围见[冻结协议](formal/README.md)的说明。

## 当时的填写说明（每例约 15–20 分钟）

1. 读 `review.md`：这项变更要满足的功能需求，以及 base/head 两个提交号。
2. 读 `change.diff`：相对 base 的完整代码差异。
3. 独立判断：这个改动**应当通过**（正确实现需求、无用户可见回归）还是**应当阻断**（有行为回归）。依据写调用方/用户可观察的行为，不要写“测试会过”。
4. 填 `decision.json`：
   - `reviewer` 名字；`started_at` / `finished_at` 带时区的起止时间；
   - `expected` 填 `pass` 或 `block`（证据不足可留 `null`，并在 `reason` 写明疑点）；
   - `reason` 一句依据；`verification` 写实际检查或运行了什么（纯静态判断也要注明）；
   - `prior_exposure` 如实写此前接触过的相关 PR、讨论或变体，没有填“无”。
5. 交回：填好后直接 commit + push（或 PR），或把文件发给李海豪。完成一个勾一个。

## 纪律（保证盲评有效）

- 首轮提交前**只看自己编号的目录**；不要看另外 4 个编号的任何文件，也不要看 `cases.md`、`construction.md`、`constructor/`、`qiujun.json`——它们暴露家族配对或先前的 AI 判断。
- 想实际跑代码：可用**自己编号**的 `sources/F0x.zip`（worktree 命令见 [review-packets/README.md](review-packets/README.md)）；其他编号的 sources 不要打开。
- 两人都交齐前不互相讨论；存疑样例按第 4 步留空并写明。
- 接触披露：丘俊在 12-04 汇总过八个 AI 会话的评审（`qiujun.json` 的 disclosure 已记录），请在 `prior_exposure` 里如实注明实际接触范围；印伟辰如看过 `qiujun.json` 同样注明。

## 完成之后

4+4 份判定收齐 → 协调人对照分歧并裁定 → 冻结配置 → A/B/C 配对运行 → 单独报告（与冻结的 12 例分开计分）。以上步骤均已完成；原压缩包与校验索引保留在 [review-packets/](review-packets/) 作为分发与完整性记录。
