# UniLab 工程 Skills

本目录集中维护 10 个可跨项目使用的 Skill 和配套回归测试。各 Skill 可以单独阅读或使用。将源码放入 `skills/` 不会自动安装这些技能，下面的离线示例也无需安装 Skill。

另有一套独立维护的 [UniLab 软件开发与协作技能库](../unilab-skills/README.md)，含 15 个技能，涵盖多对话交接、Git、页面回归和验收文档。演练和测试请从 `unilab-skills/` 目录运行。两套库都含 `unilab-protocol-review`。本目录的 [厂商协议评审](unilab-protocol-review/SKILL.md) 用于核实厂商能力，另一套的 [软件接口契约审查](../unilab-skills/skills/unilab-protocol-review/SKILL.md) 用于比对发送方和接收方的字段约定。使用时请按路径区分。

**修改本仓库的设备标准时**，先查[仓库专用的设备接入规范](../.agents/skills/unilab-device-integration/SKILL.md)及 [device_templates_actions.csv](../device_templates_actions.csv)。要把某个型号接到现有标准、比较不同仓库的驱动或检查外部设备包时，再参考下表的第 3 项。

## 按要交付的结果选择

| 编号 | Skill | 适用任务 |
| --- | --- | --- |
| 01 | [厂商协议评审](unilab-protocol-review/SKILL.md) | 对照需求查 API、SDK 和厂商答疑，列明接口缺口及补证条件。 |
| 02 | [业务逻辑实现](unilab-business-implementation/SKILL.md) | 基于已有设备能力实现告警去重、任务状态或前后端展示规则。 |
| 03 | [设备驱动接入](unilab-device-driver-integration/SKILL.md) | 新增或修复驱动，核对模板签名、厂商返回码映射、注册与配置。 |
| 04 | [PLC 点表映射](unilab-plc-mapping/SKILL.md) | 比较两版点表，定位地址、类型、单位和逻辑字段的变化。 |
| 05 | [软件离线测试与回归](unilab-offline-testing/SKILL.md) | 设计隔离用例，复核 JUnit 的覆盖、失败、跳过和未映射结果。 |
| 06 | [FAT 验收评审](unilab-fat-review/SKILL.md) | 按合同核对工厂验收范围、见证记录、遗留问题和复验条件。 |
| 07 | [工站架构设计](unilab-station-design/SKILL.md) | 评估技术方案、划分系统职责、审查上线前的部署图和订阅关系。 |
| 08 | [异常诊断](unilab-troubleshooting/SKILL.md) | 追查已发生的故障，用日志、配置和版本变化定位异常环节。 |
| 09 | [设备能力审查](unilab-capability-audit/SKILL.md) | 核对具体型号、版本和历史证据，区分仿真、真机验证和交付记录。 |
| 10 | [工程交付与交接](unilab-delivery/SKILL.md) | 按接手角色整理材料，核对文件清单、内容差异和已知限制。 |

### 一项任务涉及多个 Skill 时

- **按新点表更新驱动并回归**。先用 04 标出变化及待确认项，再用 03 修改已确认的映射，最后用 05 验证兼容性。仅要求比较点表时，到 04 即可。
- **告警突然收不到**。先用 08 查明异常出在哪一层。需要修复时，厂商返回码转换归 03，通知规则归 02。已经明确要求修改驱动映射时，可以直接从 03 开始。
- **供应商交了 JUnit，要求整理合同整改项和交接说明**。用 06 确定合同必测项，按需用 05 查软件证据，再由 10 整理结论。保留需求编号、实例、版本、运行批次及未决项，不把不同批次的记录拼成一次通过。

## 不安装即可试跑

每个技能的 `SKILL.md` 是入口，`references/` 提供样例和用法，`scripts/` 放离线检查工具，`agents/openai.yaml` 保存界面名称和示例提示。单项文档里的相对路径通常以对应技能目录为起点。

以下 PowerShell 示例从**仓库根目录**运行。请让 `python` 指向 Python 3.11 环境。10 个辅助工具只用标准库。选型检查另需 PyYAML。

```powershell
Set-Location -LiteralPath .\skills
$demo = '.\unilab-business-implementation'
python -B -X utf8 "$demo\scripts\check_trace.py" "$demo\references\N-01.expected.json" "$demo\references\N-01.actual.json"
```

正常情况下，[示例中的五步告警记录](unilab-business-implementation/references/trace-check.md)会得到 `MATCH`，评审范围为 `RECORDED_STEPS`。这只说明两份虚构记录相符，不能据此认定真实通知已送达。

### 读懂工具输出

先看 `execution_status` 判断工具是否执行完成，再结合 `evidence_scope` 解读 `assessment_status`。`PASS` 仅在指定范围内成立。`FAIL` 表示检查发现不符，`BLOCKED` 表示缺少必要证据或条件，`REVIEW` 表示需要复核，`NOT_ASSESSED` 表示尚未作出评审。根据 `open_items` 回查明细，参考 `next_action` 决定下一步。

退出码 0 仍可能有未决项，部分反例预期退出 1。退出 2 时先检查参数和输入。交付工具 `--prepare` 成功时只输出 SHA-256 清单，使用 `--manifest` 核对副本后再读检查报告。

## 维护与回归

继续在 `skills/` 目录运行以下命令。

```powershell
python -B -X utf8 tests/test_reports.py
python -B -X utf8 tests/check_routing.py
```

[报告测试](tests/test_reports.py)用内置样例检查 10 个脚本的结果和异常处理。[选型检查](tests/check_routing.py)默认核对目录、名称、界面提示和[题库](tests/routing.jsonl)。`catalog: OK`、`selection: NOT_RUN` 表示静态检查完成，尚未评估模型选择。

修改名称或触发描述后，可以做一次盲测。将 `--prompts` 输出单独交给评估者，不提供答案。只看名称时另加 `--names-only`。将返回的 JSON 对象保存到仓库外，再按实际路径评分。

```powershell
python -B -X utf8 tests/check_routing.py --prompts
python -B -X utf8 tests/check_routing.py --prompts --names-only
python -B -X utf8 tests/check_routing.py --grade "$env:TEMP\unilab-responses.json"
```

评分分别统计首选命中和完整协作顺序命中。盲测用于发现描述歧义，实际自动触发仍取决于使用环境。

新增或改名时，同步检查目录名、`SKILL.md` 的 `name`、`agents/openai.yaml` 的 `default_prompt`、跨技能引用、本表及两项测试。保留 `tests/` 与 10 个技能目录的同级关系。只提交合成或脱敏样例，生产日志、凭据和客户原始材料留在仓库外。
