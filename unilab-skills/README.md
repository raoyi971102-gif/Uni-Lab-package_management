# UniLab Skills

15 个按任务划分的中文 Skill，统一在这个本地 Git 仓库维护。每项都有自己的使用说明、演练入口、Python 工具和 Codex 界面描述，可以单独阅读或取用。仓库没有安装器、同步任务或自动注册步骤。

**直接使用**　把下面这句话发到需要交接的对话。其他任务替换目录名和目标即可。

> 这次请先读取 `D:\Uni-Lab\unilab-skills\skills\unilab-handoff\SKILL.md`，按其中的工作方法合并我指定的项目对话。先核对来源、当前 Git 状态与冲突，生成交接文档和各角色提示词，输出到项目允许的新目录。不要安装 Skill 或修改业务代码。

未安装时使用文件路径。对话检索、浏览器观察、子智能体等依赖当前工具和授权。脚本只处理指定的本地材料，不能替代真实页面检查、行为审查、证据核实或签收。长期项目资料放在各自项目允许的位置，库里只保留通用方法和虚构样例。

[典型工作组合](docs/WORKFLOWS.md) · [Git 维护与离线备份](docs/MAINTENANCE.md) · [工具清单](catalog.json) · [当前版本](VERSION)

## 不安装即可试用

在仓库根目录使用 PowerShell。本机示例沿用 UniLab 环境。脚本使用 Python 3.11+ 标准库，多仓快照和完整演练还需要本地 Git。命令不联网，不更改 Codex 配置。

```powershell
Set-Location -LiteralPath 'D:\Uni-Lab\unilab-skills'
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -X utf8 -B tools/library.py list
& $py -X utf8 -B tools/library.py list 证据
& $py -X utf8 -B tools/library.py check
& $py -X utf8 -B tools/library.py examples --out out/first-run
```

演练会在临时目录逐个检验独立副本，打开 `out/first-run/index.html` 即可本地检索、预览输出或复制本机使用提示词，另有纯文本目录 `out/first-run/README.md`。页面包含本机技能路径，移动仓库后重新生成。再次运行要选一个新目录。Git 演练使用一次性示例仓库。例中交接存在结论冲突，验收表保留未测项，这些都不等同于项目实测。要运行自动回归，使用 `tools/library.py check --tests`。

## 目录

### 协作管理

| Skill | 用途 | 独立脚本 |
|---|---|---|
| [unilab-handoff](skills/unilab-handoff/SKILL.md) | 合并项目对话与版本快照，保留分歧、证据缺口和角色启动提示词 | [build.py](skills/unilab-handoff/scripts/build.py) |
| [unilab-git](skills/unilab-git/SKILL.md) | 盘点多个工作树的版本和本地改动，核对范围、同步条件与回退点 | [snapshot.py](skills/unilab-git/scripts/snapshot.py) |
| [unilab-parallel](skills/unilab-parallel/SKILL.md) | 按前置依赖、读写范围和可用人数分批，列出受阻任务与独立复核 | [plan.py](skills/unilab-parallel/scripts/plan.py) |
| [unilab-knowledge](skills/unilab-knowledge/SKILL.md) | 检索历史故障和技术决策，检查证据、适用版本、替代关系与复核日期 | [index.py](skills/unilab-knowledge/scripts/index.py) |

### 工程质量

| Skill | 用途 | 独立脚本 |
|---|---|---|
| [unilab-debug](skills/unilab-debug/SKILL.md) | 按时区和请求关联界面与服务日志，追查首个异常并核对不同解释 | [timeline.py](skills/unilab-debug/scripts/timeline.py) |
| [unilab-code-review](skills/unilab-code-review/SKILL.md) | 从变更点追到调用者与用户可见结果，排除误报并给出回归断言 | [map_diff.py](skills/unilab-code-review/scripts/map_diff.py) |
| [unilab-test](skills/unilab-test/SKILL.md) | 设计软件回归矩阵，结合运行结果和必测清单核对缺测与失败 | [check_junit.py](skills/unilab-test/scripts/check_junit.py) |
| [unilab-deploy-check](skills/unilab-deploy-check/SKILL.md) | 离线核对解释器、依赖版本、环境变量与文件条件，列出部署缺口 | [preflight.py](skills/unilab-deploy-check/scripts/preflight.py) |

### 界面与接口

| Skill | 用途 | 独立脚本 |
|---|---|---|
| [unilab-digital-twin](skills/unilab-digital-twin/SKILL.md) | 对照离线同帧数据，检查对象标识、坐标轴、单位和显示状态差异 | [compare_frame.py](skills/unilab-digital-twin/scripts/compare_frame.py) |
| [unilab-fe-check](skills/unilab-fe-check/SKILL.md) | 核对页面布局、刷新保留、语言切换、兼容性和性能的观测记录 | [check_ui.py](skills/unilab-fe-check/scripts/check_ui.py) |
| [unilab-schedule-review](skills/unilab-schedule-review/SKILL.md) | 检查软件任务时间、前置依赖与资源重叠，生成统计和文本时间轴 | [review_schedule.py](skills/unilab-schedule-review/scripts/review_schedule.py) |
| [unilab-protocol-review](skills/unilab-protocol-review/SKILL.md) | 对照发送方与接收方的字段、类型、必填项和取值范围，指出兼容风险 | [compare_contract.py](skills/unilab-protocol-review/scripts/compare_contract.py) |

### 文档交付

| Skill | 用途 | 独立脚本 |
|---|---|---|
| [unilab-acceptance](skills/unilab-acceptance/SKILL.md) | 关联需求、用例与已有证据，生成中英双语验收初稿及可编辑追溯矩阵 | [trace.py](skills/unilab-acceptance/scripts/trace.py) |
| [unilab-issue](skills/unilab-issue/SKILL.md) | 整理缺陷复现、影响和验收条件，检查敏感字段并生成可复核草稿 | [redact.py](skills/unilab-issue/scripts/redact.py) |
| [unilab-demo](skills/unilab-demo/SKILL.md) | 按素材和帧数编排软件演示，输出分镜、讲解稿、字幕和汇报提纲 | [storyboard.py](skills/unilab-demo/scripts/storyboard.py) |

## 使用边界

- 优先在设备包或适配层解决项目问题。要动官方 OS、FE 时先说明原因、范围和影响，取得明确确认。笼统的推送请求不包括官方仓库。既有本地修改和其他对话成果要单独保护。
- 软件页面的实际验收以获准访问的官方 FE 为准。离线记录、演示材料与自动检查都要注明覆盖边界。此库不执行设备操作或启动真实业务服务。
- 区分几类结果。采集成功只表示读到了材料，索引成功只表示建好了索引，记录齐备仍需核实内容。每项的退出码、输入样例、限制和交付要求见其 `SKILL.md`。
- 多数示例写到标准输出。含路径、编号、时间或截图时先做脱敏复查。不要把私有原件、真实对话、用户配置和凭据放入仓库。
