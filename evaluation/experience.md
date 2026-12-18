# 开发者看到的审查结果

面向准备合并变更的维护者。以下逐项对照基线 unittest 结尾和归档门禁结果，属于 Nielsen 启发式评估。没有开展独立用户研究，不能据此声称节省了多少人工时间。

在根目录运行 `python -X utf8 scripts/review_status.py` 查看六份记录。它只读取归档，合并判定由 gate.py 给出。下文摘录其输出，提交号缩写可在对应 JSON 查全。

## H1 让系统状态可见

开发样例 05 的[原测试日志](../submissions/dev05/run/baseline.log)结尾为 OK，开发者看不出错误码已经改变；查看[分项门禁](../submissions/dev05/gate.json)可以分清失败发生在测试、探针还是审查阶段。

```text
05  BLOCK  31f07cf9 -> c8a457ba
原测试 pass | 探针 block | Agent block
```

## H5 防止把证据缺失误当成成功

旧流程只传递测试退出码。保持 01 的版本和测试结果不变，移去回答，修改后的 CI 会以 2 退出。补齐该提交的审查回答后才返回 0。[缺件记录](../evidence/iteration/missing-review.json) · [补齐记录](../submissions/dev01/gate.json)

```text
01-missing  REVIEW  31f07cf9 -> da2997ce
原测试 pass | 探针 pass | Agent 缺失
证据缺失或不一致，暂停放行。请补齐当前提交的 agent.json 后重跑门禁。

01  PASS  31f07cf9 -> da2997ce
原测试 pass | 探针 pass | Agent pass
```

高风险文件还要核对人工记录。06 的 [review](../submissions/dev06/gate.json) 与 [pass](../submissions/dev06/approved.json) 对应同一 head 2cf1bb7f。维护者明确认可可选空对象，人工复核单列，首次自动决定仍是 review。人工批准无法覆盖硬失败。

## H9 帮助识别、诊断和修复错误

基线缺少实际响应的对照，排查者需自行猜测入口。05 的[原探针](../submissions/dev05/run/probe.log)和[审查意见](../submissions/dev05/agent.json)现在可对照查看。先读预期与实收，再定位到代码行，按给出的动作复测。

```text
encoding  预期 ENCODING_NOT_UTF8，实收 FILE_NOT_FOUND
src/typeset_mcp/mdlint.py:118  high  恢复编码错误的领域码并重跑 encoding 探针。
```

## 从行内评论到回归检查

印伟辰在 [F04 评审](functional/annotations/F04/commented_change.diff)中指出英寸尺寸偏小，并建议用五种物理单位交叉验证。原始批注通过 head、文件、侧别、行号及文字生成标识。[处理记录](functional/annotations/F04/comment_responses.json)由 Codex 自动复验生成，不代表新增的人工签字。

| 原评论 | 处理动作 | 复验结果 |
|---|---|---|
| P1 · F04-93ad9291a31fab91 · imageinfo.py 第 74 行 | 保留 F04 阻断，核对同基线 F07 | 1in 从 F04 的 1×1 到 F07 的 96×96 CSS px |
| P2 · F04-ebc8aed3240d3230 · test_imageinfo.py 第 55 行 | 新增五组双轴等价测试，保留负对照 | F04 仅英寸失败，F07 五项全部通过 |

[实测十条回执](functional/svg-units.json) · [新增回归测试](../tests/test_followup.py)。两条 addressed 描述课程评测中的处理范围，F07 是已有的历史实现，未修改 F04，也未向产品提交新补丁。其余 24 条保持 open，1 条为说明。行内意见和模型 findings 属于不同记录，均不自动替代合并决定。

```sh
python -X utf8 scripts/check_svg_units.py
python -X utf8 scripts/review_comments.py --out .work/comments.json
```
