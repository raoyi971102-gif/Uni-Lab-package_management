# 用记录还原事件顺序

从当前技能目录运行 Python 3.11 标准库脚本。输入已有的脱敏本地 JSONL 或 CSV，不访问日志里出现的地址或账户。

```powershell
& 'D:\miniforge3\envs\szlab-unilab\python.exe' -B -X utf8 scripts/trace_events.py references/events.jsonl
```

[虚构样例](events.jsonl) 第 1、2、4 行均指向任务 t1。第 3 行已出现 t2，不能因此将第 4 行的完成记录归给它。第 5 行沿用了 m1 却出现 t2，工具应提示 `same_key_different_task`，退出 1。若消息号本来就只在单次尝试内唯一，需先找尝试边界；这个提示本身不能证明串单。

## 输入

- 一次分析一份、一个时钟来源。UTF-8。`.csv` 需要表头，其他扩展名按每行一个 JSON 对象读取。时间列 `timestamp` 或 `time` 使用 ISO 日期时间，建议带时区。混用有时区与无时区时间会拒绝。无时区只可按该文件的本地时间比较。
- `--key` 默认 `message_id`，可改为 `request_id`、`task_id`、`trace_id`。可选 `--device`、`--mode`、`--match` 按顶层字段精确筛选。不要将敏感值放入命令行。不同运行、模式和设备在字段可用时分组。跨文件的 group 编号没有对应关系。
- `stage / operation / outcome / kind` 按先后取一个已知事件名称，未识别的显示 OTHER。仅输出序号、文件行号、通用事件类型和同组相邻时间差。缺少关联键的记录不强行拼到一个组。多行 CSV 的行号为记录结束行。
- 堆栈 `protocol_results.csv` 可用 message_id。验收包 `timeline.jsonl` 可能只有时间、操作和逻辑字段，没有任务关联键，此时仅按原始行定位。嵌套字段需先从可信字段生成脱敏副本，保留原始行号对照。不要用逻辑字段名冒充消息标识。

退出 0 表示分组过程没有报告上述异常。退出 1 表示有无法归属、时间倒退或同键多任务。退出 2 表示输入不适用或筛选无记录。间隔长不等于超时，需对照配置、队列和时钟。请求有确认、没有结果时，先核对日志范围及接收代码，再判断是结果未产生、被过滤，还是仅仅没有采集到。

## 如何转交检查结果

范围 `EVENT_CORRELATION`。无法分组、时间逆序或同键多任务会给出 `REVIEW`。`PASS` 仅说明在该文件和筛选范围内未发现上述异常。若问题仍在，记录最后正常点、首个异常点及两者间缺失的证据，不要据此关闭故障。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
