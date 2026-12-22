# 两套技能的合并与迁移

基线为项目提交 `0632531`。原有工程库在 `skills/` 下有 10 个入口，新增库在 `unilab-skills/skills/` 下有 15 个入口。两份协议审查虽然同名，实际交付物不同。合并 3 组、改名 1 项，得到 **22 个唯一入口，25 个脚本**。所有目录相对于项目根目录下的 `skills/`。

## 合并的依据

同一任务有相同的判断对象、证据和交付目标时，用一个入口依据材料选择工具。合并后保留两个脚本原有的参数和判定范围。只共享术语、处理不同对象的能力独立保留。

| 原有入口 | 新增入口 | 合并后 | 区别与工具选择 |
|---|---|---|---|
| `unilab-offline-testing` | `unilab-test` | [unilab-offline-testing](../unilab-offline-testing/SKILL.md) | 同为软件回归。`review_junit.py` 以需求映射为分母，`check_junit.py` 核对整轮进程结果与预先确定的必测清单。两者共用执行状态属性检查 |
| `unilab-troubleshooting` | `unilab-debug` | [unilab-troubleshooting](../unilab-troubleshooting/SKILL.md) | 同为故障定位。单份结构化事件的归属、顺序和间隔用 `trace_events.py`，多来源文本和 JSONL 的时区、首错与请求关联用 `timeline.py` |
| `unilab-fat-review` | `unilab-acceptance` | [unilab-acceptance](../unilab-acceptance/SKILL.md) | 共用范围、需求、见证和复验依据。合同必测项与 FAT 见证记录用 `review_fat.py`，软件 FAT/SAT 追溯和签字草稿用 `trace.py`。表格字段、结论和证据要求分别保留 |

例如，某需求关联的测试通过，另一个未关联测试失败。该需求可能有通过依据，整轮仍有失败。验收也一样，软件记录齐备不能替代合同见证，FAT 证据不能自动作为 SAT 实测。

## 同名处理

| 旧位置 | 现在的入口 | 判断对象 |
|---|---|---|
| `skills/unilab-protocol-review` | [unilab-protocol-review](../unilab-protocol-review/SKILL.md) | 厂商协议、SDK 和答疑能否逐条支持需求，输出缺口和待补证据 |
| `unilab-skills/skills/unilab-protocol-review` | [unilab-api-contract-review](../unilab-api-contract-review/SKILL.md) | 发送和接收双方的类型、可空、必填、单位和枚举是否单向兼容 |

同名脚本也按所在目录区分。`unilab-device-driver-integration/scripts/compare_contract.py` 对比 Python 声明，`unilab-api-contract-review/scripts/compare_contract.py` 比较两份 JSON 字段契约。

## 其余 17 项沿用名称

| 来源 | 保留的入口 | 边界 |
|---|---|---|
| 原有 | [unilab-delivery](../unilab-delivery/SKILL.md) | 工程交付包、文件清单、摘要和版本核对 |
| 新增 | [unilab-handoff](../unilab-handoff/SKILL.md) | 合并对话、核对冲突和编写角色开场白 |
| 新增 | [unilab-knowledge](../unilab-knowledge/SKILL.md) | 可复用的历史结论、适用版本与复核日期 |
| 原有 | [unilab-business-implementation](../unilab-business-implementation/SKILL.md) | 已确认的业务行为修改 |
| 原有 | [unilab-device-driver-integration](../unilab-device-driver-integration/SKILL.md) | 设备包、适配逻辑与声明兼容 |
| 原有 | [unilab-plc-mapping](../unilab-plc-mapping/SKILL.md) | 静态点表和映射差异 |
| 原有 | [unilab-capability-audit](../unilab-capability-audit/SKILL.md) | 历史型号、版本与验证证据的覆盖范围 |
| 原有 | [unilab-station-design](../unilab-station-design/SKILL.md) | 系统边界、方案选择与订阅设计 |
| 新增 | [unilab-deploy-check](../unilab-deploy-check/SKILL.md) | 本地解释器、依赖和制品条件 |
| 新增 | [unilab-git](../unilab-git/SKILL.md) | 工作树、版本、分支与提交范围 |
| 新增 | [unilab-code-review](../unilab-code-review/SKILL.md) | 补丁行为、回归后果和相关断言 |
| 新增 | [unilab-parallel](../unilab-parallel/SKILL.md) | 开发任务分工与文件读写冲突 |
| 新增 | [unilab-schedule-review](../unilab-schedule-review/SKILL.md) | 已导出的软件排程区间、资源和统计 |
| 新增 | [unilab-fe-check](../unilab-fe-check/SKILL.md) | 页面布局、刷新、语言、性能观测 |
| 新增 | [unilab-digital-twin](../unilab-digital-twin/SKILL.md) | 同一帧的对象、坐标、标签与显示状态 |
| 新增 | [unilab-issue](../unilab-issue/SKILL.md) | 问题复现、脱敏和关闭条件 |
| 新增 | [unilab-demo](../unilab-demo/SKILL.md) | 演示分镜、讲稿、字幕和汇报提纲 |

## 更新引用

- 将旧库的 `unilab-skills/skills/名称/` 改为 `skills/名称/`。先按来源处理上方重名项，再更新三个合并入口。已合并的旧名不再单独注册。
- 新的工具、清单、测试、指南都在 `skills/` 内。管理命令从项目根目录执行 `python -X utf8 -B skills/tools/library.py check --tests`。具体解释器见[维护指南](MAINTENANCE.md)。
- 本机以前导出的离线索引、已复制的提示词或历史工作树不会随 Git 自动更新。请按[统一目录](../README.md)重新生成。项目专用的 `.agents/skills/` 不在本次通用库迁移范围内。
