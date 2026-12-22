# 用记录还原事件顺序

从本技能目录运行，只读本地 UTF-8 脱敏材料。两个命令只用 Python 3.11+ 标准库。若有重叠来源，保留原始文件、行号与本次脱敏副本的对应关系，避免把同一事件重复计为两条独立证据。

## 单份结构化文件的关联检查

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/trace_events.py references/events.jsonl
```

[单文件样例](events.jsonl) 第 1、2、4 行指向任务 t1。第 3 行出现 t2，不能据此把第 4 行的完成记录归给 t2。第 5 行沿用 m1 却出现 t2，工具提示 `same_key_different_task`，退出 1。若消息号只在单次尝试内唯一，需先核对尝试边界。

- 一次分析一个时钟来源。`.csv` 需要表头，其他文件按每行一个 JSON 对象读取。`timestamp` 或 `time` 使用 ISO 日期时间。混用带时区和不带时区的时间会拒绝。没有时区时只能比较该文件的本地时间。
- `--key` 默认 `message_id`，可改为 `request_id`、`task_id` 或 `trace_id`。可用 `--device`、`--mode`、`--match` 精确筛选顶层字段。避免在命令中传入敏感值。运行、模式和设备字段可用时分别分组。
- 先按原序识别 `time_reversed`，再查每组的 `gap_ms` 和键的归属。事件标签按 `stage / operation / outcome / kind` 取首个非空字段，无法识别则显示 OTHER。缺少关联键不强行分组。多行 CSV 的行号对应记录结束行。
- 对只有时间、操作和逻辑字段的验收记录，先按原始行定位，不要用字段名冒充消息标识。嵌套字段先按已知定义生成脱敏副本。
- 报告范围 `EVENT_CORRELATION`。退出 0 表示此文件和筛选范围未检出上述异常。退出 1 表示有无法归属、时间逆序或同键多任务，`assessment_status` 为 `REVIEW`，按 `open_items` 和 `next_action` 回查。退出 2 表示输入不适用或筛选无记录，`execution_status` 为 `ERROR`，结论为 `NOT_ASSESSED`。

## 多来源日志的 UTC 时间线

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/timeline.py view=examples/view.txt query=examples/query.jsonl
```

[界面文本](../examples/view.txt)和[服务日志](../examples/query.jsonl)应出现相同的 T1。query 第 2 行的校验异常早于 view 第 2 行的界面超时。要查明因果，还要复核错误响应是否上送及界面如何处理。

- 每个输入写成 `来源代号=文件路径`。使用不含姓名或主机名的唯一英文短名。普通文本以 ISO 日期时间和级别开头，按 `trace_id=值` 关联。JSONL 使用 `timestamp` 或 `time`、`level`、`message` 或 `msg`，可带字符串 `trace_id`。重复 JSON 键、同义字段值矛盾、同一文本行出现不同请求标识都计入 `unparsed`。
- 缺失时区且偏移已知时使用 `--offset +08:00` 或 `--offset=-05:00`。参数影响所有没有时区的记录。各来源偏移不同须先分别核实和规范化本地副本，无法确认时保留未知，不猜时区。
- 对照 `events` 中的 UTC 时间、来源、行号、级别、分类和匿名请求代号。代号只在本次运行内有效。`sources` 中的 `first_error` 按整个来源统计，可能属于其他请求。默认显示最早 100 条事件。`omitted` 大于 0 时按需提高 `--limit` 或缩小范围。
- 返回 0 表示各来源都有事件且所有非空行均可解析、级别已识别，包括存在明确错误的情况。返回 1 表示来源为空、行无法解析或级别未知。返回 2 表示参数或读取错误。此工具用 `complete_parse` 表示解析覆盖情况，没有 `assessment_status`。多行堆栈与非标准格式需回看原文。

## 解释限制

两种工具都不会根据时间间隔认定超时，也不会证明服务正常。若请求有确认却无结果，先核对日志覆盖、采样与接收代码，再判断结果未产生、被过滤、关联失败或仅缺采集记录。
