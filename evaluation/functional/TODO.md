# 功能批标注 TODO（印伟辰 ×4 · 丘俊 ×4）

这是第二轮实验（八个功能变更）的**唯一前置任务**，也是整个项目当前唯一的关键路径。材料已平铺在仓库里，不需要再解压任何压缩包。

**两人都提交首轮判定之前，各自只处理分配给自己的编号。**

## 印伟辰：F01 – F04

以下勾选表示 Codex 已完成 agent 初审并填写判定表；印伟辰人审待完成。

- [x] F01：读 [annotations/F01/review.md](annotations/F01/review.md) → 看 [change.diff](annotations/F01/change.diff) → 填 [decision.json](annotations/F01/decision.json)
- [x] F02：[annotations/F02/](annotations/F02/)
- [x] F03：[annotations/F03/](annotations/F03/)
- [x] F04：[annotations/F04/](annotations/F04/)

## 丘俊：F05 – F08

- [ ] F05：[annotations/F05/](annotations/F05/)
- [ ] F06：[annotations/F06/](annotations/F06/)
- [ ] F07：[annotations/F07/](annotations/F07/)
- [ ] F08：[annotations/F08/](annotations/F08/)

## 每例怎么做（约 15–20 分钟）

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

4+4 份判定收齐 → 协调人对照分歧并裁定 → 冻结配置 → A/B/C 配对运行 → 单独报告（与冻结的 12 例分开计分）。原压缩包与校验索引保留在 [review-packets/](review-packets/) 作为分发与完整性记录。

**建议 12 月 8 日前完成。**
