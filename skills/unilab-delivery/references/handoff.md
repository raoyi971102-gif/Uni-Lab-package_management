# 本地交付清单复核

[示例交接说明](packet/handoff.md) 和 [展示数据](packet/states.csv) 构成一个虚构的交付包。[批准清单](allowlist.json) 放在包外，避免将自身加入校验范围。接手人应能发现读数为 0 与没有读数是两种不同状态。

## 试跑

从技能目录运行 PowerShell，使用 Python 3.11 标准库。下面的命令只在内存中传递摘要，验证示例可复跑。

```powershell
$py = 'D:\Software\miniforge3\envs\unilab\python.exe'
$manifest = & $py -B -X utf8 scripts/verify_delivery.py references/packet --prepare references/allowlist.json
if ($LASTEXITCODE -ne 0) { throw ($manifest -join [Environment]::NewLine) }
$manifest | & $py -B -X utf8 scripts/verify_delivery.py references/packet --manifest -
```

预期结果为 MATCH，verified_files 等于 2。上述自检只验证读取过程。实际交接应使用此前审阅并独立保存的摘要文件，如 `--manifest D:\交接记录\版本A.json`，与接收副本比较。不要在接收副本上重新生成基准。

## 实际工作

1. 指向静止、独立、本机的暂存目录。先阅读每份材料，在目录外编写 UTF-8 JSON 字符串数组，使用相对路径和正斜杠，如 `["交接.md","data/cases.csv"]`。不支持通配符、隐藏名称、父级跳转、连接目录或同名大小写变体。
2. 运行 `--prepare 清单路径`。只对真正列出的普通文件计算摘要，额外目录按目录名报告且不进入。只在退出 0 后把标准输出作为 UTF-8 JSON 保存到包外的新文件。保留已批准版本和记录人，采用可信来源保存基准。
3. 在接收副本上以 `--manifest 摘要路径` 重检。退出 0 表示所选操作成功，1 表示 missing、unexpected、unsafe 或 changed，2 表示路径、输入或读取失败。文件换行或编码变化也会改变摘要。先核对差异来源，不自动覆盖或移除文件。
4. 工具拒绝常见敏感文件名、链接、重解析点和多硬链接文件。输出可能含相对文件名，分享前请复核。工具不解压、不执行文件、不鉴别内容是否含敏感信息，也无法证明来源身份。对已有压缩包需另行复核包内范围。

## 如何转交检查结果

`--prepare` 成功时只输出可复用的 `sha256` 清单，不附加判断字段。若准备时发现文件问题，范围为 `DELIVERY_ALLOWLIST`。`--manifest` 的范围为 `DELIVERY_FILE_HASHES`，文件一致为 `PASS`，缺失、额外、不安全或摘要变化为 `FAIL`。接手人是否已验收或签收须有独立凭据。

检查报告中的 `execution_status` 为 `COMPLETED` 时，结合 `evidence_scope` 解读 `assessment_status`，按 `open_items` 回查明细并参考 `next_action`。为 `ERROR` 时本次未能评审，结论为 `NOT_ASSESSED`，先修正输入。
