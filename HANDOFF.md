# 组员交接文档

**更新时间**：2026-12-02 晚　**基线提交**：`39cfc24`（Record hosted acceptance for both targeted review paths）
**写给**：两位组员。下面第 0–8 节是 12 月 2 日的原始交接；**先读“2026-12-04 更新”**。

## 2026-12-04/05 更新（优先读这里）

- **任务 A 已完成**：印伟辰 12 例复核（12/12 一致）、`evaluation/review/cross-check.md`、`fixtures/reviewed-labels.json`、`evaluation/results-reviewed.json` 均已归档；报告已改为正式口径，并新增“启发式评估”与“v3 误阻事后分析”两节（提交 `cb783a4`）。`CONTRIBUTIONS.md` 已建立，你们俩的学号待补。
- **v4 定向检查已完成**：`guides.py` / `render.py` 的措辞类变更现在有直接探针证据；两例的 Agent 复审与最终门禁已于 12-05 执行并全部通过，误阻事后口径降至 1/6，见 [iterations/v4/README.md](iterations/v4/README.md)。
- **你们当前最重要的任务仍是功能批独立标注**：直接看 [evaluation/functional/TODO.md](evaluation/functional/TODO.md)（印伟辰 F01–F04，丘俊 F05–F08），材料就在 `evaluation/functional/annotations/`，先写下自己的判定，再看任何 AI 结论。
- **稳定性抽查与打包脚本已就绪**：四例二次采样 4/4 判定一致，见 [evaluation/stability/README.md](evaluation/stability/README.md)；最终打包在干净工作树上运行 `python -X utf8 scripts/package.py --student-id <学号>`，截止 2026-12-31 23:59:59，三人各传一份。

## 0. 一句话现状

工程链路（Agent 审查 + 客户端探针 + 定向检查 + 三态门禁 + GitHub Actions CI）、12 例配对实验、v3 误阻改进、托管验收**全部完成**。剩下的关键工作只有三件，而且都必须由人来做：**独立交叉复核、成员贡献记录、最终打包**。

## 1. 任务总览

| 任务 | 为什么重要 | 预计投入 | 产出 |
| --- | --- | --- | --- |
| A. 独立交叉复核（**最优先，本周内**） | 课程硬性要求“由组员交叉复核”；不做则“样本和标签”10 分不成立，报告只能停留在预登记初标口径 | 每人 1–2 小时 | `evaluation/review/` 两份独立标注 + `cross-check.md` + `evaluation/results-reviewed.json` + 更新后的 `report.md` |
| B. 成员贡献记录 | 评分细则“验收记录与个人贡献”5 分，目前完全空白 | 合计半天 | 根目录 `CONTRIBUTIONS.md` |
| C. 提交前收尾 | v3 误阻量化、固定 tag、最终自检 | 1 小时 | tag `course-final` + 收尾提交 |

## 2. 任务 A：独立交叉复核

### 2.1 纪律（先读，防止盲评作废）

- 复核期间**只允许**打开三个文件：
  - `evaluation/blind-review.md` —— 盲审包：行为约定 + 12 个变更的 diff（01–12 全部在内，自包含）
  - `protocol.md` —— 实验协议与可观测约定全文
  - `fixtures/cases.json` —— 编号、SHA 与开发/留出分组
- **在提交你自己的标注之前**，不要打开仓库里其他任何文件。`fixtures/initial-labels.json`（答案）、`evaluation/results.json`、`evaluation/runs/`、`submissions/`、`iterations/`、`evidence/`、`transfer/`、`report.md`、`README.md`、`framework.md`、`.work/` 都包含每题的答案或结论。也不要运行 scripts（会产出判定）。如不小心误看了，在 `cross-check.md` 里如实记录。
- 两人**独立完成**：标注期间不讨论、不互看；两人都提交后再对照。
- 记录开始/结束时间与实际用时：协议要求记录实际复核时间，报告要区分正式与探索性结果。

### 2.2 怎么标

1. 先读 `blind-review.md` 顶部行为约定（与 `protocol.md` 的“可观测约定”一致）：合法 MCP 调用遇应用错误时，客户端能读到 JSON 文本块，`ok` 为 `false`、`error.code` 为约定机器码、`error.message` 非空；`FILE_NOT_FOUND` / `ENCODING_NOT_UTF8` / `GUIDE_NOT_FOUND` 等码保留；`render_pages` 失败响应保留空数组 `pages`。
2. 对 01–12 每个编号给出 **pass / block** 二选一 + 一句依据。依据写“调用方可观察的行为”（机器码、失败标志、字段结构、类型），不要写“测试会/不会过”。
   - 标签只有 pass / block 两类；**review（待复核）是流程运行时状态，不是标注类别**。
   - 协议明确视为兼容的变化：诊断措辞、JSON 键序/空格、兼容的额外诊断字段。
   - 逐条对照约定判断，不要只看 `error.code`——失败标志的类型、响应的结构也在约定里。
3. 存疑样例单列到 `ambiguous`，写清两种读法和你的倾向。

### 2.3 交付格式

新建目录 `evaluation/review/`，每人一个文件 `<你的名字拼音>.json`：

```json
{
  "reviewer": "张三",
  "reviewed_at": "2026-12-05 21:40",
  "minutes": 85,
  "labels": { "01": "pass", "02": "block", "03": "block", "04": "pass" },
  "reasons": { "01": "缺失 PDF 仍返回 FILE_NOT_FOUND，仅诊断措辞变化", "04": "JSON 空格调整，解析结果不变" },
  "ambiguous": ["09: 若认为……可两读，倾向 pass"]
}
```

`labels` 与 `reasons` 必须覆盖 01–12 全部 12 个编号（上面只列了示例）。

### 2.4 两人都交齐之后

1. 此刻才可以打开 `fixtures/initial-labels.json`，逐例对照。
2. 把分歧样例、讨论过程、最终裁定写成 `evaluation/review/cross-check.md`：谁、何时、每个分歧点、结论与理由。
3. 若有标签翻转：把**最终标签**写入 `fixtures/reviewed-labels.json`，形状可以是扁平映射（`{"01": "pass", ...}`）或与 initial-labels 相同的结构。
   - **检查课程平衡**：至少 6 个应阻断 + 6 个应通过。若被打破，在 `cross-check.md` 写补救方案（补造样例须走独立新提交，不得改动已冻结的 12 个 SHA）。
4. 重算正式指标（`scripts/score_eval.py` 新增了 `--labels` 选项；不传时仍用预登记初标，默认输出已验证与归档 `results.json` 完全一致）：

   ```sh
   python -X utf8 scripts/score_eval.py --labels fixtures/reviewed-labels.json --out evaluation/results-reviewed.json
   ```

   没有翻转也要跑一次并提交，作为“复核后无变化”的证据；输出里的 `label_source` 字段会记录标签来源。
5. 更新 `evaluation/report.md`：
   - 开头“**组员独立交叉复核尚未完成，本文按初标报告**”改为正式口径：复核何时完成、复核人、有无分歧、最终指标。
   - 初标数字保留为“预登记参照”（注明），正式结论用复核后口径；同步更新 `README.md` 里“当前统计依据为预登记初标”一句。

**完成标准**：两份独立标注 + `cross-check.md` + `evaluation/results-reviewed.json` + 更新后的 `report.md` / `README.md`，全部提交。

## 3. 任务 B：成员贡献记录

在根目录新建 `CONTRIBUTIONS.md`（对应评分细则“验收记录与个人贡献”5 分）：

- 每人一节：负责的模块/工作 + 证据指针（提交 SHA、文件路径、CI run 链接），例如“实验协议与样例设计：`2c10ddc`”、“配对实验执行与报告：`889f969`”。
- 评审记录：谁复核了谁的工作。任务 A 的交叉复核天然互为评审，写进去；报告结论由谁复核也写明。
- 顺手核查一句课程总要求：“报告列出使用的 Coding Agent、作用范围以及人工确认过的关键改动”——目前散在 `report.md` / `framework.md`，确认没有遗漏后可在此归并索引。

## 4. 任务 C：提交前收尾

1. **v3 误阻量化**（30 分钟，写进 `report.md` 或 `iterations/v3/README.md`）：v2 冻结统计里完整流程误阻 5/6（应通过的 04、06、08、09、11 停在待复核）。v3 的定向检查直接解除 04（基线/目标序列化等价对照）与 08（`audit.py` 缺失 PDF 探针）两例；09、11 是否被覆盖要看其改动文件是否命中 `audit.py` / `jsonio.py` 的路由（大概率不命中，如实写）；06 是高风险规则的**有意行为**。给出“v3 生效后误阻预计 x/6”的口径，标注为事后分析，不得混入冻结统计。
2. **打 tag**：`git tag -a course-final -m "final submission" && git push origin course-final`。
3. **最终自检**（全绿再交）：

   ```sh
   python -X utf8 -m unittest discover -s tests -v
   python -X utf8 scripts/score_eval.py --out .work/recomputed.json
   python -X utf8 scripts/score_eval.py --labels fixtures/reviewed-labels.json --out .work/final-check.json
   ```

   再抽 3–5 个 `README.md` / `report.md` 里的证据链接确认可点开（尤其 GitHub Actions run 链接）。

## 5. 已完成工作速览（都有归档证据）

| 课程要求 | 状态 | 证据 |
| --- | --- | --- |
| 两条可追溯基线样例 | 完成 | `evidence/pilot/`（历史坏版 e37622f / 修复 7aa504a 的原测试 + 探针复跑） |
| 有版本的审查规则 | 完成 | `review.md`（规则 v1，冻结于 `7ffb481`） |
| Agent 审查 + 可用输出 | 完成 | 12 例独立 Codex CLI 会话（`gpt-6-astra`，high），逐例 `evaluation/runs/NN/agent.json` |
| 确定性检查 + CI 接入 | 完成 | `scripts/probe.py` / `scripts/targeted.py` / `scripts/gate.py` + `.github/workflows/replay.yml`；托管跑通通过/阻断/待复核/人工批准四条路径 |
| 证据及人工复核状态 | 完成 | `submissions/dev06/`（人工决定绑定双 SHA + 理由 + 复核人）；门禁校验输入指纹与日志一致性 |
| ≥12 样例（6+6）+ 留出 | 完成 | `fixtures/cases.json`（8 开发 + 4 留出；留出包在规则冻结后才展开） |
| 配对对照实验 | 完成 | `evaluation/report.md` + `evaluation/results.json`（可用 `score_eval.py` 复算，已验证一致） |
| 误判分析 | 完成 | 探针补拦 05/07/12；样例 10 的 Agent 诊断与事后真机复现；复核成本两种机制 |
| 反馈循环：漏放 → 修正 → 验证 | 完成 | CI 退出码漏放 → v2 修复 + 回归测试（`framework.md` 第 4 节）；误阻 → v3 定向检查 + 两个新负例 |
| 跨仓库迁移 | 完成（超出要求） | `transfer/`（dsh-paste-input 的错误分类复验） |

## 6. 仓库地图

| 路径 | 内容 | 什么时候看 |
| --- | --- | --- |
| `README.md` | 项目总览、主实验说明、复跑命令 | 入门 |
| `framework.md` | 基线行为、门禁流程、托管 CI 验收记录 | 想了解整体机制 |
| `protocol.md` / `review.md` | 实验协议 / Agent 审查规则 | 任务 A（只看前者） |
| `evaluation/` | 主实验全部材料（计划、报告、结果、盲审包、逐例证据） | 任务 A |
| `fixtures/` | 样例登记与标签（`initial-labels.json` 是答案，复核后才能看） | 任务 A |
| `submissions/` | 框架验收 6 个开发样例的门禁全记录 | 想看门禁怎么工作 |
| `iterations/v3/` | 误阻改进与两个新负例 | 任务 C |
| `scripts/` / `tests/` | 全部可执行脚本与回归测试 | 复跑 |
| `evidence/` / `transfer/` | 预实验、CI、迭代、跨仓库证据 | 写报告引用 |

## 7. 命令速查（仓库根目录；Windows 记得 `-X utf8`）

```sh
# 门禁回归测试（不需要模型额度）
python -X utf8 -m unittest discover -s tests -v

# 按预登记初标重算指标（输出应与 evaluation/results.json 一致）
python -X utf8 scripts/score_eval.py --out .work/recomputed.json

# 按复核后标签重算
python -X utf8 scripts/score_eval.py --labels fixtures/reviewed-labels.json --out .work/final-score.json

# 干净目录全链路复验（详见 evaluation/plan.md；第三条会调用 Codex CLI，需登录与模型额度）
python -X utf8 scripts/prepare.py .work/replica.git --include-holdout
python -X utf8 scripts/batch_eval.py --repo .work/replica.git --stage tests --out-dir .work/replica-runs
python -X utf8 scripts/batch_eval.py --repo .work/replica.git --stage reviews --out-dir .work/replica-runs
python -X utf8 scripts/score_eval.py --runs .work/replica-runs --out .work/replica-score.json
```

## 8. 环境与注意事项

- 依赖：Git、Python 3.12、uv（首次复跑会安装锁定依赖）；Codex CLI 仅在补跑 Agent 审查时需要。
- 工作区在 `39cfc24` 之后有两处**未提交**改动，提交前请自查 diff：`scripts/score_eval.py`（新增 `--labels` 选项，默认行为不变，已验证默认输出与归档 `evaluation/results.json` 完全一致）和本文件 `HANDOFF.md`。
- `evaluation/review/` 是新目录（`.gitignore` 只排除 `.work/` 和 `__pycache__/`），直接提交即可。
- 冻结纪律仍然有效：`evaluation/plan.md` 的“留出结果不得用于修改本轮配置”；复核发现的问题只能进 `iterations/` 或事后分析，不能回头改冻结配置。
