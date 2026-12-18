# 固定评测配置

质量规则、探针、门禁、样例 SHA 和初始标签采用课程提交 `7ffb481391a0e9bf05b07b69cf509740e19b4b03`。模型运行采用 Codex CLI 0.172.0、`gpt-6-astra`、high。每份输入从空临时目录开启独立会话，关闭 shell、应用和搜索。输入仅含目标变更、约定和本次测试证据。12 个提交各运行一次，基础设施异常保留并允许复跑；保存首个成功的模型回答。规则冻结后才展开留出样例。

同一提交的两组共用一次完整的上游测试。改进组额外运行探针、Agent 和最终门禁。主指标按首次自动合并决定计算，待复核计入拦截侧。人工决定另列。耗时比较使用同机串行运行；基线为 unittest 耗时，改进组为该耗时加探针、组装输入、Agent 和最终门禁耗时。安装时间单列。每例从文件持久化后继续。模型配额耗尽即保存断点。

初标已在提交 `2c10ddc` 备案。独立人工复核使用仅含约定与 diff 的盲包；记录实际复核人和时间。正式与探索性结果应按实际复核时间区分。留出结果不得用于修改本轮配置。

## 从干净目录复验

以下命令在课程仓库根目录运行。自备已登录的 Codex CLI 后，第三条命令会使用模型额度。中断后重复同一阶段命令会从已保存的证据继续。

```sh
python -X utf8 scripts/prepare.py .work/replica.git --include-holdout
python -X utf8 scripts/batch_eval.py --repo .work/replica.git --stage tests --out-dir .work/replica-runs
python -X utf8 scripts/batch_eval.py --repo .work/replica.git --stage reviews --out-dir .work/replica-runs
python -X utf8 scripts/score_eval.py --replication --runs .work/replica-runs --out .work/replica-score.json
```
