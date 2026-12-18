# 交叉复核记录

## 原批 12 例：错误响应契约

- **复核人**：印伟辰（GitHub: Jiadezhende）
- **时间**：2026-12-03 15:00–15:15，整批 15 分钟；起止时间戳见 `yinweichen.json`
- **输入**：[盲审包](../blind-review.md)（行为约定 + 12 个 diff），标注口径见 [protocol.md](../../protocol.md)
- **结果**：12/12 与预登记初标一致；6 应阻断 / 6 应通过的平衡保持
- **分歧**：无
- **披露**：复核人事先接触过 AI 对 12 个样例的逐项审查结论，本次为知情人工复核，不构成严格独立盲审（见 `yinweichen.json` 的 `disclosure` 字段；具体接触范围待本人补充）
- **最终标签**：与初标相同，固化为 [reviewed-labels.json](../../fixtures/reviewed-labels.json)
- **复核后重算**：[results-reviewed.json](../results-reviewed.json)——与 [results.json](../results.json) 逐例一致，仅 `label_source` 字段记录本次标签来源
- **报告口径**：[report.md](../report.md) 的统计即交叉复核后的最终口径；预登记初标保留于 [initial-labels.json](../../fixtures/initial-labels.json) 作为审计轨迹

## 功能批 8 例：另行计分，不并入上表

12 月 7 日，依据两份已合并的组员 PR，按目标提交逐一对照最终判定、此前 AI 汇总及构造预检。八例全部一致，四例通过、四例阻断；每例由一位组员提交最终判定。已保留接触范围与缺失时间的说明。[功能批冻结标签](../functional/formal/labels.json) · [配对评测报告](../functional/formal/report.md)

丘俊对八个功能候选的[评审记录](qiujun.json)为 8 个独立 AI 会话按同一提示词评审后的署名汇总（披露见原件），不作为人工独立标注。实际功能批含四个历史提交与四个受控变体。印伟辰在 F01–F04 接触过初审讨论并使用 Codex，丘俊在 F05–F08 之前已接触整批 AI 结论。PR #8（31f32f7）补充记录，未改标签，F06 核对代码与既有回执，未重新运行。见[冻结标签](../functional/formal/labels.json)。

## 局限与补强

知情复核与初标出自同一信息环境，不能完全排除共同偏误。功能批的先标后审是设计目标，实际披露不支持独立盲审结论。
