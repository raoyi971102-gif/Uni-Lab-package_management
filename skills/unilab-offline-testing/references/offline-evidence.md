# 复核离线 JUnit 证据

在目标仓库确认测试代码、离线替身、断言和适用版本后，将需求映射到**同一次运行**的 JUnit XML。工具只读取两个本地 UTF-8 文件，不运行被测项目，不提交请求。它无法凭 XML 确定运行环境、版本、断言质量或硬件状态。报告中另行注明这些依据。

## 运行内置样例

从本 Skill 目录执行。其他电脑可用本地 Python 3.11+ 替换解释器。

```powershell
& 'D:\miniforge3\envs\szlab-unilab\python.exe' -B -X utf8 scripts/review_junit.py references/requirements.json references/results.xml
$LASTEXITCODE
```

[样例映射](requirements.json) 与 [虚构的报告](results.xml) 仅测试工具行为。N-01 对应“连续报警只记一次”，预期 PASS。N-02 对应“恢复后再次报警应新增记录”，用例被跳过，预期 BLOCKED，进程退出 1。不要把这些虚构数据写进项目验收记录。

## 核对实际项目

1. 从用户要验的需求清单出发，**测试未运行的需求也要保留**。每个需求 ID 映射到非空的测试标识数组，每个标识取 XML 的 `classname::name` 原文，包括参数化后缀。缺少 classname 时用 `::name`。一条需求的多个用例全部必需。没有合适用例时，在汇总表另列“未覆盖”，不要借用名称相近的测试。
2. 用实际的映射路径和报告路径替换命令的两个参数。只传入脱敏的标识，避免测试名或参数化 ID 暴露账号、令牌和内网地址。程序输出映射中的标识、用例结果、未映射用例数及两份文件的 SHA-256，不回显失败堆栈或测试日志。
3. 检查 `requirements` 各项。测试失败或报错优先判 FAIL。缺失 MISSING、跳过 SKIPPED、同名重复 DUPLICATE、未识别结果 UNKNOWN 均会阻止通过。重复记录中如有明确失败，需求仍判 FAIL。不要挑选最后一次成功记录覆盖前次失败。
4. 退出 0 仅表示映射范围内的用例全部通过。退出 1 表示至少一条需求失败或阻塞。退出 2 表示参数或输入有误，包括映射重复、XML 无效、套件计数与明细冲突、套件级异常等，应复核源报告。工具支持常见 pytest JUnit 格式，不接受 DTD 或自定义实体。
5. `unmapped_outcomes` 分项统计未映射用例的 PASS、FAIL、SKIPPED、UNKNOWN，零计数省略。这些用例不改变已映射需求的退出码。即使退出 0，也要结合原始测试进程退出码、未映射失败、实际运行范围及未覆盖需求再给出结论。若原测试进程异常中断，注明证据不完整。仿真记录不能证明真实送达、真机通过或现场验收完成。

## 如何转交检查结果

范围 `MAPPED_JUNIT`。映射内明确失败优先报 `FAIL`，缺失、跳过等报 `BLOCKED`。映射内全通过而映射外存在失败、跳过或未知结果时，退出码保留 0，结论为 `REVIEW`。`open_items` 中的 `unmapped_fail` 对应 `unmapped_outcomes.FAIL`。`PASS` 不替代对完整需求清单、进程状态和断言质量的核查。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
