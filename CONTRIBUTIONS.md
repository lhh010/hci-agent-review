# 成员工作与评审记录

对应课程“验收记录与个人贡献”评分项。下表以 Git 提交与归档文件为证据。

## 分工与证据

| 成员 | 账号 | 主要职责 | 关键证据 |
| --- | --- | --- | --- |
| 李海豪（24302010010） | lhh010 | 实验设计、全部工程脚本、主实验执行、v3/v4 迭代、功能批冻结与 A/B/C 配对运行 | 见下方逐项 |
| 印伟辰（23302010024） | Jiadezhende | 原批 12 例交叉复核、功能批 F01–F04 正式标注与评论式评审、两份实验报告评审 | [交叉复核](evaluation/review/yinweichen.json)（PR #2）、[功能批标注](evaluation/functional/annotations/)（PR #7）、[报告评审意见](evaluation/review/final-report-review-yin.md) |
| 丘俊（23307130289） | qiujun2004 | 功能批 8 例候选评审；功能批 F05–F08 正式标注 | `evaluation/review/qiujun.json`（PR #4）；`evaluation/functional/annotations/F05–F08/`（PR #6、#8） |

### 李海豪（lhh010，学号 24302010010）

- 实验协议、审查规则与 12 个受控样例登记：提交 `4015514`、`2c10ddc`、`7ffb481`
- 回放、探针、审查包、批处理与评分脚本：`scripts/`（replay / probe / review_packet / batch_eval / run_agent / targeted / gate / score_eval）
- 主实验 12 例配对运行与报告：提交 `449d916`、`f9e709c`、`889f969`，材料在 `evaluation/`
- 三态门禁与 CI 接入、托管四路径验收：提交 `f5a58d4`、`c66c887`、`7ffb481`、`39cfc24`，工作流 `.github/workflows/replay.yml`
- v2 漏放修复与 v3 误阻定向检查、两个新负例：提交 `17655df`、`39cfc24`，`iterations/v3/` 与 `tests/`
- 真实 Office PR 与长文档实战案例复验：提交 `afd2e68`、`7a37d87`，`evaluation/office/`、`evaluation/field/`
- 功能批 8 候选构造、预检与锁定套件回执：提交 `4835c8e`、`27e3abc`、`cdf5d07`、`c88a31c`、`782806b`，`evaluation/functional/`
- 交叉复核支撑：`scripts/score_eval.py` 的 `--labels` 选项（提交 `7b6980a`）、`fixtures/reviewed-labels.json`、`evaluation/results-reviewed.json`
- v4 指南与渲染入口定向检查、两例 Agent 复审与门禁终局：提交 `68d6e2a`、`6bfa192`，`iterations/v4/`、`scripts/targeted_v4.py`
- 二次采样稳定性抽查与打包脚本：提交 `b980859`、`baa4324`，`evaluation/stability/`、`scripts/package.py`
- 流程用于产品 0.5.0 真实提交的迁移记录：提交 `ab077bd`，`evaluation/migration/`
- 功能批标注材料平铺与 TODO（提交 `fe45514`）；功能批冻结、托管正负末页对照与八例 A/B/C 配对运行：提交 `56218b1`、`71dc83c`、`c71875e`，`evaluation/functional/formal/`

### 印伟辰

- 原批 12 例人工复核：15 分钟，12/12 与预登记初标一致；知情复核已披露，见 `evaluation/review/yinweichen.json`
- 功能批 F01–F04 正式标注与逐行评论式评审：`annotations/F01–F04/decision.json` 与 `commented_change.diff`（提交 `8a9b1c8`、`11b1a3b`，PR #7）
- 评审功能批与主实验报告。结合 F06 区分测试检出与 Agent 辅助定位，建议增加 D 组对照。结合样例 09 分析审查时可见的代码范围，并区分人工复核的触发原因和处理耗时。详见[评审意见](evaluation/review/final-report-review-yin.md)。

### 丘俊

- 功能批 8 例候选评审：8 个独立 AI 会话按同一提示词评审后署名汇总，披露见 `evaluation/review/qiujun.json` 原件
- 功能批 F05–F08 正式标注：`annotations/F05–F08/decision.json`，含 stdio 实测验证记录（提交 `a608e8d`、`31f32f7`，PR #6、#8）

## 评审记录

| 被评审的对象 | 评审方 | 记录位置 |
| --- | --- | --- |
| 预登记初标（12 例） | 印伟辰 | `evaluation/review/cross-check.md`（无分歧，最终标签与初标一致） |
| 功能批 8 候选 | 丘俊 | `evaluation/review/qiujun.json` |
| 功能批 F01–F04 标签 | 印伟辰 | `evaluation/functional/annotations/F01–F04/decision.json` |
| 功能批 F05–F08 标签 | 丘俊 | `evaluation/functional/annotations/F05–F08/decision.json` |
| 功能批分歧对照与冻结 | 李海豪 | `evaluation/review/cross-check.md`、`evaluation/functional/formal/labels.json` |
| 门禁行为回归 | 自动化测试 | `tests/`（13 项）；课程 CI 的 framework job 每次运行先执行 |
| 托管复验（通过/阻断/待复核/人工批准四路径） | GitHub Actions | `evidence/gate-v2/`、`iterations/v3/hosted-04.json`、`iterations/v3/hosted-08.json` 及各自 CI 运行链接 |
| 功能批冻结标签 | 李海豪对照，印伟辰、丘俊分别提交 | `evaluation/review/cross-check.md`、`evaluation/functional/formal/labels.json` |
| 迁移记录（三个真实上游提交） | 李海豪执行，Agent 独立审查 | `evaluation/migration/README.md` |
| 主实验报告与功能批报告 | 印伟辰 | 2026 年 12 月 19–20 日（北京时间）通读 `c185e39` 版，提出 [4 条评审意见和 3 条措辞与引用建议](evaluation/review/final-report-review-yin.md)。Codex 协助核对代码、复算指标并比对 `9f38656` 版 |
| 最终报告与本文件 | 丘俊 | 2026-12-20 00:39（北京时间）通读并复核 [主实验报告](evaluation/report.md)、[功能批报告](evaluation/functional/formal/report.md) 与本文件 |

## 脱敏审查（2026-12-08）

对全部 Git 跟踪文件执行了密钥、令牌、邮箱与本地路径扫描：无凭证类内容；`__pycache__` 与 `.work/` 未被跟踪。归档日志与输入包中的本机解释器路径（`C:\Users\…\AppData\Roaming\uv\python\…`，来自 asyncio 输出）与 `result.json` 的日志哈希、Agent 输入签名互锁，事后改动会破坏可验证证据链；其中仅含本机用户名（与公开的 GitHub 账号同源）、无任何凭证，故保持原样。已移除一份未被任何记录引用的原始 CLI 失败转录（含完整本地盘符路径）与内部交接文档。

## 12 月 18 日复验与报告

李海豪负责的工程与评测部分使用 Codex 辅助完善。新增评分校验、v4 全量复验、解压验收脚本与统一报告。F04 两条评论的课程处理由自动复验生成，未新增组员人工判断。原始评测与后续复验分目录归档。

## 提交分工备忘

最终交付：仓库打 `course-final` 标签后，在干净工作树上运行 `python -X utf8 scripts/package.py --student-id 24302010010`，生成 `24302010010_FinalProject.zip`（脚本输出文件数与 sha256 供核对，仅收录 Git 跟踪文件）；三名成员各自向 elearning 上传相同内容（截止 2026-12-31 23:59:59），并附 GitHub 仓库地址。
