# UniLab 22 个 SKILL 功能与触发场景速查表

**v2.0.0 · 5 类 · 22 个技能**　｜　[技能目录](https://github.com/raoyi971102-gif/Uni-Lab-package_management/tree/main/skills)

按你希望拿到的结果选择技能。点击表中的中文名称可以查看该版本的 `SKILL.md`。触发示例可以换成自己的项目和材料，无需逐字照抄。

| 功能分类 | 数量 | 适合处理的任务 |
|---|---:|---|
| [协作管理](#协作管理) | 4 | 接续对话、核对版本、分配并行任务、复用历史经验 |
| [工程质量](#工程质量) | 4 | 查故障、审代码、查漏测、核对启动环境 |
| [架构与接入](#架构与接入) | 6 | 定系统分工、评估设备能力、接入驱动、实现业务规则 |
| [界面与接口](#界面与接口) | 4 | 核对接口字段、页面、数字孪生与排程结果 |
| [验收与交付](#验收与交付) | 4 | 整理验收证据、打包交付、写问题单、准备演示 |

## 协作管理

| 技能与标识 | 主要作用 | 触发场景示例 | 预期产出 |
|---|---|---|---|
| [多对话交接](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-handoff/SKILL.md)<br>`unilab-handoff` | 合并指定对话、阶段笔记和仓库快照，保留分歧与未完成项。 | 把 BIND 设备包、DEBUG、排程和数字孪生四个对话合起来，让新对话能接着做。 | 总交接文档、分歧清单、各角色开场提示词 |
| [多仓 Git 管理](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-git/SKILL.md)<br>`unilab-git` | 核对各仓库分支、提交和本地改动，划定同步或提交范围。 | 准备同步 FE，先看看我和同事各改了什么，哪些文件需要保留。 | 版本快照、冲突风险、同步与回退建议 |
| [并行开发分工](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-parallel/SKILL.md)<br>`unilab-parallel` | 按依赖和文件读写范围拆分任务，安排独立复核。 | 一个对话查日志，一个补测试，一个审代码。哪些能同时开始，哪些会改到同一文件？ | 角色分工表、执行顺序、冲突点和验收条件 |
| [项目知识库](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-knowledge/SKILL.md)<br>`unilab-knowledge` | 检索历史故障与技术决策，记录证据、适用版本和复核时间。 | 以前也遇到过刷新后状态丢失吗？当时的结论还适用于这一版吗？ | 带来源的历史结论、适用范围、待复核项 |

## 工程质量

| 技能与标识 | 主要作用 | 触发场景示例 | 预期产出 |
|---|---|---|---|
| [跨模块故障诊断](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-troubleshooting/SKILL.md)<br>`unilab-troubleshooting` | 按请求关联 FE、OS、EDGE 等日志，区分首个异常和后续症状。 | BIND 页面一直显示处理中。对齐这几份日志，找出请求从哪一步开始异常。 | 请求时间线、可能原因、验证方法和缺失证据 |
| [代码审查](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-code-review/SKILL.md)<br>`unilab-code-review` | 沿调用链检查补丁对下游的影响，定位可复现的回归风险。 | 这次改了返回值，旧调用方会不会把失败当成成功？先审查，不改代码。 | 按影响排序的缺陷、文件位置、触发条件和回归建议 |
| [离线测试与回归](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-offline-testing/SKILL.md)<br>`unilab-offline-testing` | 设计并执行隔离测试，核对 JUnit 报告、需求覆盖和必测清单。 | CI 显示通过，帮我查一下超时和重试用例到底跑了没有。 | 通过、失败、跳过和漏跑清单，以及需求覆盖情况 |
| [部署环境预检](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-deploy-check/SKILL.md)<br>`unilab-deploy-check` | 只读核对解释器、依赖、配置、版本与制品是否满足启动条件。 | 换电脑后准备启动项目，先检查 Python 是否指向 unilab 环境，列出缺少的依赖。 | 环境差异、缺失文件和待确认条件，不执行安装或部署 |

## 架构与接入

| 技能与标识 | 主要作用 | 触发场景示例 | 预期产出 |
|---|---|---|---|
| [工站架构设计](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-station-design/SKILL.md)<br>`unilab-station-design` | 比较系统方案，划分模块职责，核查实例依赖与事件订阅关系。 | 任务状态由 OS 维护还是由设备包维护？FE 应订阅谁的事件？ | 职责表、方案取舍、接口与订阅关系 |
| [厂商协议评审](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-protocol-review/SKILL.md)<br>`unilab-protocol-review` | 将需求逐条对照厂商协议、SDK 文档和答疑，判断接口支持程度。 | 供应商说能查任务状态，文档里能区分取消、失败和超时吗？ | 需求与接口对照表、证据缺口、厂商追问清单 |
| [设备驱动接入](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-device-driver-integration/SKILL.md)<br>`unilab-device-driver-integration` | 新增或迁移设备包，处理返回码映射、Python 方法签名和注册兼容。 | 这个旧设备包要迁到新模板。检查方法签名，补齐状态映射和注册配置。 | 驱动或配置改动、兼容性差异、离线核验结果 |
| [PLC 点表映射](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-plc-mapping/SKILL.md)<br>`unilab-plc-mapping` | 静态比对 PLC 点表、OPC UA 导出或 Modbus 寄存器表的地址、类型与单位。 | 对比两版点表，哪些字段名称没变，但地址或数据类型变了？ | 点表差异、受影响的逻辑字段、待确认映射 |
| [业务逻辑实现](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-business-implementation/SKILL.md)<br>`unilab-business-implementation` | 在已有接口和事件之上实现已明确的业务规则，核对状态与界面行为。 | 规则已确定，同一任务重复上报完成事件时只发一次通知，请实现并验证。 | 规则对应的代码变更、边界情况、验证记录 |
| [设备能力审查](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-capability-audit/SKILL.md)<br>`unilab-capability-audit` | 按型号和版本核对历史驱动、仿真、真机验证及交付记录。 | 售前清单里哪些型号已经验证过？哪些只有仿真记录或相近型号的证据？ | 型号覆盖表、证据等级、可承诺范围和待补证项 |

## 界面与接口

| 技能与标识 | 主要作用 | 触发场景示例 | 预期产出 |
|---|---|---|---|
| [软件接口契约审查](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-api-contract-review/SKILL.md)<br>`unilab-api-contract-review` | 按请求和响应方向比对发送方与接收方的必填、可空、类型、单位及枚举约定。 | 新版 OS 的 status 字段允许为空，旧版 FE 还能正常读取吗？ | 不兼容字段、影响方向、最小反例与修改建议 |
| [数字孪生显示核对](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-digital-twin/SKILL.md)<br>`unilab-digital-twin` | 对照同一时刻的 Live 或 Replay 快照，检查对象标识、坐标、标签与显隐。 | 回放到同一时间点，画面里的对象位置和数据对不上。帮我查坐标轴和单位。 | 同帧逐对象差异、偏移范围和待核对项 |
| [前端页面回归](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-fe-check/SKILL.md)<br>`unilab-fe-check` | 复核页面布局、刷新、滚动位置、语言切换、重复行和内存变化。 | 在 Edge 里复现列表刷新后跳回顶部的问题，再检查切换语言时有没有遮挡。 | 复现条件、预期与实际表现、截图或观测记录 |
| [软件排程结果审查](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-schedule-review/SKILL.md)<br>`unilab-schedule-review` | 离线核对已有排程的时间单位、前置依赖、资源占用与甘特图显示。 | 甘特图里两个构建任务重叠了。查一下导出记录，是资源冲突还是显示取整？ | 冲突区间、依赖异常、占用统计和时间轴 |

## 验收与交付

| 技能与标识 | 主要作用 | 触发场景示例 | 预期产出 |
|---|---|---|---|
| [验收评审与追溯](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-acceptance/SKILL.md)<br>`unilab-acceptance` | 核对合同必测项、工厂验收（FAT）见证及复验要求，整理现场验收（SAT）证据。 | 按合同和已有测试报告起草中英双语 SAT 表。只有 FAT 记录的项目单独标出。 | 需求与证据矩阵、缺证和复验清单、待签字的验收草稿 |
| [工程交付](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-delivery/SKILL.md)<br>`unilab-delivery` | 按接手人需要整理版本、接口说明与遗留问题，核对交付文件及内容。 | 交给实施同事前，对照清单检查压缩包里有没有漏文件、旧版本或多余文件。 | 交付清单、文件差异、版本说明和遗留事项 |
| [问题单与需求整理](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-issue/SKILL.md)<br>`unilab-issue` | 把反馈、截图和日志整理成脱敏的问题单，区分已知事实与待补信息。 | 把这张报错截图和日志整理成 Issue，写清复现步骤、影响和验收条件，先别提交。 | 本地问题单草稿、脱敏记录、待补证据 |
| [软件演示与汇报](https://github.com/raoyi971102-gif/Uni-Lab-package_management/blob/5e74f83db462e08a1223510f73842bc41006d40a/skills/unilab-demo/SKILL.md)<br>`unilab-demo` | 用已核实的软件功能、录屏和截图安排演示节奏，编写讲解和字幕。 | 用现有录屏做一份 90 秒的 BIND 软件演示方案，标出每段画面和对应讲解。 | 分镜时间表、讲解稿、SRT 字幕或汇报提纲 |

## 容易混淆的场景

| 遇到的情况 | 如何选 |
|---|---|
| BIND 页面上的任务状态不对 | 不知道异常从哪里开始，先用 **跨模块故障诊断**。已确认返回值正确，列表刷新后才出错，用 **前端页面回归**。同一帧的三维对象和快照不一致，用 **数字孪生显示核对**。 |
| 想知道某型号能否支持需求 | 查历史项目是否验证过，用 **设备能力审查**。查厂商文档有没有相应接口，用 **厂商协议评审**。要把接口接入设备包，用 **设备驱动接入**。 |
| 两个任务可能互相冲突 | 查多个开发对话会不会改到同一文件，用 **并行开发分工**。查导出的软件任务是否在同一时间占用同一资源，用 **软件排程结果审查**。 |
| 测试报告全绿，准备签收 | 用 **离线测试与回归** 查必测项是否实际执行。再用 **验收评审与追溯** 核对合同、见证和现场证据。只有 FAT 记录的项目仍需单独核实 SAT 结果。 |
| 项目要交给下一位接手 | 新对话要接着开发，用 **多对话交接**。同事要收到完整的版本和文件，用 **工程交付**。希望其他项目以后能查到这次经验，用 **项目知识库**。 |

## 在当前电脑上使用

这些技能保存在本地仓库，尚未全局安装。可直接指定说明文件，再附上任务与材料。例如要合并 BIND 的多段对话，可以这样写。

> 请读取 `D:\Uni-Lab\Uni-Lab-package_management\skills\unilab-handoff\SKILL.md`，把 BIND 的设备包、DEBUG、排程和数字孪生四个对话整理成一份交接文档。标明各自对应的版本、未解决的分歧，以及新对话开始时最先要检查的内容。读不到的记录请列为缺口。

使用其他技能时，将路径中的 `unilab-handoff` 换成对应的技能标识。若任务涉及修改 OS 或 FE 官方代码，先说明范围和原因，获得明确确认后再修改。
