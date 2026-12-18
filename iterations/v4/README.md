# v4 定向检查扩展：指南与渲染入口

v3 之后本批误阻的事后口径仍为 3/6（06 属高风险规则的设计行为；09、11 只改诊断措辞但缺少覆盖受影响入口的证据）。v4 把“受影响文件 → 定向探针”的模式扩展到 `guides.py` 与 `render.py`。

为保持已归档 v3 证据可验证（`targeted.py` 的内容哈希是其校验对象），v4 逻辑放在新模块 [scripts/targeted_v4.py](../../scripts/targeted_v4.py)；回放、证据包与门禁按 `result.json` 的 `policy` 字段分派，v3 路径逐字节不变。规则版本随 policy 自动标记为 `gate-v4`。

## 新增检查

| 改动文件 | 检查 | 通过条件 |
| --- | --- | --- |
| `src/typeset_mcp/guides.py` | 经 stdio 调用 `read_guide("no-such-guide")` | 单文本块、`ok=false`、`GUIDE_NOT_FOUND`、非空消息 |
| `src/typeset_mcp/render.py` | 经 stdio 对文本文件调用 `render_pages` | 单文本块、`ok=false`、`NOT_A_PDF`、非空消息、`pages=[]` |

v3 对 `audit.py` / `jsonio.py` 的路由与判定保持不变。回归测试扩至 11 项（`python -m unittest discover -s tests`）。

## 已完成：确定性复验

两例各完成一次 v4 复放（84 项上游测试 + 三个通用探针 + 定向检查），全部通过；定向观测随证据包送审（`input.json` 的 `tests.targeted`）：

| 变更 | 定向观测 | 记录 |
| --- | --- | --- |
| 09，未知指南的诊断措辞 | `read_guide` 返回 `GUIDE_NOT_FOUND`，消息含可用指南清单，仅措辞由 (available: …) 变为 (try one of: …) | [输入包](guides-wording/input.json) · [复放](guides-wording/run/result.json) |
| 11，不可读 PDF 的诊断措辞 | `render_pages` 对文本文件返回 `NOT_A_PDF`，`pages=[]`，仅消息前缀变化 | [输入包](render-wording/input.json) · [复放](render-wording/run/result.json) |

## 结果：Agent 复审与最终门禁

2026-12-04 晚首次尝试因额度耗尽中断（提示 “try again at Dec 5th, 2026 12:31 AM”）；额度恢复后于 12-05 执行完毕。以下命令在新目录复放两例，沿用原审查记录，无需登录。

```sh
python -X utf8 scripts/prepare.py .work/v4-subject.git --include-holdout
python -X utf8 scripts/replay.py --repo .work/v4-subject.git --base baseline --head hci-sample-09 --policy v4 --out .work/v4-live-09
python -X utf8 scripts/gate.py --repo .work/v4-subject.git --base 31f07cf961277fa33d7123c2c43691a6d5408c77 --head 1d6d20f39a39cec4e8f7cd2b5e59f9114c1a0b73 --submission iterations/v4/guides-wording --run .work/v4-live-09 --out .work/v4-gate-09.json

python -X utf8 scripts/replay.py --repo .work/v4-subject.git --base baseline --head hci-sample-11 --policy v4 --out .work/v4-live-11
python -X utf8 scripts/gate.py --repo .work/v4-subject.git --base 31f07cf961277fa33d7123c2c43691a6d5408c77 --head 64c84589f008c495e459d1a62c6853f216e54ed4 --submission iterations/v4/render-wording --run .work/v4-live-11 --out .work/v4-gate-11.json
```

两例独立 Codex CLI 会话（`gpt-6-astra`、high）均判 pass，最终门禁终局 pass，无证据异常：

| 变更 | Agent 判定 | 门禁终局 | 记录 |
| --- | --- | --- | --- |
| 09，未知指南诊断措辞 | pass：定向调用覆盖受影响分支，`GUIDE_NOT_FOUND` 与非空消息保持 | pass | [Agent](guides-wording/agent.json) · [门禁](guides-wording/gate.json) |
| 11，不可读 PDF 诊断措辞 | pass：corrupt.pdf 定向证据覆盖，`NOT_A_PDF` 与 `pages=[]` 保持 | pass | [Agent](render-wording/agent.json) · [门禁](render-wording/gate.json) |

事后口径下，v2 冻结统计的 5 例误阻（04、06、08、09、11）中 4 例已由 v3/v4 的定向证据解除，仅 06 保留为高风险规则的设计行为。本目录与 12 例冻结统计相互独立：v4 属事后迭代，冻结数字不变。

## 全批事后复验

[12 月 18 日实测结果、补采记录与离线复算](full/README.md)

对 12 个原提交重新取得全部结果，含此前已见的留出样例。使用全新目录复跑如下。第二步后所有检查和无标签输入均已生成，第三步使用已登录的 Codex CLI 重新采样，可能产生不同判定。最后一步显式标记新采样，计入定向耗时。

```sh
python -X utf8 scripts/prepare.py .work/new-v4.git --include-holdout
python -X utf8 scripts/batch_eval.py --repo .work/new-v4.git --stage tests --policy v4 --out-dir .work/new-v4
python -X utf8 scripts/batch_eval.py --repo .work/new-v4.git --stage reviews --policy v4 --out-dir .work/new-v4
python -X utf8 scripts/score_eval.py --repo .work/new-v4.git --runs .work/new-v4 --policy v4 --replication --out .work/new-v4.json
```
