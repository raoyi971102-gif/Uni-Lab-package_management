# UniLab 技能目录

本目录统一维护 **22 个技能、25 个 Python 工具**。按交付目标选一个入口，需要多步成果时再组合。离线回归、故障诊断和验收各有两种工具。放入本目录不会自动安装。

使用下方的 `list` 命令或演练首页时，也能按 `unilab-debug`、`unilab-test`、`unilab-fat-review` 这三个旧名或脚本文件名搜索。旧名只用于检索，实际调用请用当前名称。

[25 个原入口的去向和对比](docs/MIGRATION.md) · [工作流程示例](docs/WORKFLOWS.md) · [维护与验证](docs/MAINTENANCE.md) · [脚本与演练清单](catalog.json)

## 容易混淆的选择

| 你要回答的问题 | 入口 |
|---|---|
| 厂家的 SDK 能否满足需求？ | [厂商协议评审](unilab-protocol-review/SKILL.md) |
| 新服务的响应能否被旧版客户端读取？ | [软件接口契约审查](unilab-api-contract-review/SKILL.md) |
| 测试有没有漏跑？哪些需求有证据？ | [离线回归](unilab-offline-testing/SKILL.md) |
| 合同见证项是否齐备？能否整理中英验收草稿？ | [验收评审与软件追溯](unilab-acceptance/SKILL.md) |
| 要在新对话里接着开发，哪些信息已过期？ | [多对话交接](unilab-handoff/SKILL.md) |
| 同事收到的交付包是否有缺件、旧件或内容变化？ | [工程交付](unilab-delivery/SKILL.md) |

## 全部技能

### 协作管理

| 入口 | 适用任务 | 离线工具 |
|---|---|---|
| [多对话交接](unilab-handoff/SKILL.md) | 合并项目对话与版本快照，保留分歧、证据缺口和角色启动提示词 | [build.py](unilab-handoff/scripts/build.py) |
| [多仓 Git 核对](unilab-git/SKILL.md) | 盘点多个工作树的版本和本地改动，核对范围、同步条件与回退点 | [snapshot.py](unilab-git/scripts/snapshot.py) |
| [并行开发分工](unilab-parallel/SKILL.md) | 按前置依赖、读写范围和可用人数分批，列出受阻任务与独立复核 | [plan.py](unilab-parallel/scripts/plan.py) |
| [项目知识库](unilab-knowledge/SKILL.md) | 检索历史故障和技术决策，检查证据、适用版本、替代关系与复核日期 | [index.py](unilab-knowledge/scripts/index.py) |

### 工程质量

| 入口 | 适用任务 | 离线工具 |
|---|---|---|
| [跨模块故障诊断](unilab-troubleshooting/SKILL.md) | 复核单文件事件归属或多来源日志时间线，定位异常范围与待补证据 | [timeline.py](unilab-troubleshooting/scripts/timeline.py) · [trace_events.py](unilab-troubleshooting/scripts/trace_events.py) |
| [跨层代码审查](unilab-code-review/SKILL.md) | 从变更点追到调用者与用户可见结果，排除误报并给出回归断言 | [map_diff.py](unilab-code-review/scripts/map_diff.py) |
| [软件离线测试与回归](unilab-offline-testing/SKILL.md) | 设计隔离回归，按需核对 JUnit 需求映射或整轮必测项、漏测与进程状态 | [check_junit.py](unilab-offline-testing/scripts/check_junit.py) · [review_junit.py](unilab-offline-testing/scripts/review_junit.py) |
| [部署条件核查](unilab-deploy-check/SKILL.md) | 离线核对解释器、依赖版本、环境变量与文件条件，列出部署缺口 | [preflight.py](unilab-deploy-check/scripts/preflight.py) |

### 架构与接入

| 入口 | 适用任务 | 离线工具 |
|---|---|---|
| [工站架构设计](unilab-station-design/SKILL.md) | 划分工站软件职责，比较技术方案并检查上线前的跨模块实例依赖 | [check_bindings.py](unilab-station-design/scripts/check_bindings.py) |
| [厂商协议评审](unilab-protocol-review/SKILL.md) | 对照需求和供应商资料，评估接口可行性、证据缺口与补证条件 | [check_coverage.py](unilab-protocol-review/scripts/check_coverage.py) |
| [设备驱动接入](unilab-device-driver-integration/SKILL.md) | 编写与迁移设备驱动，核对模板签名、注册配置和包内接口兼容性 | [compare_contract.py](unilab-device-driver-integration/scripts/compare_contract.py) |
| [PLC 点表映射](unilab-plc-mapping/SKILL.md) | 核查点表的类型、地址、单位与逻辑字段，标注变更和待确认映射 | [inspect_points.py](unilab-plc-mapping/scripts/inspect_points.py) |
| [业务逻辑实现](unilab-business-implementation/SKILL.md) | 在已接入设备和平台事件上实现业务规则，核对状态变化与界面表现 | [check_trace.py](unilab-business-implementation/scripts/check_trace.py) |
| [设备能力审查](unilab-capability-audit/SKILL.md) | 核对型号、版本和历史验证范围，统计设备覆盖并约束售前承诺 | [audit_catalog.py](unilab-capability-audit/scripts/audit_catalog.py) |

### 界面与接口

| 入口 | 适用任务 | 离线工具 |
|---|---|---|
| [软件接口契约审查](unilab-api-contract-review/SKILL.md) | 对照发送方与接收方的字段、类型、必填项和取值范围，指出兼容风险 | [compare_contract.py](unilab-api-contract-review/scripts/compare_contract.py) |
| [数字孪生一致性](unilab-digital-twin/SKILL.md) | 对照离线同帧数据，检查对象标识、坐标轴、单位和显示状态差异 | [compare_frame.py](unilab-digital-twin/scripts/compare_frame.py) |
| [前端回归验收](unilab-fe-check/SKILL.md) | 核对页面布局、刷新保留、语言切换、兼容性和性能的观测记录 | [check_ui.py](unilab-fe-check/scripts/check_ui.py) |
| [排程结果审查](unilab-schedule-review/SKILL.md) | 检查软件任务时间、前置依赖与资源重叠，生成统计和文本时间轴 | [review_schedule.py](unilab-schedule-review/scripts/review_schedule.py) |

### 验收与交付

| 入口 | 适用任务 | 离线工具 |
|---|---|---|
| [验收评审与软件追溯](unilab-acceptance/SKILL.md) | 核对合同必测项、FAT 见证与整改条件，生成软件 FAT 或 SAT 双语追溯草稿 | [trace.py](unilab-acceptance/scripts/trace.py) · [review_fat.py](unilab-acceptance/scripts/review_fat.py) |
| [工程交付与交接](unilab-delivery/SKILL.md) | 按接手角色整理交付内容和限制，核查文件缺漏、多余与内容变更 | [verify_delivery.py](unilab-delivery/scripts/verify_delivery.py) |
| [问题单与需求整理](unilab-issue/SKILL.md) | 整理缺陷复现、影响和验收条件，检查敏感字段并生成可复核草稿 | [redact.py](unilab-issue/scripts/redact.py) |
| [软件演示编排](unilab-demo/SKILL.md) | 按素材和帧数编排软件演示，输出分镜、讲解稿、字幕和汇报提纲 | [storyboard.py](unilab-demo/scripts/storyboard.py) |

涉及本仓库的设备标准时，沿用项目专用的 `.agents/skills/unilab-device-integration/SKILL.md` 和 `device_templates_actions.csv`。它们单独维护，不计入这里的 22 个通用技能。涉及官方 OS 或 FE 改动时，先说明设备包方案的限制、拟改范围和影响并取得明确确认。

## 直接使用

未安装时，把目标 `SKILL.md` 的完整路径和本次范围交给助手。例如在本机向新对话发送下面的请求。

> 读取 `D:\Uni-Lab\Uni-Lab-package_management\skills\unilab-handoff\SKILL.md`。只合并我指定的对话，核实版本漂移、冲突和证据缺口，生成新对话的启动提示词。不要安装或改动业务代码。

以下 PowerShell 命令从项目根目录执行。使用 Python 3.11 及以上版本。完整回归需要 Git 和 PyYAML。基础清单与示例使用标准库，Git 示例另调用本地 Git。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -X utf8 -B skills/tools/library.py list
& $py -X utf8 -B skills/tools/library.py list 回归
& $py -X utf8 -B skills/tools/library.py check --tests
& $py -X utf8 -B skills/tools/library.py examples --out skills/out/first-run
```

演练使用临时独立副本和虚构材料。查看输出目录里的 `index.html` 或 `README.md`。重复演练要换新目录。页面包含本机源码路径，移动后请重新生成。已有技能内文档的相对路径以各自技能目录为起点。

**结果怎么读**　原有工程报告先看 `execution_status`，再结合 `assessment_status`、`evidence_scope`、`open_items` 与 `next_action`。有的示例会故意得到 `REVIEW` 或 `BLOCKED`。其余工具以各自入口说明为准。脚本顺利运行只说明完成了对应检查，不能据此认定实际页面、合同或现场验收通过。
