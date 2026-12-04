# 二次采样稳定性抽查（探索性）

## 目的与方法

正式评测对每例只保存一次模型回答，报告已声明“模型单次采样”限制外推。本抽查从 12 例中取 01、05、09、10 四例——覆盖三类终局（干净通过、确定性阻断、因证据缺口进入待复核）——用**同一份归档输入包**（`input_sha256` 与首次完全一致）、同一模型设定（`gpt-6-astra`、high、独立临时只读会话）各再采一次。执行时间为 2026-12-05。

## 结果

| 样例 | 冻结首次判定 | 二次判定 | 一致 |
| --- | --- | --- | --- |
| 01 | pass | pass | 是 |
| 05 | block | block | 是 |
| 09 | review | review | 是 |
| 10 | review | review | 是 |

4/4 决定一致，输入指纹逐一相同。两次采样的理由与 findings 在措辞和细节上不同：01 的二次采样附了一条 info 级的目录输入覆盖缺口说明，仍判 pass；05 的二次采样同样定位到 `ENCODING_NOT_UTF8` 退化为 `FILE_NOT_FOUND`；09、10 的二次采样均以缺少受影响接口的直接证据为由请求复核——该缺口正是[门禁 v4](../../iterations/v4/README.md) 定向探针后来补上的证据类型（09 在 v4 输入包下已另获 pass 终局）。

每例两次、共四例，仅作探索性参考，不并入冻结统计，不改变任何冻结数字。

## 复跑

```sh
python -X utf8 scripts/run_agent.py --input evaluation/runs/01/input.json --out evaluation/stability/01/agent.json --model gpt-6-astra --effort high
```

05、09、10 同理替换编号。输出路径已存在时脚本会拒绝覆盖，需先移除旧文件。
