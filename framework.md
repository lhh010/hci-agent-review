# 课程验收与复跑

本文记录技术框架 v2 的设计、复跑命令与托管 CI 验收，这些记录保留当时的状态。其后的迭代不改变这里的结论：[v3](iterations/v3/README.md) 为改动的 PDF 审查与 JSON 序列化补定向证据，[v4](iterations/v4/README.md) 把同一模式扩展到指南与渲染入口，定向检查的当前路由见第 2 节末尾。主实验与功能批的完整结果见 [evaluation/report.md](evaluation/report.md)。

## 1. 基线行为

以下按上游固定提交及其 README 重建可复跑的路径。历史提交保留了代码和测试，缺少当时的 Agent 对话与人工 review 结论。

```mermaid
flowchart LR
    A[Coding Agent 或开发者提出变更] --> B[形成目标提交]
    B --> C[运行仓库原有 unittest]
    C -->|通过| D[原流程可放行]
    B -.-> E[历史人工审查结论未归档]
    D --> F[MCP 客户端实际读取工具响应]
```

[历史坏版](evidence/pilot/before/result.json)的 64 项原测试全部通过。目录输入触发了协议级工具错误，依赖 JSON 失败对象的 Agent 无法提取机器码。缺失 PDF 的响应缺少 `pages`，依赖该数组的客户端无法按原逻辑遍历。原测试没有从 stdio 客户端同时断言这两条失败路径。[历史修复版](evidence/pilot/after/result.json)复跑 69 项原测试和客户端探针均通过。

## 2. 审查与可执行检查

```mermaid
flowchart LR
    T[指定 subject base/head] --> R[在 head 快照运行原套件和 stdio 探针]
    R --> P[规则、diff、日志组成输入包]
    P --> A[Coding Agent 输出带行号的审查]
    R --> G[最终门禁核对当前证据]
    A --> G
    G -->|硬失败| B[阻断]
    G -->|证据缺失或高风险| H[待复核]
    H -->|绑定 SHA 的人工决定| G
    G -->|证据完整且获准| O[通过]
```

一键验收运行 `python -X utf8 scripts/verify_submission.py`。以下为开发样例手工复跑命令。安装 Git、uv 和 Python 3.12，使用空输出路径。在 PowerShell 中分行执行，05 两步都应返回 1，仍需运行最后一行获取判定记录。两例均以归档 Agent 回答配合实时测试，核对提交、日志、输入包和观察结果。

```sh
python -X utf8 scripts/prepare.py .work/subject.git
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-01 --policy v3 --out .work/fresh01
python -X utf8 scripts/gate.py --require-v3 --repo .work/subject.git --base 31f07cf961277fa33d7123c2c43691a6d5408c77 --head da2997ce58b748b8c65ceee87cab77457cd22037 --submission submissions/dev01 --run .work/fresh01 --out .work/final01.json
python -X utf8 scripts/replay.py --repo .work/subject.git --base baseline --head hci-sample-05 --policy v3 --out .work/fresh05
python -X utf8 scripts/gate.py --require-v3 --repo .work/subject.git --base 31f07cf961277fa33d7123c2c43691a6d5408c77 --head c8a457ba5c75813946a2b4ed400f6762b13a811d --submission submissions/dev05 --run .work/fresh05 --out .work/final05.json
```

为新提交收集审查时，先运行 `replay.py`，再用 `review_packet.py` 生成输入。已登录的 Codex CLI 可以在空临时工作目录用同一模型运行，命令为 `python scripts/run_agent.py --input INPUT.json --out agent.json --model MODEL_ID`。交互审查可以把实际模型返回的 JSON 交给同一命令的 `--response RESPONSE.json` 归档。两种模式都保存模型、输入指纹、提交号、结论和发现。CLI 另记耗时。本节三个开发样例的审查由一个已知开发案例的 Codex Desktop 会话完成，用于验证工程流程，未计时；主实验与功能批的正式审查全部使用独立 CLI 会话。

**定向检查（v3 起，`--policy v3` / `v4`）。** 回放时按改动文件自动附加检查，结果随输入包送审，并由门禁重新核算：

| 改动文件 | 附加检查 | 通过条件 |
| --- | --- | --- |
| `src/typeset_mcp/audit.py` | 对缺失 PDF 经 stdio 调用 `inspect_document`、`audit_document` | 协议层无错误、JSON、`ok=false`、`FILE_NOT_FOUND`、非空消息 |
| `src/typeset_mcp/jsonio.py` | 基线与目标对同一组回执序列化并比对 | 解码后内容相同；仅分隔符空白变化时解除该文件的强制复核 |
| `src/typeset_mcp/guides.py`（v4） | `read_guide("no-such-guide")` | `GUIDE_NOT_FOUND`、非空消息 |
| `src/typeset_mcp/render.py`（v4） | 对文本文件调用 `render_pages` | `NOT_A_PDF`、`pages=[]` |

路由按文件枚举，新模块需要显式登记；这一边界在[迁移记录](evaluation/migration/README.md)中有真实案例。`scripts/targeted.py` 自 v3 冻结后未改动，以保证已归档证据可验证；v4 逻辑位于 `scripts/targeted_v4.py`。`replay.py` 的 `--policy` 默认为 `v3`，课程 CI（`replay.yml`）未显式指定，因此开发样例的 PR 门禁按 v3 运行；v4 的两例在 `iterations/v4/` 中以显式 `--policy v4` 复验。

## 3. 证据与最终状态

每个 `submissions/devNN/` 包含原始运行、当时的输入包和 Agent 回答。门禁依据 Git 核对提交、diff、影响文件和依赖锁，校验协议、探针、审查规则、日志与输入指纹，并比较当前复跑与已审运行的观测结果。共享错误包装器、错误定义及 JSON 序列化列为高风险。Agent 提出待复核也会暂停放行。通过返回 0，阻断返回 1，待复核返回 2。CI 只在最终门禁通过时放行该样例。

课程 PR 修改某份提交材料时自动选中对应样例。也可在 `requests/` 加入含 `sample`、`base_sha`、`head_sha` 的 JSON 请求，三项须与登记表吻合。课程 PR 的 base/head 与产品样例的 base/head 在归档中分别记录。纯框架改动运行门禁回归测试。Actions 手动运行支持选择开发样例。提交人工决定时必须同时填写两个产品提交号与理由，CI 使用 GitHub 提供的发起人身份。提交升级后须重新审查。分支保护与仓库合并权限由仓库设置管理。

| 开发样例 | 判定依据 | 本地最终记录 |
| --- | --- | --- |
| 01 | 只改报错措辞，客户端约定保持 | [通过](submissions/dev01/gate.json) |
| 05 | 原有 84 项测试通过，客户端读到错误的机器码，Agent 定位到目标文件第 118 行 | [阻断](submissions/dev05/gate.json) |
| 06 | 共享包装器保留空的可选对象，需维护者确认；维护者明确批准了该 SHA | [待复核](submissions/dev06/gate.json) · [人工原始决定](submissions/dev06/human.json) · [复核后通过](submissions/dev06/approved.json) |

重跑 05 时将上述命令中的样例改为 `hci-sample-05`、提交改为 `c8a457ba5c75813946a2b4ed400f6762b13a811d`，并使用 `submissions/dev05` 和新的输出目录。自动回放和最终门禁都会返回 1。重跑 06 使用 `2cf1bb7fb5fe4fff52ccf29a423380e6fc9ce1fb`，本地可用 `--human submissions/dev06/human.json` 重放维护者的决定。GitHub 托管运行需使用经身份验证的人工决定入口。

## 4. 一次实际漏放与修正

[旧版样例 01](evidence/ci/dev01/result.json) 同时记录了 `automated_decision=pass`、`improved_decision=review` 和两项 `pending`。当时工作流使用自动检查的退出码，[GitHub 因此显示成功](https://github.com/lhh010/hci-agent-review/actions/runs/46707766062)。对“强制审查证据缺失”的输入，这构成一次漏放。

v2 将 CI 的最终退出码交给 `gate.py`。在**同一个样例 01 的 SHA** 上保留相同测试、日志与输入包，仅移除 Agent 回答，复跑得到 [review，退出码 2](evidence/iteration/missing-review.json)。恢复该提交的实际回答后得到 [pass，退出码 0](submissions/dev01/gate.json)。另外覆盖旧输入指纹、改动的日志、过期人工决定，以及人工批准无法覆盖确定性失败等情形。回归命令为 `python -X utf8 -m unittest discover -s tests -v`，现为 20 项，课程 CI 的 framework job 每次运行先执行。

## 统一报告的生成

`FinalReport.pdf` 由 `FinalReport.md` 经 `scripts/build_report.py` 排版。ReportLab 不是项目依赖，用隔离环境生成：`uv run --no-project --python 3.12 --with "reportlab==4.4.9" python -X utf8 scripts/build_report.py`，需要 Windows 微软雅黑字体。

## 托管 CI 验收记录

下表四次运行都执行了 84 项上游测试，并保存了同次运行的测试日志、探针响应和最终决定。GitHub 将阻断和待复核都显示为失败，具体原因见各自的 `final.json`。

| 检查对象 | 门禁结论 | 可复查证据 |
| --- | --- | --- |
| 01，诊断措辞变更 | 通过；记录同时绑定课程 PR 和产品变更的两组 SHA | [草稿 PR #1](https://github.com/lhh010/hci-agent-review/pull/1) · [CI](https://github.com/lhh010/hci-agent-review/actions/runs/46711531009) · [最终记录](evidence/gate-v2/dev01/final.json) |
| 05，编码错误被报成文件缺失 | 阻断；原有测试全部通过，客户端探针和 Agent 均发现回归 | [CI](https://github.com/lhh010/hci-agent-review/actions/runs/46711389771) · [最终记录](evidence/gate-v2/dev05/final.json) |
| 06，共享包装器保留空诊断对象，未提供人工决定 | 待复核；原有测试与探针均通过 | [CI](https://github.com/lhh010/hci-agent-review/actions/runs/46711928462) · [最终记录](evidence/gate-v2/dev06-pending/final.json) |
| 06，同一产品提交与规则版本，提供维护者决定 | 通过；记录含复核人、批准理由和实际复核的 SHA | [CI](https://github.com/lhh010/hci-agent-review/actions/runs/46711829315) · [最终记录](evidence/gate-v2/dev06-approved/final.json) |

首次托管复验 06 时，Windows runner 已写入通过记录，随后打印中文理由触发编码异常。工作流固定 UTF-8 后，同一产品提交携带相同批准理由成功完成。[首次运行](https://github.com/lhh010/hci-agent-review/actions/runs/46711346692) · [工作流修正](https://github.com/lhh010/hci-agent-review/commit/6b0861c666e3f1d33d099b447a17ca22d74cc7ce)
