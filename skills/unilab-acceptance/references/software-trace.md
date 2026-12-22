# 软件验收记录与双语草稿

在技能目录中运行以下示例。使用 UTF-8 JSON，每次复测另存修订，保留原记录与关联编号。复制[虚构样例](../assets/example.json)时一并准备对应附件。

| 层级 | 字段与约束 |
|---|---|
| 顶层 | `project`、`stage`、`build`、`environment`、`requirements`、`cases`。阶段只取 FAT 或 SAT，需求清单非空 |
| 需求 | `id`、`source`、`text`。记录原文件版本和章节。未关联的需求保留为“未覆盖” |
| 用例 | `id`、`requirements`、`steps`、`expected`。每个用例至少关联一条现有需求，操作与前提写在 `steps` |
| 执行结果 | `status` 限未测、阻塞、未通过、通过。省略视为未测。阻塞时在 `actual` 写明原因 |
| 已执行条目 | 填可观察的 `actual`、`tester`、含时区的 ISO 8601 `time`、实测 `version` 和非空 `evidence` 数组 |

### 从 FAT 记录另建 SAT 草稿

另建一份输入，只沿用确认适用的需求和用例设计。每个用例仅复制 `id`、`requirements`、`steps` 和 `expected`，将 `status` 设为“未测”。不要带入 FAT 的 `actual`、`tester`、`time`、`version` 或 `evidence`。另核 SAT 的 `build` 和 `environment`。两者未确认时先用[空白模板](../assets/acceptance.md)标出待补信息。只改 `stage` 无法识别附件属于哪个阶段，脚本也无法从附件判断适用环境。

### 证据与生成

需求和用例编号各自唯一，以英文字母或数字开头，可含点、下划线和短横线，最长 64 字符。证据只引用获准读取的本地文件，使用相对 JSON 所在目录的路径和正斜线。以 `-` 从标准输入读取时从当前目录解析。对照原截图、日志片段或报告的页码、行号和时间，在[记录模板](../assets/acceptance.md)注明具体定位。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -X utf8 -B scripts/trace.py assets/example.json
& $py -X utf8 -B scripts/trace.py assets/example.json --lang bi
& $py -X utf8 -B scripts/trace.py assets/example.json --format csv --lang zh
& $py -X utf8 -B scripts/trace.py assets/example.json --check
```

脚本只向标准输出写草稿。默认 `--lang zh` 为中文。`--lang bi` 以中英双语呈现固定表头、状态与提示。没有确认过的译文时保留用户原文并标明待译。Markdown 包含问题追踪和空白签字表。CSV 每行对应一对需求与用例，汇总时按编号去重。

普通生成成功退出 0。`--check` 在任一需求未覆盖或任一关联用例未达到“记录齐备”时仍输出草稿并返回 1。样例中 C-02 未测，预期为 1。输入、路径或关联无效返回 2。明显的未执行状态、人员占位符、空白附件及与输入完全一致的自引或副本不能作为齐备记录。可用附件会计算 SHA-256 摘要。复核人需核实其实际内容与条目判定。
