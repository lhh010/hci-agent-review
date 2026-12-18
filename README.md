# 用 Coding Agent 审查错误处理回归

[统一报告 PDF](FinalReport.pdf) · [Markdown 原文](FinalReport.md) · [开发者视图与行内评论](evaluation/experience.md) · [一键验收](#复跑)

复旦大学人机交互课程项目，选题四。本仓库管理课程用的审查规则、验证脚本、实验数据与复现说明。被审查的产品是组员维护的 [typeset-mcp](https://github.com/lhh010/typeset-mcp)。

## 一句话结论

在“产品自带测试全绿、但调用方可观察的错误契约已被破坏”这类变更上，原流程漏放 4/6；加入客户端探针后漏放降至 1/6，加入独立 Agent 审查与三态门禁后漏放 0/6。代价是误阻与人工复核，冻结 C 组误阻 5/6，[事后全量复验](iterations/v4/full/README.md)实测 v4 误阻 1/6、人工队列 2/12。在八个功能候选上，完整流程漏放 0/4、误阻 0/4、人工队列 0/8。

## 从哪里开始读

| 想了解 | 看这里 |
| --- | --- |
| 整套流程怎么搭、怎么跑、证据长什么样 | [framework.md](framework.md)：基线行为、流程图、复跑命令、托管 CI 验收记录 |
| 主实验的结果与分析 | [evaluation/report.md](evaluation/report.md)：12 例配对实验、v3/v4 误阻分析、启发式评估、稳定性抽查、迁移记录 |
| 实验怎么设计、怎么冻结 | [protocol.md](protocol.md)（可观测约定）· [evaluation/plan.md](evaluation/plan.md)（冻结配置）· [review.md](review.md)（Agent 审查规则） |
| 标签是谁定的、可不可信 | [evaluation/review/cross-check.md](evaluation/review/cross-check.md)：组员交叉复核与裁定 |
| 第二轮：真实功能变更 | [evaluation/functional/formal/report.md](evaluation/functional/formal/report.md)：八例 A/B/C 配对评测 |
| 流程用到最新产品版本上行不行 | [evaluation/migration/README.md](evaluation/migration/README.md)：三个真实上游提交的迁移记录 |
| 三个人各做了什么 | [CONTRIBUTIONS.md](CONTRIBUTIONS.md)：分工、评审记录与脱敏审查 |

## 流程

对每一对精确的 base/head 提交：在锁定环境复放产品自带测试，经 MCP stdio 运行客户端探针，按改动文件路由定向检查（v3/v4），把规则、diff 与测试证据组成无标签输入包交给独立 Codex CLI 会话审查，最后由门禁核对提交、依赖锁、日志哈希与输入指纹，给出 **通过 / 阻断 / 待复核** 三态；人工决定绑定双 SHA 与理由。课程 CI 在PR 上检查框架，对指定的请求或提交路径再复跑产品门禁。

## 三轮证据

**1. 冻结主实验（12 例错误契约）。** 8 开发 + 4 留出，6 应阻断 + 6 应通过，标签经组员交叉复核与预登记初标一致。完整流程漏放 0/6，但把 5/6 的兼容变更送入复核。逐例证据在 `evaluation/runs/`，可用 `scripts/score_eval.py` 复算。[报告](evaluation/report.md)

**2. 误阻迭代。** [v2](framework.md) 修掉一次真实的 CI 漏放（门禁给出 review 时仓库仍显示成功）；[v3](iterations/v3/README.md) 为 PDF 审查与 JSON 序列化补定向证据，解除 04、08；[v4](iterations/v4/README.md) 扩展到指南与渲染入口，解除 09、11。每轮配独立负例验证。

**3. 功能批（8 例，四个历史提交及四个受控变体）。** 四个需求家族各配一好一坏两个候选，均为已曝光样例，组员知情评审。产品自带测试漏放 1/4，末页集合探针补上；Agent 在八例中未增加拦截，B、C 判定完全相同，C 的中位耗时比 B 多 22 秒。[报告](evaluation/functional/formal/report.md)

**补充材料。** 四例二次采样判定 4/4 一致（[稳定性抽查](evaluation/stability/README.md)）；流程原样用于产品 0.5.0 的三个真实历史提交，无需改动即可运行，并正确拦截一处锁文件漂移（[迁移记录](evaluation/migration/README.md)）；换仓库的迁移案例（[跨仓库验证](#跨仓库验证)）；真实 Office PR 与长文档实战（[office](evaluation/office/README.md) · [field](evaluation/field/README.md)）。

## 复跑

在解压目录或仓库根目录执行。使用 Python 3.12、Git 和 uv（评测版 0.13.10）。首次同步依赖需要网络或完整本机缓存。下列验收重用已经签入的 Agent 回答，无需模型账户或 Office。

```sh
python -X utf8 scripts/verify_submission.py
```

脚本新建 `.work/verify-*`，从随包的 Git 对象还原全部提交，运行框架测试，复算冻结 v2、事后 v4 与功能批首轮和补齐两组结果，校验行内评论，最后按课程 CI 使用的 v3 实跑 01 和 05。**01 必须通过（0），05 必须因编码探针失败阻断（1）**。全部符合才返回 0 并写入 `verified.json`。证据缺失、异常退出或错误原因不符都会导致验收失败。只复核离线归档可加 `--archive-only`，仅需 Python 与 Git，不包含两次实时复跑。

[逐步命令和完整 SHA](framework.md) · [主实验重新采样](evaluation/plan.md) · [v4 复验](iterations/v4/README.md) · [功能批复算](evaluation/functional/formal/report.md)。评分固定登记表、复核标签与归档回执指纹，检查日志、提交、输入包、判定及计时。指纹用于检测相对已提交版本的变化。真实新采样请在独立目录用 `--replication`，不计入冻结结果。

ZIP 内可直接复算功能批。重新采集功能批须使用课程 Git 仓库在 `56218b1` 的干净检出，Windows 上安装 Word、PowerPoint，准备 uv 离线依赖、Typst 缓存和已登录的 Codex CLI。见[冻结协议](evaluation/functional/formal/README.md)。产品迁移案例另需包含历史提交的产品克隆。

## 预实验记录

| 目标 | 原有测试 | stdio 探针 |
| --- | --- | --- |
| [历史坏版 e37622f](evidence/pilot/before/result.json) | 64 项通过 | 拦下目录输入和缺失 PDF 两种错误响应 |
| [历史修复 7aa504a](evidence/pilot/after/result.json) | 69 项通过 | 三项通过 |
| [开发样例 01](evidence/pilot/dev01/result.json) | 84 项通过 | 三项通过 |
| [开发样例 05](evidence/pilot/dev05/result.json) | 84 项通过 | 拦下无效 UTF-8 的错误码回归 |

这四次运行是实验设计的起点：原有测试全部通过，而客户端契约已被破坏。两个开发变更随后在 GitHub 托管的 Windows runner 独立复验：[样例 01](https://github.com/lhh010/hci-agent-review/actions/runs/46707766062) 通过，[样例 05](https://github.com/lhh010/hci-agent-review/actions/runs/46707861514) 的探针收到 `FILE_NOT_FOUND`（预期 `ENCODING_NOT_UTF8`）而阻断。

## 跨仓库验证

换一个项目后，哪些审查规则和证据检查可以复用，哪些依赖该项目自己的接口约定？首个迁移案例使用自有浏览器插件 dsh-paste-input：在两个固定提交上加载实际发布的客户端入口，用离线替身模拟 GitHub 返回 403 与网络连接失败，读取用户可见的提示。旧版对两种输入均显示“网络不可达”，修复版分别提示“拒绝访问”和“网络不可达”。“在固定提交上从调用方确认错误类别”的做法可以迁移，具体探针需从 MCP 响应改成读取插件状态提示。此案例单列，仅验证可执行检查的迁移。复跑：`node transfer/paste-input.mjs <插件的本地 Git 仓库>`。[上游修复](https://github.com/lhh010/dsh-paste-input/commit/9d173cb43323d33908317f1eaa9e3787840f549e) · [四条原始输出](transfer/paste-input-results.json)

## 目录

| 路径 | 内容 |
| --- | --- |
| `scripts/` · `tests/` | 回放、探针、定向检查、审查包、Agent 运行、门禁、评分、打包；回归测试 |
| `.github/workflows/` | `replay.yml`（PR 门禁）、`functional-pages.yml`（末页回执对照）、`review-comments.yml`（评论式评审校验） |
| `evaluation/` | 主实验、交叉复核、稳定性抽查、迁移记录 |
| `evaluation/functional/` | 功能批：提案、用例、标注材料、冻结协议、正式运行 |
| `iterations/v3/` · `iterations/v4/` | 误阻迭代与负例 |
| `submissions/` · `evidence/` | 开发样例门禁全记录、预实验与托管 CI 证据 |
| `fixtures/` | 样例登记、初标与复核标签、变更包 |
| `evaluation/office/` · `evaluation/field/` · `transfer/` | 实战案例与跨仓库迁移 |

[实验协议](protocol.md) · [样例 SHA 与分组](fixtures/cases.json) · [Agent 审查规则](review.md) · [GitHub Actions 开发样例检查](.github/workflows/replay.yml)

报告 PDF 已随包提供。只有重新排版才需在含微软雅黑的 Windows 上安装 reportlab 4.4.9，执行 `python -X utf8 scripts/build_report.py`。
