# PLC 驱动生成与直连一致性维护 —— 规划文档

## 1. 目标

以 `packages/` 下的**直连驱动模板**（`<id>.py`）为接口基准，参照 `AI4C.py` 的真实
OPC UA 交互范式，为每个设备大类生成 **PLC 驱动**（`<id>_plc.py`）。接口与节点信息由
`device_templates_actions.csv` 维护，仪器分类层级由 `instrument_category_paths.csv` 维护。

核心约束：**PLC 驱动暴露的变量（方法名 / 参数名+类型 / 属性名）**，
使同一套工作流可在「直连」与「PLC」两种实现间无缝切换；同时在 CSV 中建立
「直连变量 ↔ PLC 节点」对照表，并提供校验脚本自动比对、报告不一致项。

## 2. 现状

| 资产                               | 说明                                                                                                                       |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `AI4C.py`                        | 真实参照例。继承`OpcUaClientWithSubscription`，节点交互范式：触发类 `_Trigger`/`_Complete`、设定类写值、状态类读节点 |
| `packages/<id>/<id>/<id>.py`     | 139 个直连模板，`@action` 未实现时抛出 `NotImplementedError`，`@property` 读 `self.data`                                              |
| `packages/<id>/<id>/<id>_plc.py` | 已由生成器产出的 PLC 驱动，方法签名与直连同源                                                                              |
| `device_templates_actions.csv`   | 2749 条设备动作/属性记录，列：`设备大类, device_id, 类型, 英文名, 中文描述, 参数(名:类型), PLC节点, 交互模式`         |
| `instrument_category_paths.csv`  | 139 个设备的完整仪器分类路径，依据飞书“仪器分类”表的父记录链整理                                                        |
| `generate_plc_drivers.py`        | 读两份 CSV 生成`<id>_plc.py`，并回写 `PLC节点`/`交互模式` 两列                                                      |

**仓库内已发布的 PLC 驱动节点命名规则**（`generate_plc_drivers.py`）：

- 属性 → `Pascal_Case(英文名)`，交互模式「读状态」
- 设定类动作（有参数，如 `set_speed`）→ `Pascal_Case(参数名)_Setpoint`，交互模式「写设定值」
- 触发类动作（无参数）→ `Pascal_Case(英文名)_Trigger / _Complete`，交互模式「写触发→等完成→复位」

**导出设备包**使用 CSV 中的中文逻辑节点。触发与完成节点用 ` / ` 分隔，名称中的斜杠保留。
同一设备内的重名属性追加下划线和英文接口名。部署前需对照供应商点表确认 NodeId。
真空离心浓缩仪保留 `vacuum` 真空度属性，启动动作使用 `start_vacuum`，避免属性覆盖同名方法。

## 3. 一致性的三层定义

1. **接口级一致（强约束）**：`<id>_plc.py` 的 action 方法名、参数名与类型、property 名集合，
   必须与 `<id>.py` 完全相同。生成器用 AST 读取直连模板的接口集合，按 CSV 生成对应的 PLC 方法。
2. **节点对照（映射约束）**：CSV 中 `英文名`（直连变量）与 `PLC节点` 构成一一对照表；
   同一 `device_id` 内拆开的触发、完成、设定和状态节点均唯一。
3. **CSV ↔ 代码一致（数据约束）**：已发布设备包保持直连模板的接口范围。CSV 中的扩展接口供 OPC UA 导出工具使用。

## 4. 方案

### 4.1 数据源：接口与分类职责分离

- 直连接口、PLC 驱动和节点对照以 `device_templates_actions.csv` 为准。
- `@device(category=...)` 以 `instrument_category_paths.csv` 为准，按飞书父记录链保存完整有序路径；例如反应釜为“合成制备仪器与设备 > 反应器 > 反应釜”。
- 分类清单依据飞书“仪器分类”表的父记录链整理，生成器校验每个 `device_id` 恰好有一条分类路径。
- 不手改 `<id>_plc.py`（文件头已标注「自动生成，请勿手改」）；一致性由「同源生成」保证。
- 直连变量与 PLC 节点的对照表**内嵌在 CSV**（`英文名` 列 = 直连变量，`PLC节点` 列 = PLC 节点），
  分类层级不重复写入动作明细行。

### 4.2 生成器：对齐 AI4C.py（沿用现有 `generate_plc_drivers.py`）

维持现有确定性生成逻辑，交互范式与 AI4C.py 一致：

- 触发类：`set_node_value(X_Trigger, True)` → `_wait_until_true(X_Complete)` → 复位 → `_wait_until_false(X_Complete)`
- 设定类：`set_node_value(<Param>_Setpoint, 值)`
- 属性：`get_node_value(<Node>)`

生成器保留明确指定的逻辑节点，补齐缺失项，消除重名并回写 CSV。超时或读取失败时仍尝试复位，复位写入失败必须报错。
若命名规则需微调（见第 6 节风险），仅改生成器 + 重跑，不逐个手改成品。

## 5. 执行步骤

1. 确认 CSV 中每个设备的 `英文名`/`参数(名:类型)`/`类型` 准确，作为直连与 PLC 的共同接口定义。
2. 确认 `instrument_category_paths.csv` 覆盖全部 `device_id`，且层级顺序与飞书分类表一致。
3. 运行 `generate_plc_drivers.py`：生成 `<id>_plc.py`，并回写 `PLC节点`/`交互模式`。
4. 抽查若干设备，确认 PLC 方法签名与直连模板一致、分类路径完整、CSV 对照表节点无冲突。
5. 若发现命名冲突或规则偏差，改对应 CSV（数据）或生成器（规则）后重跑第 3 步。

## 6. 风险与注意

- **节点名冲突**：不同直连变量经 `pascal()` 可能映射到同名节点（大小写/分词差异）。
  抽查时留意；如遇冲突，在生成器加消歧规则并重跑。
- **AI4C.py 的复杂交互不可完全模板化**：真实设备有占位检查、多参数、枚举编码、位置索引
  （如 `Robotic_Arm_Target_Position_Code`）等。模板化生成只覆盖「触发/设定/读状态」三种标准范式；
  超出部分标注为需人工对接，不强行生成。
- **直连模板使用 `NotImplementedError` 占位**：一致性针对的是**接口签名**，不涉及方法体行为。
- **不改动 `AI4C.py`**：它是参照真值，只读不写。

## 7. 交付物

- `PLC_GENERATION_PLAN.md`（本文档）
- `instrument_category_paths.csv`（139 个设备的完整分类路径）
- 重新生成的 `<id>_plc.py`（139 个设备）
- 更新后的 `device_templates_actions.csv`（含 `PLC节点`/`交互模式` 对照列）
