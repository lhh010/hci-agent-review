# 迁移记录：流程在真实产品演进上的使用

冻结实验（12 例错误契约、8 例功能变更）之后，产品仓库 typeset-mcp 在两周内从 v0.2.x 演进到 v0.5.0（84 个文件、+6915 行，测试从 84 项增至 220 项）。本记录回答一个问题：**不改动任何受控样例，现有审查流程直接用于真实历史提交时，哪些检查可以直接复用，哪些地方暴露能力缺口。** 本记录属事后迁移案例，不并入冻结统计。

## 选取的真实提交

| 编号 | 上游提交 | 改动文件 | 迁移意义 |
| --- | --- | --- | --- |
| 45b1071 | `c9c0495..fc4a0be`，预警陈旧 MCP 进程并修复 PDF 预览续页 | `render.py`、`server.py`、`_version.py` 等 | 高风险文件（共享包装器）+ 定向路由命中 |
| 963924b | `b21c64d..963924b`，Round 8：末页保留、Type3 字体、表格转义 | `audit.py`、`render.py`、`mdlint.py` | v3/v4 路由命中；与功能批 F03/F06 同源的真实修复 |
| fb57c8e | `4bd2930..fb57c8e`，Office 渲染 Low Integrity 检测 | `office_render.py`、`render_office.ps1` | **修改两个既有文件，现有定向路由不覆盖** |

## 运行结果

三例均使用 `--policy v4`：锁定环境复放（`uv sync --locked`）、产品自带测试、通用探针、按文件路由的定向检查，再以独立 Codex CLI 会话（`gpt-6-astra`、high）审查无标签输入包，最终门禁核对证据链。产品测试共执行 431 项（220 + 103 + 108，按各自提交日志计数）。目录 45b1071 沿用首次尝试的名称，该提交锁文件检查失败，成功运行的 head 是 fc4a0be。

| 编号 | 自带测试 | 通用探针 | 定向检查 | Agent 判定 | 门禁终局 |
| --- | --- | --- | --- | --- | --- |
| 45b1071 | 220 项通过 | 通过 | 命中 3 项（`inspect_document`、`audit_document`、`render_pages`），通过 | review（2 条发现） | **review**（高风险文件 `server.py` + Agent 请求复核） |
| 963924b | 103 项通过 | 通过 | 命中 3 项，通过 | review（3 条发现） | **review** |
| fb57c8e | 108 项通过 | 通过 | 未路由（改动文件不在路由表内） | review（3 条发现） | **review** |

三例门禁均无证据异常（`evidence_error` 为空），终局为 review 而非 pass 的原因是 Agent 提出了有依据的补证请求，而非确定性失败。原始记录：[45b1071](45b1071/gate.json) · [963924b](963924b/gate.json) · [fb57c8e](fb57c8e/gate.json)。

## 哪些东西直接复用了

- **锁定环境复放与证据链校验**：对真实历史提交原样可用，三个版本合计 431 项测试、日志哈希、Agent 输入签名、门禁核对全部通过，无需改动任何脚本。
- **定向路由按文件自动命中**：改 `render.py` / `audit.py` 的真实提交自动获得对应探针；冻结实验中构造的“受影响文件 → 定向探针”映射在真实演进上成立。
- **Agent 的补证请求与功能批结论互证**：963924b 的 Agent 发现指出 `render.py` 末页保留分支“没有探针覆盖、无法确认超限请求的页码结果”——这正是功能批 F03/F06 已用专门探针评测过的修复（F06 中 B 组探针抓出回执矛盾）。两批独立证据指向同一处，说明该缺口的识别是稳定的。

## 暴露的能力缺口

**1. Office 入口不在路由表内。** fb57c8e 只改 `office_render.py` 与 `render_office.ps1`，现有路由（`audit.py`、`jsonio.py`、`guides.py`、`render.py`）不会附加定向检查，只有通用探针。Agent 准确指出：新错误码 `OFFICE_SANDBOX_BLOCKED` 替代了旧的失败码，而“现有 render_pages 探针仅覆盖缺失 PDF”，并给出可执行的补证动作（Low Integrity 环境下对 base/head 做同一调用并比对响应）。这是**规则迁移的边界**：路由表按文件枚举，新模块需要显式登记。课程仓库的 `evaluation/office/` 已有 Office 真实 PR 的客户端错误复验材料，可作为补充证据的来源。

**2. Agent 看到了探针看不到的深层风险。** 45b1071 把所有工具响应改为经 `_receipt` 包装，在每个回执中注入 `server_status()`。Agent 的发现指出：若 `server_status()` 自身抛出未被捕获的异常，`_tool` 的异常分支会再次调用同一个 `_receipt`，**可能吞掉原本应返回的应用错误 JSON**，并给出复现动作（进程内把 `server_status` 替换为抛异常的函数，检查错误回执是否仍可返回）。这是“共享包装器列为高风险”规则的又一次命中，也是 Agent 在没有专门探针的情况下从 diff 推断出的真实风险。该发现作为建议验证动作归档，未在上游验证或修复。

**3. 锁文件漂移被严格模式拦截。** 首次以 45b1071 本身为 head 复放时，`uv sync --locked` 失败：该提交把包版本升到 0.4.0 但未同步 `uv.lock`，上游在下一个提交 `fc4a0be` 才补齐。流程判定为 `infrastructure_error`，未产出任何判断。[原始 setup 日志](lockfile-drift/setup.log) · [回执](lockfile-drift/result.json)。这是流程的**预期行为**：锁定环境不可复现的提交不应被宣告通过。本记录随后以上游修复后的 `fc4a0be` 为 head 重跑。

## 对冻结实验的含义

核心错误码（`FILE_NOT_FOUND`、`ENCODING_NOT_UTF8`、`GUIDE_NOT_FOUND`、`NOT_A_PDF`）与 `render_pages` 的 `pages=[]` 约定在上游 0.5.0 中原样保留；产品自带测试增至 220 项后，仍未从 stdio 客户端断言这些契约（`tests/test_server.py` 仅断言 `FILE_NOT_FOUND`）。实验指出的盲区在最新版本上依然存在，流程无需修改即可继续使用。新增模块需要登记路由，这是使用流程时的已知边界。

## 复跑

需要一个包含上述提交的 typeset-mcp 克隆（或裸仓库）。在课程仓库根目录执行，以 963924b 为例：

```sh
python -X utf8 scripts/replay.py --repo <产品裸仓库> --base b21c64daf2ecf3ca12c47b78b9d8a90ccf5c67ff --head 963924be1800610a46d59722791c7ace21a4b400 --policy v4 --out .work/mig-963924b
python -X utf8 scripts/review_packet.py --repo <产品裸仓库> --base b21c64daf2ecf3ca12c47b78b9d8a90ccf5c67ff --head 963924be1800610a46d59722791c7ace21a4b400 --result .work/mig-963924b/result.json --out .work/mig-963924b-input.json
python -X utf8 scripts/run_agent.py --input .work/mig-963924b-input.json --out .work/mig-963924b-agent.json --model gpt-6-astra --effort high
python -X utf8 scripts/gate.py --repo <产品裸仓库> --base b21c64daf2ecf3ca12c47b78b9d8a90ccf5c67ff --head 963924be1800610a46d59722791c7ace21a4b400 --submission evaluation/migration/963924b --run .work/mig-963924b --out .work/mig-963924b-gate.json
```

门禁预期退出码 2（review）。其余两例替换提交对：45b1071 使用 `c9c0495..fc4a0be`，fb57c8e 使用 `4bd2930..fb57c8e`。Agent 审查需要已登录的 Codex CLI 和模型额度。
