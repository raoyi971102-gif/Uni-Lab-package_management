# 点表检查与版本差异

在本技能目录运行，仅需 Python 3.11 标准库。工具读取本地 CSV 或 TSV，向标准输出写 JSON，不连接设备。对外转发前检查输出中的变量名和逻辑 ID。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/inspect_points.py references/previous.csv --mapping references/bindings.csv
& $py -B -X utf8 scripts/inspect_points.py references/current.csv --before references/previous.csv --mapping references/bindings.csv
```

[旧表](previous.csv) 与 [映射](bindings.csv) 相符，返回 0。[新表](current.csv) 温度的类型和倍率变化、在线字段消失、增加信号强度，返回 1。不能由信号强度推断在线，温度单位也不能只改标签。先查厂商对原始值的约定和受影响的显示、统计、阈值，再提出兼容方案。

## 数据要求

- 表头在首行。支持带 BOM 的 UTF-16、UTF-8 和常见 GB18030 文件，逗号或制表符分隔。识别 `变量名/数据类型` 或 `Name/DataType`，可选 `EnglishName`、`NodeId/node_id`、`NodeType`、`软元件地址`、`单位`、`读写` 等。忽略空行，允许一个尾部空列。同一字段出现两种表头时先厘清含义。
- 每次只传入同一站点/命名空间的清单。名称是本次版本比较的键，脚本不合并不同站。条目编号和地址保留为文本。`--before` 和 `--mapping` 都可省。版本差异列出前后源行与变化列，行号是 CSV 记录结束的物理行。报告含输入哈希。
- 映射 CSV 必填 `logical_id,variable,data_type`，可选 `node_id,unit,access,address,symbol`。address 对照源地址，symbol 对照英文名。相同地址会列入复核，需先确认是否属于同一区域。映射表中的其他列列入 unchecked_columns，防止误拼表头造成漏检。每个逻辑 ID 只能出现一次。可选列留空表示该项未检查。脚本只认列出的字段，不检查控制器范围、语义、端序、地址基准和运行时行为。
- 退出 0 表示已检查的字段未发现差异，退出 1 表示需要复核或存在版本变化，退出 2 表示输入不合要求。数组、结构体和未知类型进入复核清单。字段类型采用原样比较，`INT` 与 `INT16` 即使在特定平台等价，也需要可引用的类型约定。

## 映射结论写法

| 逻辑字段 | 范围及源行 | 原因 | 影响与下一步 |
|---|---|---|---|
| room_a.temperature | 新旧表第 2 行 | REAL / °C 变为 INT / 0.1°C | 确认比例约定，核对旧数据和新读数是否同单位 |
| room_a.online | 旧表第 3 行 | 新表缺项 | 查变更单，未确认前保留未知 |
| 待分配 | 新表第 3 行 | 新增信号强度 | 评估是否有消费方，不自动替代在线字段 |

对于 OPC UA，核对命名空间 URI 和标识符类型，不把裸索引当作跨环境的稳定身份。对于 Modbus，另查站号、区域、起始编号口径、宽度、字节序与有符号约定。寄存器表无对应列时人工对照，不猜换算。

## 如何转交检查结果

范围 `POINT_TABLE`。后缀 `_DIFF` 表示比较两版，`_BINDINGS` 表示核对映射。变更或歧义为 `REVIEW`，核对范围内无差异为 `PASS`。只有明确传入映射且覆盖目标字段，才可据此说明该字段的静态对应关系。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
