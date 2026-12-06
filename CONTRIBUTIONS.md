# 成员工作与评审记录

对应课程“验收记录与个人贡献”评分项。下表以 Git 提交与归档文件为证据；**印伟辰与丘俊的学号请在提交前补齐**。

## 分工与证据

| 成员 | 账号 | 主要职责 | 关键证据 |
| --- | --- | --- | --- |
| 李海豪（24302010010） | lhh010 | 实验设计、全部工程脚本、主实验执行、v3 改进与托管验收、功能批构造 | 见下方逐项 |
| 印伟辰（学号待填） | Jiadezhende | 原批 12 例标签交叉复核 | `evaluation/review/yinweichen.json`（提交 c5f21df，PR #2） |
| 丘俊（23307130289） | qiujun2004 | 功能批 8 例候选评审（AI 会话汇总，附披露） | `evaluation/review/qiujun.json`（提交 cb8b4f3，PR #4） |

### 李海豪（lhh010，学号 24302010010）

- 实验协议、审查规则与 12 个受控样例登记：提交 `4015514`、`2c10ddc`、`7ffb481`
- 回放、探针、审查包、批处理与评分脚本：`scripts/`（replay / probe / review_packet / batch_eval / run_agent / targeted / gate / score_eval）
- 主实验 12 例配对运行与报告：提交 `449d916`、`f9e709c`、`889f969`，材料在 `evaluation/`
- 三态门禁与 CI 接入、托管四路径验收：提交 `f5a58d4`、`c66c887`、`7ffb481`、`39cfc24`，工作流 `.github/workflows/replay.yml`
- v2 漏放修复与 v3 误阻定向检查、两个新负例：提交 `17655df`、`39cfc24`，`iterations/v3/` 与 `tests/`
- 真实 Office PR 与长文档实战案例复验：提交 `afd2e68`、`7a37d87`，`evaluation/office/`、`evaluation/field/`
- 功能批 8 候选构造、预检与锁定套件回执：提交 `4835c8e`、`27e3abc`、`cdf5d07`、`c88a31c`、`782806b`，`evaluation/functional/`
- 交叉复核支撑：`scripts/score_eval.py` 的 `--labels` 选项（提交 `7b6980a`）、`fixtures/reviewed-labels.json`、`evaluation/results-reviewed.json`

### 印伟辰

- 原批 12 例人工复核：15 分钟，12/12 与预登记初标一致；知情复核已披露，见 `evaluation/review/yinweichen.json`

### 丘俊

- 功能批 8 例候选评审：8 个独立 AI 会话按同一提示词评审后署名汇总，披露见 `evaluation/review/qiujun.json` 原件

## 评审记录

| 被评审的对象 | 评审方 | 记录位置 |
| --- | --- | --- |
| 预登记初标（12 例） | 印伟辰 | `evaluation/review/cross-check.md`（无分歧，最终标签与初标一致） |
| 功能批 8 候选 | 丘俊 | `evaluation/review/qiujun.json` |
| 门禁行为回归 | 自动化测试 | `tests/`（8 项）；课程 CI 的 framework job 每次运行先执行 |
| 托管复验（通过/阻断/待复核/人工批准四路径） | GitHub Actions | `evidence/gate-v2/`、`iterations/v3/hosted-04.json`、`iterations/v3/hosted-08.json` 及各自 CI 运行链接 |
| 最终报告与本文件 | 待安排 | 建议提交前由印伟辰或丘俊通读并在 `evaluation/report.md` 复核段落登记时间 |

## 提交分工备忘

最终交付：仓库打 `course-final` 标签后，在干净工作树上运行 `python -X utf8 scripts/package.py --student-id 24302010010`，生成 `24302010010_FinalProject.zip`（脚本输出文件数与 sha256 供核对，仅收录 Git 跟踪文件）；三名成员各自向 elearning 上传相同内容（截止 2026-12-31 23:59:59），并附 GitHub 仓库地址。
