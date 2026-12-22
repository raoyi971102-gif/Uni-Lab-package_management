# 维护和验证

在项目仓库的 `skills/` 目录维护通用技能。目录中每个 `unilab-*/SKILL.md` 对应一个入口。版本见 [VERSION](../VERSION)。旧双目录的说明和去向见[迁移对照](MIGRATION.md)。

## 新增或修改

1. 先按交付目标核对[现有分工](../README.md)。同一任务的新输入格式可以保留为原技能下的第二种处理方式。需要不同判断、证据或交付物时才独立设项。
2. 保持目录名、`SKILL.md` 的 `name` 和 `agents/openai.yaml` 的 `default_prompt` 对应。默认提示词仅提及一次本技能的 `$名称`。界面名称、25 至 64 字的短说明和默认提示词使用双引号。入口应能找到相关文档、脚本和虚构样例。
3. 同步更新[目录](../README.md)、[清单](../catalog.json)、[选型题库](../tests/routing.jsonl)和实际调用者。合并的旧名放入 `aliases`，只供检索，不与现有入口重名。每个脚本登记一个 `samples` 条目，包含 `script`、`format` 与 `args`。普通演练以技能目录为工作目录。带 `report` 的评审脚本从自己的 `references/` 读取示例，同时校验预期退出码、结论及适用范围。`verify_delivery.py` 用同一临时副本先生成清单再核对。
4. 为新增能力提供离线正反例。只用脱敏或合成材料。不要把真实交接记录、日志、凭据、个人配置和临时输出提交到库内。改变固定接口时列出新旧字段和迁移方式，保留必要的历史适配。
5. 提交前核对 `git status --short`、`git diff --cached --stat` 和 `git diff --cached --check`。按任务范围暂存与提交。技能库版本独立于项目软件版本，项目仓库的标签由项目发布流程管理。

## 本地验收

以下命令从项目根目录运行。完整测试需要 Git、Python 3.11+ 和 PyYAML。使用可信的本机校验器，路径可按实际环境替换。`--official` 为可选项。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
$validator = Join-Path $HOME '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
& $py -X utf8 -B skills/tools/library.py check --official $validator --tests
& $py -X utf8 -B skills/tools/library.py examples --out skills/out/review-01
```

`check` 检查清单、脚本覆盖、语法、文档和界面元数据。`--tests` 追加选型题结构核对和自动回归，包含临时 Git 仓库、独立副本演练与输入反例。`examples` 逐项复制到临时目录，生成 HTML 和 Markdown 索引。输出目录须是新目录。不要将演练结果当作实际运行证明。

## 独立选型检查

```powershell
& $py -X utf8 -B skills/tests/check_routing.py
& $py -X utf8 -B skills/tests/check_routing.py --prompts
& $py -X utf8 -B skills/tests/check_routing.py --prompts --names-only
& $py -X utf8 -B skills/tests/check_routing.py --grade "$env:TEMP\unilab-responses.json"
```

`catalog: OK` 与 `selection: NOT_RUN` 表示只完成结构检查。盲测时仅将 `--prompts` 的输出给未见答案的评估者。`--names-only` 可单测名称辨识度。将评估者输出的 JSON 答案保存到仓库外的新文件，再按实际路径评分。分开记录首选命中与完整顺序命中，核查多解和歧义。选型正确仍要对照真实交付结果单独验证。

## 单独归档

从项目根目录用 `git archive --format=zip --output=... HEAD:skills` 可仅导出已提交的统一目录。将 `...` 换成全新文件路径。解压后的根目录就是技能目录，使用 `tools/library.py` 运行检查。ZIP 不含历史，Git 中的已提交版本可按提交号恢复。
