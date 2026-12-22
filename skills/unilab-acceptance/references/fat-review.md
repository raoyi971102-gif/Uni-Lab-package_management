# FAT 清单和证据复核

## 输入与命令

先选定同一轮导出的文件。若结果有 run_id 列，所选范围内必须唯一且非空，并和计划中给出的 run_id 一致。无此列时需根据导出目录、时间和版本人工核实轮次。计划表必须包含 `id` 或 `case_id` 之一，每条代表一个应核对项，不能为空或重复。若有 `mode` 或 `device` 列，整张计划须与命令范围一致。原表含其他设备、阶段或可选项时，先按已确认的范围取独立工作副本，并记录筛选条件和排除依据。

结果表要求 `mode,device,case_id`，另有以下两种格式。使用带表头的 UTF-8 CSV。

- 明细表 `fat_cases.csv` 需要 `outcome,evidence`。适用于单一证据类型。只拿到该表时不能据此推断其余部分已经通过。
- 综合表 `acceptance_matrix.csv` 需要 `site_outcome,interface_outcome,overall_outcome,site_evidence,interface_evidence`。同时有明细和综合时，按原始范围复核综合结论，交叉检查两者差异。优先查 `remaining` 和 `deferred_scope`。

从本技能目录运行。以下 [演示计划](plan.csv) 和 [演示结果](acceptance_matrix.csv) 完全虚构，只用于校验工具。

```powershell
& 'D:\Software\miniforge3\envs\unilab\python.exe' -B -X utf8 scripts/review_fat.py references/plan.csv references/acceptance_matrix.csv --mode SIMULATION --device room_A
```

| 编号 | 预期输出 | 理由 |
|---|---|---|
| N-01 | RECORDED_PASS | 记录中有接口通过标记和证据引用，仍要审核引用内容 |
| N-02 | REVIEW | 报告标通过，但有遗留范围 |
| N-03 | BLOCKED | 依赖条件缺失 |
| N-04 | MISSING | 其他实例同编号记录不适用于 room_A |

工具保留状态差别，明确失败优先。多条记录出现同一键需要拆轮次。单个分项为 `NOT_APPLICABLE` 时，只核对其他分项并单列豁免。只读非空引用，不访问引用文件。`ignored_other_scope` 表示其他范围的记录数，`out_of_plan` 为本范围额外编号。退出 0 表示计划内每项的记录级状态为 `RECORDED_PASS` 且无计划外项，1 有待处理项，2 输入无效。示例预期为 1。

## 复验条目示范

“条目 N-02，模拟环境，room_A。现有记录只覆盖冷却为零的场景。请业务负责人确认冷却窗口内发生恢复和再报警时的期望，开发方补充对应的离线断言、运行版本及逐步通知记录。两种配置分别达到书面预期后，关闭本条软件范围。真实消息送达仍需单独的证据。”

计数按去重后的应核对条目及本轮范围统计，列出未执行和延后项。若同一条目有多个强制条件，只有已确认全部成立才算该条满足。不得将未执行从分母静默剔除。

## 如何转交检查结果

范围 `FAT_RECORDS/模式`。明确失败为 `FAIL`，缺项、跳过、未跑或中断为 `BLOCKED`。其他遗留项、`exemptions_to_check` 中待核的豁免或缺少可比对的运行编号会提示 `REVIEW`。即使各项为 `RECORDED_PASS` 且退出 0，仍须查阅来源和豁免依据。`PASS` 只说明本轮记录一致，不授予签字或放行权限。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
