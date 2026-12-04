# 针对误阻的两项改进

v2 的开发样例 08 因缺少受影响接口的实际响应进入人工复核；04 在 Agent 判定兼容后，因改动共享序列化文件进入复核。v3 分别为这两个决定补充证据。复验使用原来的两个开发提交和两个独立构造的新负例。12 例的[冻结评测](../../evaluation/report.md)继续使用 v2；把 v3 叠回该批 12 例的事后误阻估计也记录在主报告。

## 决策依据

- 改动 `src/typeset_mcp/audit.py` 时，检查器通过 MCP stdio 对缺失的本地 PDF 分别调用 `inspect_document` 和 `audit_document`。两者共享打开 PDF 的代码。检查协议错误标志、单一文本块、JSON 中布尔值 `ok=false`、`FILE_NOT_FOUND` 和非空诊断。原始返回随 diff 一起送给 Agent，诊断措辞可变。
- 改动 `src/typeset_mcp/jsonio.py` 时，用基线与目标两个版本的真实 `json_text` 序列化同一组成功、领域错误和渲染错误响应。解码后逐份与期望数据比较，包括嵌套字段、数组、Unicode、布尔和数值类型。观测到内容变化即阻断。只有变更限于这一个文件、全部对照通过，且模块的语法树在归一化直接返回的 `json.dumps(..., separators=...)` 中逗号和冒号两侧的 JSON 空白后完全一致，才解除该文件触发的强制人工复核。其他实现改动仍按高风险处理，Agent 本身仍可要求复核。
- 最终门禁从日志和 Git 对象重新计算定向结果，核对探针版本、base/head、已审输入指纹与本次复跑。定向证据缺失或过期会暂停放行。已证实的确定性回归可直接阻断，两个负例因此无需额外模型调用。

## 证据与复跑

| 变更 | 检查的关键观测 | 原始记录 |
| --- | --- | --- |
| 04，在 JSON 冒号后增加空格 | 三组响应均保持解码后的字段、类型和值 | [前后序列化输出](../../submissions/dev04/run/targeted.log) · [最终门禁](../../submissions/dev04/gate.json) |
| 08，仅改写缺失 PDF 诊断 | 两个受影响工具都返回 `FILE_NOT_FOUND` | [客户端响应](../../submissions/dev08/run/targeted.log) · [最终门禁](../../submissions/dev08/gate.json) |
| 新负例，缺失 PDF 改报 `INVALID_PDF` | 两个工具均暴露错误的机器码 | [客户端响应](inspect-code/run/targeted.log) · [阻断记录](inspect-code/gate.json) |
| 新负例，错误详情的空对象改成空数组 | 领域错误响应的 `details` 类型改变 | [前后序列化输出](serializer-shape/run/targeted.log) · [阻断记录](serializer-shape/gate.json) |

以下命令在课程仓库根目录运行。第一条创建新的本地实验仓库，内含 04、08 与两个新负例。

```sh
python iterations/v3/prepare_controls.py .work/v3-reproduction.git
python scripts/replay.py --repo .work/v3-reproduction.git --base baseline --head hci-sample-08 --out .work/v3-pass
python scripts/gate.py --require-v3 --repo .work/v3-reproduction.git --base 31f07cf961277fa33d7123c2c43691a6d5408c77 --head 725263dad270c5f25bdc7696f5c487fb4c421269 --submission submissions/dev08 --run .work/v3-pass --out .work/v3-pass/final.json
python scripts/replay.py --repo .work/v3-reproduction.git --base baseline --head serializer-shape --out .work/v3-block
```

负例回放预期退出码为 1。查看 `targeted.log` 可区分哪一类响应发生变化。历史批量评测命令显式使用 v2；正常的课程 CI 使用 v3。

四个变更各自通过了全部 84 项上游测试及原有三个通用探针。新增检查拦住两个负例；04 和 08 均获得新的独立 Agent 通过判断，并在 GitHub 托管环境再次通过门禁。[04 的 CI 运行](https://github.com/lhh010/hci-agent-review/actions/runs/46815894614) · [04 的归档结论](hosted-04.json) · [08 的 CI 运行](https://github.com/lhh010/hci-agent-review/actions/runs/46815915416) · [08 的归档结论](hosted-08.json)
