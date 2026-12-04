# 用 Coding Agent 审查错误处理回归

复旦大学人机交互课程项目，选题四。本仓库集中管理课程用的审查规则、验证脚本、实验数据与复现说明。

**技术框架 v2 已接入课程 CI。** 查看[四项目标、流程图、复跑命令与真实人工决定](framework.md)。下文的预实验记录保留当时的判定，v2 的最终结论见各开发样例的门禁记录。

本轮 12 个提交采用[冻结配置](evaluation/plan.md)。独立复核者可以直接打开[无标签审查材料](evaluation/blind-review.md)，按编号记录预期通过或阻断及理由。保留原始判断、复核时间和对歧义样例的说明，再与初标对照。

12 个提交的机器评测均已完成。[配对实验报告](evaluation/report.md) 汇总原测试、客户端探针和完整流程的漏放、误阻、复核比例及耗时，并含 v3 误阻事后分析与基线/改进工作流的启发式评估；标签经组员交叉复核确认，与预登记初标一致。

12 月 3 日完成了一份事后知情人工复核，12 个判断与初标一致，最终标签与复核后重算已归档。下一轮以四个真实功能需求组织八个候选变更，重点观察功能实现能否正确放行、行为回归由哪个环节发现。追加评测将单独报告。[交叉复核记录](evaluation/review/cross-check.md) · [复核后重算](evaluation/results-reviewed.json) · [执行方案](evaluation/functional/proposal.md) · [用例与验收条件](evaluation/functional/cases.md)

后续的[门禁 v3 开发复验](iterations/v3/README.md)为改动的 PDF 接口补充客户端证据，并用基线/目标序列化对照收窄格式变更的高风险判定。原先进入复核的 04、08 均通过；两个新增的错误码和字段类型负例均被阻断。v4 又把同一模式扩展到指南与渲染入口，原先复核的 09、11 亦通过，见[门禁 v4](iterations/v4/README.md)。

八个功能变更已打包，可以按编号分发给组员。每包包含一项需求、完整代码差异和一张空白判定表。[领取单例包与填写说明](evaluation/functional/review-packets/README.md)

## 主实验

答辩补充材料用产品的真实 Office PR 复跑了两个版本的客户端错误响应，并整理了 Word 试卷、PPTX 越界提示和 SVG 尺寸修复各自能支持的结论。[实战案例与复跑命令](evaluation/office/README.md)

另一轮长文档实测用到单独补看末页。固定提交复验发现，保留末页的改动使 25 页请求返回了错误的漏页清单。附录另收录三篇论文的最终产物校验值。[其他 agent 的实战记录与独立复验](evaluation/field/README.md)

研究问题是：在同一批代码变更上，增加 Agent 审查和可执行的接口契约检查，能发现多少原流程漏掉的错误处理回归，又增加多少误阻和人工复核成本？

主实验使用组员维护、计划开源的 [typeset-mcp](https://github.com/lhh010/typeset-mcp)。例如，客户端调用 `render_pages` 打开不存在的 PDF 时，需要能从响应中读取错误码和空的 `pages` 列表。已有的测试探针和历史复现记录位于上游的[固定提交](https://github.com/lhh010/typeset-mcp/tree/63f379bb89a01dde8008653faf3850e9610ea481/course)。

计划用相同的至少 12 个独立变更对比现有流程与改进流程，覆盖至少 6 个应通过和 6 个应阻断样例。提前留出至少 4 个检验样例，两类各至少 2 个，规则冻结后启用。记录每次判断对应的提交、证据和耗时，比较漏放率、误阻率、中位检查耗时及人工复核比例。

## 跨仓库验证

其他仓库用于回答一个问题：换一个项目后，哪些审查规则和证据检查可以复用，哪些依赖该项目自己的接口约定？后续按真实缺陷和可复现性选择仓库，固定提交，并单独报告迁移案例的结果。

首个迁移案例使用自有浏览器插件 dsh-paste-input。在两个固定提交上加载实际发布的客户端入口，通过离线替身分别模拟 GitHub 返回 403、网络连接失败，读取用户可见的提示。旧版对两种输入均显示“网络不可达”，修复版分别提示“拒绝访问”和“网络不可达”。“在固定提交上从调用方确认错误类别”的做法可以迁移；具体探针需要从 MCP 响应改成读取插件的状态提示。此案例单列，仅验证可执行检查的迁移。复跑命令为 `node transfer/paste-input.mjs <插件的本地 Git 仓库>`。[上游修复](https://github.com/lhh010/dsh-paste-input/commit/9d173cb43323d33908317f1eaa9e3787840f549e) · [四条原始输出](transfer/paste-input-results.json)

## 复跑开发样例

需要 Git、Python 3.12 和 uv。首次运行需要下载锁定的 Python 依赖。课程仓库包含固定上游版本的 Git 对象和独立变更包，复跑开发样例可直接从这里开始。以下命令在仓库根目录执行。

```sh
python -X utf8 scripts/prepare.py .work/subject.git
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-01 --out .work/run-01
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-05 --out .work/run-05
python -X utf8 scripts/review_packet.py --repo .work/subject.git --base baseline --head hci-sample-05 --result .work/run-05/result.json --out .work/review-05.json
```

样例 01 调整诊断措辞，自动检查退出码为 0。样例 05 将编码错误映射为文件缺失，退出码为 1。退出码 2 表示基础设施异常。每次使用新的输出目录以保留先前的记录。输出包括安装日志、完整 unittest 日志、原始 stdio 响应和带提交号的判断。`review_packet.py` 会拒绝复用其他提交的测试结果。

## 预实验记录

| 目标 | 原有测试 | stdio 探针 |
| --- | --- | --- |
| [历史坏版 e37622f](evidence/pilot/before/result.json) | 64 项通过 | 拦下目录输入和缺失 PDF 两种错误响应 |
| [历史修复 7aa504a](evidence/pilot/after/result.json) | 69 项通过 | 三项通过 |
| [开发样例 01](evidence/pilot/dev01/result.json) | 84 项通过 | 三项通过 |
| [开发样例 05](evidence/pilot/dev05/result.json) | 84 项通过 | 拦下无效 UTF-8 的错误码回归 |

这四次运行记录了原有测试和附加探针的表现。Agent 与人工判断均标为待办；正式评测需先完成独立标注复核，再冻结规则。四个留出提交存放于单独的 bundle，默认复跑命令仅展开八个开发样例。

两个开发变更已在 GitHub 托管的 Windows runner 独立复验。样例 01 的 84 个原有测试和探针均通过。[CI 运行](https://github.com/lhh010/hci-agent-review/actions/runs/46707766062) · [结果与提交号](evidence/ci/dev01/result.json)

样例 05 的 84 个原有测试全部通过。探针收到 `FILE_NOT_FOUND`，预期为 `ENCODING_NOT_UTF8`，因此检查以失败状态结束并归档证据。[CI 运行](https://github.com/lhh010/hci-agent-review/actions/runs/46707861514) · [结果与提交号](evidence/ci/dev05/result.json)

[实验协议](protocol.md) · [样例 SHA 与分组](fixtures/cases.json) · [Agent 审查规则](review.md) · [GitHub Actions 开发样例检查](.github/workflows/replay.yml)
