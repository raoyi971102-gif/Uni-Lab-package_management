# Git 维护与离线备份

仓库入口是 [README](../README.md)，`main` 保存可用版本。每个技能目录是独立的源码单元，目录内的引用保持相对路径。仅将复用方法、合成样例与测试纳入 Git。上级工作区的项目规定和用户自己的全局规则仍然适用。

## 新增或更新

1. 先核对本仓库的 `git status --short --branch` 和待改目录。按工作范围开分支或在确认的开发分支提交，避免夹带其他任务。
2. 用 `skills/unilab-名称/SKILL.md` 记录触发边界、所需证据、具体步骤、可运行示例、结果解释与限制。按需使用 `references/`、`examples/` 或 `assets/`。公共方法不要依赖本机特殊插件或另一个技能的私有模块。
3. 本库的 `agents/openai.yaml` 采用两行带双引号的 `display_name` 与 `short_description`。短说明为 25 至 64 个字符。新增项同时更新 [统一清单](../catalog.json) 和首页。`args` 是在临时副本运行的本地参数数组，入口位于技能的 `scripts/` 中。只登记人工审阅过的安全离线示例。
4. 为每项能力增加成功与失败测试。检查空输入、重复标识、未知状态、版本不匹配、不可读材料和已有输出保护。正式验收前单独在临时目录重跑样例，验证没有隐式跨技能依赖。
5. 检查真实差异和清单，明确指定要暂存的路径。提交前用 `git diff --cached --check`、`git diff --cached --stat` 复核。新版本更新 [VERSION](../VERSION)，按兼容性选择主版本、次版本或修订版本，使用新的带说明标签。不要移动发布过的标签。

## 检查

在仓库根目录执行。基础自检和测试使用 Python 3.11+ 标准库，完整测试还需要支持 `git init -b` 的 Git。使用者可选 Codex 自带的 `quick_validate.py` 再校验一遍，这一步要求对应解释器已有 PyYAML。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $py -X utf8 -B tools/library.py check --tests
$validator = Join-Path $HOME '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
& $py -X utf8 -B tools/library.py check --official $validator
```

`check` 静态检查入口、清单、语法和相对链接。`--tests` 会执行本库测试，包含创建、合并和清理一次性临时 Git 仓库。`--official` 会执行传入路径的校验器，只能使用可信文件。在新的环境中先检查源码和 Git 差异，再执行任何脚本。

## 备份与恢复

源码 ZIP 用于浏览和分发，不含 Git 历史。`.bundle` 保留本地提交和标签。两者仅包含 Git 对象中的内容。未提交的修改需要单独妥善保存。使用全新目标路径，避免覆盖旧备份。导出前先核对当前仓库、标签和干净状态。

```powershell
git status --short --branch
git log --oneline --decorate -6
git tag --list
git show --stat v1.0.0
```

验证已交付的备份时，从源码仓库运行 `git bundle verify`。要在另一处恢复历史，以下示例假定当前目录有交付的 bundle，恢复目标为全新目录。

```powershell
git clone --branch main .\unilab-skills-v1.0.0.bundle .\unilab-skills-restored
git -C .\unilab-skills-restored fsck --full
git -C .\unilab-skills-restored describe --tags --exact-match HEAD
```

克隆得到的是普通本地工作树，默认的 origin 指向备份文件。原始技能库不配置远端。只有在明确需要时才单独设置共享方式。不要把项目记录、私有词表或工具配置写回这个库。
