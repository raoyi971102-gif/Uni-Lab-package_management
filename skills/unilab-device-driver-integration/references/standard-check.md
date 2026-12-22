# 如何检查两层接口

## 标准仓库中的模板

在用户指定的工作树查找同时有 `device_templates_actions.csv`、`packages/` 的标准仓库。本机候选为 `D:\DPLC\Uni-Lab\Uni-Lab-package_management`，以项目实际版本为准。若仓库带有 `.agents/skills/unilab-device-integration`，请将其作为项目专用的标准校验工具。按路径读取仓库规则，保留仓库原名。本通用技能 `unilab-device-driver-integration` 不替代项目规则。

在标准仓库根目录检查工具来源和参数后，可用以下只读命令。`python` 表示用户指定的解释器，PowerShell 中可用 `& 'D:\Software\miniforge3\envs\unilab\python.exe'`。将 `$category` 设为已确认的标准 ID。

```powershell
$tool = '.\.agents\skills\unilab-device-integration\scripts\device_standard.py'
python -B -X utf8 $tool --repo . --search '传感器'
python -B -X utf8 $tool --repo . --device-id $category --json
python -B -X utf8 $tool --repo . --validate --check-code $category
```

核对 CSV 实际表头。该版本用 `类型` 区分 action 和 property，`参数(名:类型)` 的含义随类型变化。默认值与动作返回还要查模板。`PLC节点` 描述逻辑节点，不能代替现场地址表。无搜索结果时换英文别名或查现有包，不能据此宣布应新建大类。

校验器会先检查整个 CSV，随后才检查目标大类模板与 PLC 实现。全局错误可能让后一步根本没有执行。区分既有错误和本次变更。工具不存在时直接读当前标准、模板和实际实现。不要下载别的版本冒充项目基线。

## 外部设备包的实现对比

在本技能目录运行 [compare_contract.py](../scripts/compare_contract.py)。Python 3.11 标准库，按文件和顶层类名比较源码，不导入模块，不实例化设备。可跨仓库，也可对照已审核的旧版与候选版。

```powershell
$fixture = 'references/sensor_example.py.txt'
python -B -X utf8 scripts/compare_contract.py $fixture StandardSensor $fixture CompatibleSensor
python -B -X utf8 scripts/compare_contract.py $fixture StandardSensor $fixture ChangedSensor
```

[样例源码](sensor_example.py.txt) 第一组返回 0，第二组返回 1，指出 `status` 返回类型以及 `read_history` 参数形式和默认值变化。输出只列差异种类和行号，不输出默认值。退出 2 表示输入无效或超出工具处理范围。

- 只检查类内明写的 `@action` 和 `@property` 实例声明，支持同名限定装饰器。缺失、多出、缺注解、同步与异步不同或签名变化都需复核。新增接口可兼容，差异本身不等于缺陷。
- 不导入继承链，不解析别名、自动暴露、装饰器参数、YAML 重命名和动态注册。默认值、类型按源码结构比对，相同表达式在不同上下文可能含义不同。遇到这些情况再查注册结果或隔离测试。
- 返回 0 仅证明这部分声明一致，不能证明方法实现、单位、数据质量、运行时行为或实机兼容。

## 防止模板与驱动同时漏项

若项目使用上述 CSV，给比对工具同时传入 `--standard-csv` 和 `--device-id`。它会额外用“类型 + 英文名”核对两个类各自缺了哪些接口，不校验 CSV 的参数、取值或现场映射。参数类型等细节仍须跑仓库原生校验。以下是刻意构造的反例。

```powershell
$fixture = 'references/sensor_example.py.txt'
python -B -X utf8 scripts/compare_contract.py $fixture StandardSensor $fixture CompatibleSensor --standard-csv references/sensor_standard.csv --device-id demo_monitor
```

两份声明完全相符，但 [虚构标准](sensor_standard.csv) 比它们多了一条 `property:last_seen`。两份缺项清单都应列出它，进程退出 1。对真实项目要换成项目原表，不能把样例当成生产规范。若接口来自继承或动态生成，先查实际注册结果，再决定是否修改。

## 如何转交检查结果

`DRIVER_DECLARATIONS` 只涵盖源码中可见的声明。传入标准表时，`DRIVER_DECLARATIONS_AND_CSV_NAMES` 另核对接口名称和种类。发现差异为 `REVIEW`，无差异为 `PASS`。交给业务实现前还要说明状态码、单位和转换依据。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
