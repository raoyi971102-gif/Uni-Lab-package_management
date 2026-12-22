# 从任务选择 Skill

直接把所选技能的完整路径放进对话。一次先读最相关的一份。出现下一项具体需求时再读对应说明。对话不可用时用本地已有材料，注明缺口。所有示例任务均停留在软件层。

## 将多个开发对话交给下一轮

> 读取 `D:\Uni-Lab\unilab-skills\skills\unilab-handoff\SKILL.md`。按我点名的同一项目对话形成总交接，保留每条记录的适用版本、证据和未解决分歧，分别列出 FE、OS、DEBUG、数字孪生接手后的第一次只读核查。

先用 [多仓快照](../skills/unilab-git/SKILL.md) 对齐同一工作树标签，再按 [交接说明](../skills/unilab-handoff/SKILL.md) 整理。上下轮用 `--previous` 和 `--current` 比较快照。结论要放进同一份来源摘要，才能核对矛盾。需要多人推进时把角色范围、前置条件和共享目录放进 [并行计划](../skills/unilab-parallel/SKILL.md)。已稳定的决定才转入 [知识卡片](../skills/unilab-knowledge/SKILL.md)。

下面可在仓库根目录跑通交接演练，不访问项目对话或其他仓库。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
$skill = 'skills/unilab-handoff'
& $py -X utf8 -B "$skill/scripts/build.py" "$skill/examples/notes.json" --previous "$skill/examples/before.json" --current "$skill/examples/now.json" --out-dir out/handoff-01
```

应得到 5 份交接文档和 4 份提示词。总览要能看到 C-1 分歧、C-2 缺证提示的数量、来源覆盖和版本变化。先查看已知问题页中的两份不同构建记录，再决定如何复核。

## 界面刷新后列表不对

> 读取 `D:\Uni-Lab\unilab-skills\skills\unilab-debug\SKILL.md`。用已有的脱敏日志和截图，对齐同一请求的界面、查询服务和返回事件，区分首个异常与后续症状，给出能区分两种解释的离线验证。

[日志时间线](../skills/unilab-debug/SKILL.md) 定位请求。显示错误转 [页面回归](../skills/unilab-fe-check/SKILL.md)，同帧对象差异转 [数字孪生核对](../skills/unilab-digital-twin/SKILL.md)。值在字段转换时发生变化，核对 [接口契约](../skills/unilab-protocol-review/SKILL.md)。如果用户关注甘特图的时间重叠，从 [软件任务排程](../skills/unilab-schedule-review/SKILL.md) 查看原始时间，再回到页面核实显示舍入。

## 审查一个补丁并决定回归范围

> 读取 `D:\Uni-Lab\unilab-skills\skills\unilab-code-review\SKILL.md`，以给定补丁和调用方为范围，按影响列举能到达的行为回归与一条可失败的断言。证据不足的内容单列为待查，不改代码。

[行号索引](../skills/unilab-code-review/SKILL.md) 只定位增删。依据真实调用链编写 [必测清单](../skills/unilab-test/SKILL.md)，核对测试是否实际执行。测试收集器本身可能有副作用，先确认隔离。环境有差异时用 [部署预检](../skills/unilab-deploy-check/SKILL.md) 对照清单。分支与暂存范围由 [多仓核对](../skills/unilab-git/SKILL.md) 处理。

## 从测试证据到交付

> 读取 `D:\Uni-Lab\unilab-skills\skills\unilab-acceptance\SKILL.md`，用我给出的需求和已存在的软件报告整理 SAT 双语草稿。列明未覆盖需求、未测项、补证和复测责任，签字栏留空。

[验收矩阵](../skills/unilab-acceptance/SKILL.md) 记录需求与用例的对应关系。现场没有证据的部分保留未测。可复现的异常按 [Issue 模板](../skills/unilab-issue/SKILL.md) 单独整理。已有素材可供 [演示工具](../skills/unilab-demo/SKILL.md) 生成字幕、分镜和讲稿。录屏和字幕不能替代正式验收结论，也不会自动生成视频或 PPTX 文件。
