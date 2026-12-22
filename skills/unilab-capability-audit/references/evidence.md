# 设备地图与证据核对

在技能目录内运行。使用 Python 3.11 标准库和 UTF-8 CSV，支持带 BOM 的表格。示例均为虚构资料。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/audit_catalog.py references/catalog.csv
& $py -B -X utf8 scripts/audit_catalog.py references/catalog.csv --evidence references/evidence.csv --scope HARDWARE --capability status
```

## 两种用途

1. **登记表初筛。** [样表](catalog.csv) 的必需列为厂商、型号、注册ID。可直接读取设备地图的“已验证设备清单”或“兼容型号依据明细”。缺失的 UniLabOS版本、设备软件或固件版本会单列，兼容明细本来就可能没有这两列。仅登记为 `INVENTORY_ONLY`，不据此修改已有标签。`INCOMPLETE_IDENTITY` 表示身份不全。`shared_registry` 表示多型号共用 ID，`repeated_identity` 表示多行共用同一组三元值，检查版本、选件和重复来源后再决定是否合并。
2. **核实一项主张。** 先阅读原始材料，为每条可追溯结论建立一行[独立复核表](evidence.csv)。必填列以样表为准。source 填脱敏记录及页、行或用例号。scope 从 DOCUMENT、CODE、SIMULATION、HARDWARE、DELIVERY 中选一项。verdict 取 SUPPORT、CONTRADICT、UNCLEAR。厂商、型号、注册 ID、版本、能力和范围均按去掉首尾空白后的精确值匹配，保留大小写和型号后缀。已知选件、不同硬件批次、不同部署必须在比对前分表；工具不会辨别表外差异。仅有“待补”时不要编造版本。

第二条命令按原表顺序得到以下结果，退出 1。

| 型号 | 结果 | 解释 |
|---|---|---|
| M10 | SUPPORT_RECORDED | 账上存在匹配支持记录，还要查阅原始资料 |
| M10-Pro | NO_MATCH | 仿真记录不能回答真机问题 |
| M12 | UNKNOWN_VERSION | 固件版本待补 |
| M15 | CONFLICT | 同范围支持和反证并存 |
| M16 | OTHER_VERSION | 目标 3.0，只有 2.9 的记录 |

仅有反证时返回 COUNTEREVIDENCE，存在未定证据且没有反证时返回 REVIEW。输出为源记录结束行号及匹配行号，不含证据正文。ledger_outside_identity_or_scope 统计在本次身份、能力或范围外的复核行。版本差异另判。

退出 0 表示所选表内检查未发现字段或匹配异常，1 表示有待核项，2 表示参数、表结构或复核字段无效。零退出码也不代表已核验证据真伪。统计总量时按稳定厂商与型号键去重，另报一对多、一对空和待判项。不要把各范围的数量直接相加。

## 如何转交检查结果

仅登记表时范围为 `CATALOG`，即使退出 0 也为 `NOT_ASSESSED`，未核实任何具体能力。指定证据后范围为 `EVIDENCE_LEDGER/类别`。无相应支持且有明确反证为 `FAIL`，缺少身份、版本或对应记录为 `BLOCKED`。冲突、共享注册和待定项需 `REVIEW`。`PASS` 只表示复核表内有匹配的支持记录，按型号逐项查阅原文后才能引用。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
