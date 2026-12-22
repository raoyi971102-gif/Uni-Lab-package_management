---
name: unilab-deploy-check
description: UniLab 发布、迁移、启动或接手工作区前的只读环境预检。用于“这套环境能否跑这个版本”“是不是用了错误解释器”“部署包是否缺文件”“前后端版本对得上吗”。核对版本依据、解释器、依赖元数据、制品和配置缺口，不执行安装、升级、部署或服务控制。
---

# 只读核验部署前提

## 确认目标与依据

先明确目标机器、分支或发布号、启动入口和预期组合。区分“本地源码”“待交付文件”“实际运行版本”，不可把其中一个冒充另一个。优先查随目标版本发布的清单、锁文件、构建元数据和兼容表，记录依据路径与版本。要求之间有冲突就列出差异，不自行按最新版本选边。

- 本地 Windows 环境默认使用 `D:\Software\miniforge3\envs\unilab\python.exe`。如果目标是其他解释器，按项目或用户指定入口核对。激活依赖的程序还需确认启动方式与目标一致。仅从当前 shell 的 PATH 无法确定服务使用的 Python。
- 对照 OS、FE、设备包和插件的构建标识与接口版本。检查清单中的制品、静态文件、配置样例以及实际启动引用的相对路径是否一致。对 Node 等其他运行时先查锁文件、构建与启动记录，把仅由文件推断的版本标成待核实。
- 配置只汇报必需键是否存在、类型和来源优先级，不输出凭据、连接串或完整环境变量。不要执行仓库里的安装钩子、导入目标业务模块、探测在线端口、启动或重启服务。发现官方 OS、FE 需要改动时说明原因和范围，等明确确认。

## 用清单比较 Python 与本地文件

使用可信的 Python 3.11+ 和本地文件，在本技能目录执行 [preflight.py](scripts/preflight.py)。不使用远程共享、网络映射盘、指向远程的链接或来源不明的环境。脚本只读包元数据和指定文件，不调用安装工具。

```powershell
$python = 'D:\Software\miniforge3\envs\unilab\python.exe'
& $python -X utf8 -B scripts/preflight.py examples/check.json
& $python -X utf8 -B scripts/preflight.py examples/incomplete.json
```

[完整示例](examples/check.json) 验证解释器下限和脚本是否存在，预期退出码 0。[缺文件示例](examples/incomplete.json) 预期返回 1，`paths[0].kind` 为 `unavailable`。清单不可读、检查项为空、未知字段或格式错误返回 2。校验结果写至标准输出，不生成文件。

按真实声明在临时工作目录准备 UTF-8 JSON，可组合下列字段。不要将示例中的虚构包或版本直接当作项目要求。

```json
{
  "python_min": "3.11",
  "python_before": "3.12",
  "bits": 64,
  "executable": "D:/Software/miniforge3/envs/unilab/python.exe",
  "packages": {"demo-viewer": "1.2.0"},
  "paths": [{"path": "release/viewer.json", "kind": "file"}]
}
```

- Python 版本按主、次、修订号比较，含下限、不含上限，省略修订号按 0 处理。位数是当前解释器位数。`executable` 按路径比较，重定向或符号链接差异需人工核实。
- `packages` 用分发包名与精确版本字符串，缺包显示 `null`。范围表达式、依赖解算、动态库能否加载和模块导入成功均需分开核实。无精确锁定时不要编造版本。
- `paths` 路径相对清单所在目录，也可传绝对本地路径。类型填 `directory` 或 `file`。文件可加 `sha256`，填来自可信发布记录的 64 位十六进制摘要，避免用待检文件自身生成期望值。Windows 换行转换会改变文件摘要。

## 判断与交接

逐项报告“组件｜依据｜预期｜实测｜通过、阻塞或未知｜最小处置建议”。读不到文件时保留缺失和权限不足两种可能。若目标是远端而手头只有本地副本，明确标注检查范围。退出码 0 仅说明清单中已声明的比较通过。缺少兼容表、真实运行版本或功能验收时单列未验证项。结束于检查报告，不顺手修复环境。
