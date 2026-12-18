# 用 Coding Agent 审查错误处理回归

复旦大学人机交互课程项目，选题四。本仓库管理课程用的审查规则、验证脚本、实验数据与复现说明。被审查的产品是组员维护的 [typeset-mcp](https://github.com/lhh010/typeset-mcp)。

## 一句话结论

在“产品自带测试全绿、但调用方可观察的错误契约已被破坏”这类变更上，原流程漏放 4/6；加入客户端探针后漏放降至 1/6，加入独立 Agent 审查与三态门禁后漏放 0/6。代价是误阻与人工复核，冻结 C 组误阻 5/6，四个局部复验曾推算可降到 1/6。在八个功能候选上，完整流程漏放 0/4、误阻 0/4、人工队列 0/8。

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

需要 Git、Python 3.12 和 uv；只有涉及 Agent 审查的步骤需要已登录的 Codex CLI 和模型额度，其余全部离线可复算。命令在仓库根目录执行。

```sh
# 门禁行为回归（13 项）
python -X utf8 -m unittest discover -s tests -v

# 主实验指标复算（应与 evaluation/results.json 逐字节一致）
python -X utf8 scripts/score_eval.py --out .work/recomputed.json

# 功能批复算
python -X utf8 evaluation/functional/score_paired.py evaluation/functional/formal/runs

# 复跑一个开发样例：01 应通过（退出码 0），05 应阻断（退出码 1）
python -X utf8 scripts/prepare.py .work/subject.git
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-01 --out .work/run-01
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-05 --out .work/run-05
```

完整的干净目录复验、功能批与迁移案例的复跑命令见各自报告。退出码约定：0 通过，1 阻断，2 待复核或基础设施异常。课程仓库自带固定上游版本的 Git 对象与变更包，默认展开八个开发样例，加 `--include-holdout` 才展开留出样例。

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
| `scripts/` · `tests/` | 回放、探针、定向检查、审查包、Agent 运行、门禁、评分、打包；13 项回归测试 |
| `.github/workflows/` | `replay.yml`（PR 门禁）、`functional-pages.yml`（末页回执对照）、`review-comments.yml`（评论式评审校验） |
| `evaluation/` | 主实验、交叉复核、稳定性抽查、迁移记录 |
| `evaluation/functional/` | 功能批：提案、用例、标注材料、冻结协议、正式运行 |
| `iterations/v3/` · `iterations/v4/` | 误阻迭代与负例 |
| `submissions/` · `evidence/` | 开发样例门禁全记录、预实验与托管 CI 证据 |
| `fixtures/` | 样例登记、初标与复核标签、变更包 |
| `evaluation/office/` · `evaluation/field/` · `transfer/` | 实战案例与跨仓库迁移 |

[实验协议](protocol.md) · [样例 SHA 与分组](fixtures/cases.json) · [Agent 审查规则](review.md) · [GitHub Actions 开发样例检查](.github/workflows/replay.yml)
