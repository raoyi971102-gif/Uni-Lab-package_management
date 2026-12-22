# 核对同一次 JUnit 运行

在本技能目录运行。两个入口均使用 Python 3.11+ 标准库，读取本地 UTF-8 文件。保留整个 `scripts/` 目录，两者共用 [check_junit.py](../scripts/check_junit.py) 的执行属性检查。工具不运行被测项目，不访问外部服务。用例标识与路径要先脱敏，保留本地的证据对应关系。

核对工作树、运行编号、命令、报告时间、环境和断言。同一版本的两次运行仍需分开记录。示例均为虚构输入，仅用来核验工具行为。

## 逐条需求评审

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/review_junit.py references/requirements.json references/results.xml
```

- [需求映射](requirements.json) 是需求编号到非空用例 ID 数组的 JSON 对象。保留完整的 `classname::name` 和参数化后缀，缺少 classname 时写 `::name`。同一需求下全部用例都必需。没有匹配用例的需求留在总表并注明“未覆盖”，不要借用名称相近的测试。
- [报告样例](results.xml) 中 N-01 通过，N-02 用例被跳过而阻塞。预期退出 1，`assessment_status` 为 `BLOCKED`。结果含两份输入的 SHA-256、需求对应的每项用例、未映射用例数量及分项统计，不回显失败堆栈。
- `requirements` 内明确失败优先判 `FAIL`。缺失、跳过、重复、未识别结果阻止通过。重复记录含失败仍判失败。若映射内全通过，但 `unmapped_outcomes` 含失败、跳过或未知用例，`assessment_status` 为 `REVIEW`，查看 `open_items`，例如 `unmapped_fail`。
- 范围为 `MAPPED_JUNIT`。退出 0 只说明映射内全部通过。1 表示至少一项需求失败或阻塞。2 表示参数、输入或套件级证据无效，`execution_status` 为 `ERROR`，结论为 `NOT_ASSESSED`。按 `next_action` 回查原生报告。切勿仅凭退出 0 判断整轮回归通过。

## 整轮与必测清单

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -B -X utf8 scripts/check_junit.py examples/pass.xml --required examples/required.txt --exit-code 0
& $py -B -X utf8 scripts/check_junit.py examples/missed.xml --required examples/required.txt --exit-code 0
```

- [必测清单](../examples/required.txt) 每行一个精确的 `classname::name`，此入口缺少 classname 时只写 `name`。空行与 `#` 开头的注释跳过。清单不可为空或有重复项。`--exit-code` 填最初测试运行器的实际退出码，示例值仅对应样例。
- [完整样例](../examples/pass.xml) 有 2 条通过，返回 0。[漏测样例](../examples/missed.xml) 有 1 条跳过和 1 条缺失，即使原测试命令退出 0，检查仍返回 1。
- 返回 0 表示 `ok=true`。返回 1 时核对 `issues`、`counts`、`required` 和 `runner_exit`。重复 ID、未收集的必测项、整轮有非通过项、套件数量与明细矛盾、报告空跑、进程失败或未知执行标记都会阻止通过。返回 2 表示文件或参数不适用。此工具没有 `assessment_status` 字段。

## 两个入口的差异

仅支持 `testsuite`、`testsuites` 组织的 JUnit XML，不接受 DTD 或实体声明。遇到明确失败、跳过或未执行的标记，如 `outcome="failed"`、`executed="false"`、`disabled="true"`，两种检查都不会将该用例计为通过。映射工具会尽量分为 `FAIL`、`SKIPPED` 或 `UNKNOWN`，整轮工具遇到非标准属性可能显示 `unknown`，需要复核原生报告。套件级异常或计数矛盾可能分别表现为映射工具退出 2、整轮工具退出 1。

如果需求只映射用例 A，A 通过而未映射的 B 失败，映射结果可以是 `REVIEW`、退出 0，同时整轮结果为 `ok=false`、退出 1。交付时同时报告这两条证据并保留 B 的失败记录。
