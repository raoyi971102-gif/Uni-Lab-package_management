"""
PLC(OPC UA) 交互驱动生成器

读取 device_templates_actions.csv 与 instrument_category_paths.csv，为每个设备大类在其包目录下生成
    packages/<id>/<id>/<id>_plc.py
生成的类继承 OpcUaClientWithSubscription，把标准动作/属性映射为 PLC 节点读写，
保留已发布 PLC 驱动的英文节点名。设备包导出工具读取 CSV 中的中文节点：
    - 触发类动作(无参数)：写 <X>触发=True → 等 <X>完成=True → 复位 → 等 <X>完成=False
    - 设定类动作(set_*，单参数)：写 <X>设置 = 值
    - 状态属性：读对应中文命名的状态节点（如 故障 / 设备就绪 / 温度超限报警）

同时把 PLC 方案(节点、交互模式)回写到 device_templates_actions.csv。
"""

import ast
import csv
import json
import os
from collections import OrderedDict
from pathlib import Path

from unilab_package_builder.scaffold import _split_trigger_node

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, "device_templates_actions.csv")
CATEGORY_PATHS_CSV = os.path.join(ROOT, "instrument_category_paths.csv")
PKG_DIR = os.path.join(ROOT, "packages")

PY_DEFAULT = {"float": "0.0", "int": "0", "str": '""', "bool": "False"}


def pascal(name: str) -> str:
    """snake_case → Pascal_Case（用于已有 PLC 设备包的英文节点映射）。"""
    return "_".join(seg.capitalize() for seg in name.split("_"))


def class_name(device_id: str) -> str:
    return "".join(seg.capitalize() for seg in device_id.split("_"))


def _strip_paren(s: str) -> str:
    """剥除中文/英文括号及其内容（用于 PLC 节点派生时清理描述）。"""
    if not s:
        return s
    cuts = [i for i in (s.find("("), s.find("（")) if i >= 0]
    if cuts:
        return s[: min(cuts)].rstrip()
    return s


def plc_node(row_type: str, en: str, param: str, zh: str = "", mode: str = ""):
    """
    返回 (PLC 节点, 交互模式)。

    PLC 节点使用与 OPCUA 通信协议一致的中文命名：
    - 属性(property): 直接用中文描述作为节点名
    - 触发类动作(action, 无 param): 节点表示为 "<X>触发 / <X>完成"
    - 设定类动作(action, 有 param): 节点为 "<X>设置"

    参数中 zh、mode 优先于 en/param 用于派生；若 zh 为空则回退到英文名。
    """
    core = _strip_paren(zh) if zh else en
    if row_type == "property":
        return (zh or en), "读状态"
    if param:  # set_* 设定类动作
        if core.endswith("设置"):
            node = core
        elif core.startswith("设置") and len(core) > 2:
            node = core[2:] + "设置"
        else:
            node = (core or en) + "设置"
        return node, "写设定值"
    # 触发类动作
    if not core:
        core = en
    return f"{core}触发 / {core}完成", "写触发→等完成→复位"


def load_rows():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_category_paths():
    paths = OrderedDict()
    with open(CATEGORY_PATHS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            device_id = row["device_id"].strip()
            path = [part.strip() for part in row["仪器分类路径"].split(" > ") if part.strip()]
            if not device_id or not row["设备大类"].strip() or not path:
                raise ValueError(f"分类路径记录不完整: {row}")
            if device_id in paths:
                raise ValueError(f"分类路径重复: {device_id}")
            paths[device_id] = {"category": row["设备大类"].strip(), "path": path}
    return paths


def group_by_device(rows, category_paths):
    devices = OrderedDict()
    for r in rows:
        did = r["device_id"]
        mapping = category_paths.get(did)
        if mapping is None:
            package_dir = os.path.join(PKG_DIR, did, did)
            if os.path.isdir(package_dir):
                raise ValueError(f"缺少分类路径: {did}")
        elif mapping["category"] != r["设备大类"]:
            raise ValueError(
                f"设备大类不一致: {did}: {r['设备大类']} != {mapping['category']}"
            )
        devices.setdefault(
            did,
            {
                "category": r["设备大类"],
                "category_path": mapping["path"] if mapping else None,
                "actions": [],
                "properties": [],
            },
        )
        item = {
            "en": r["英文名"],
            "desc": r["中文描述"],
            "param": r["参数(名:类型)"].strip(),
            "node": (r.get("PLC节点") or "").strip(),
            "mode": (r.get("交互模式") or "").strip(),
        }
        if r["类型"] == "action":
            devices[did]["actions"].append(item)
        else:
            item["ptype"] = r["参数(名:类型)"].strip() or "str"
            devices[did]["properties"].append(item)
    return devices


def render_action(a):
    en, desc, param = a["en"], a["desc"], a["param"]
    if param:
        pname, ptype = param.split(":")
        default = PY_DEFAULT.get(ptype, "None")
        node = f"{pascal(pname)}_Setpoint"
        return f'''    @action(description="{desc}")
    def {en}(self, {pname}: {ptype} = {default}) -> Dict[str, Any]:
        """{desc}：写入设定值节点 {node}。"""
        self.set_node_value("{node}", {pname})
        return {{"success": True, "message": "{desc}已下发", "{pname}": {pname}}}
'''
    trig_node = f"{pascal(en)}_Trigger"
    done_node = f"{pascal(en)}_Complete"
    return f'''    @action(description="{desc}")
    def {en}(self) -> Dict[str, Any]:
        """{desc}：写 {trig_node} 触发，等待 {done_node} 完成后复位。"""
        logger.info("{desc}...")
        try:
            if not self.set_node_value("{trig_node}", True):
                raise ConnectionError("{desc}失败：写入触发位失败")
            if not self._wait_until_true("{done_node}", description="{desc}完成"):
                raise ValueError("{desc}失败：动作未完成")
        finally:
            if not self.set_node_value("{trig_node}", False):
                raise ConnectionError("{desc}失败：触发位复位失败")
        if not self._wait_until_false("{done_node}", description="{desc}完成复位"):
            raise ValueError("{desc}失败：完成状态复位超时")
        return {{"success": True, "message": "{desc}完成"}}
'''


def render_property(p):
    en, desc, ptype = p["en"], p["desc"], p["ptype"]
    default = PY_DEFAULT.get(ptype, '""')
    node = pascal(en)
    return f'''    @property
    @topic_config()
    def {en}(self) -> {ptype}:
        """{desc}（读节点 {node}）。"""
        v = self.get_node_value("{node}")
        return v if v is not None else {default}
'''


def render_file(device_id, info):
    cat = info["category"]
    category_literal = json.dumps(info["category_path"], ensure_ascii=False)
    cls = class_name(device_id) + "PLC"
    # CSV 还包含导出工具的扩展合同。已发布的 PLC 包保持与直连模板相同的接口。
    template = Path(PKG_DIR) / device_id / device_id / f"{device_id}.py"
    tree = ast.parse(template.read_bytes(), filename=str(template))
    methods = {item.name for item in ast.walk(tree) if isinstance(item, ast.FunctionDef)}
    actions = "\n".join(render_action(a) for a in info["actions"] if a["en"] in methods)
    props = "\n".join(render_property(p) for p in info["properties"] if p["en"] in methods)
    return f'''"""
{cat} — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「{cat}」标准动作/属性映射为 PLC 节点读写：
- 触发类动作：写 <X>_Trigger=True → 等 <X>_Complete=True → 复位 → 等 <X>_Complete=False
- 设定类动作：写 <Param>_Setpoint = 值
- 状态属性：  读对应状态节点
节点均可在设备接入时通过 CSV(NodeId 映射) 注册。
"""

import time
from typing import Any, Dict

from unilabos.registry.decorators import device, action, topic_config
from unilabos.utils.log import logger

from base_opcua_client import OpcUaClientWithSubscription


@device(
    id="{device_id}_plc",
    category={category_literal},
    description="{cat} PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="{cat}(PLC)",
)
class {cls}(OpcUaClientWithSubscription):

    def __init__(
        self,
        url: str,
        csv_path: str = None,
        username: str = None,
        password: str = None,
        use_subscription: bool = True,
        cache_timeout: float = 5.0,
        subscription_interval: int = 500,
        *args,
        **kwargs,
    ):
        super().__init__(
            url=url,
            username=username,
            password=password,
            use_subscription=use_subscription,
            cache_timeout=cache_timeout,
            subscription_interval=subscription_interval,
            *args,
            **kwargs,
        )
        if csv_path:
            self.load_nodes_from_csv(csv_path)

{actions}
{props}
    def _wait_until_true(self, node_name: str, timeout: float = 300.0,
                         interval: float = 0.2, description: str = None) -> bool:
        """等待布尔节点变为 True（强制从服务器读取，避免订阅缓存过期）。"""
        desc = description or node_name
        start = time.time()
        while True:
            if self.get_node_value(node_name, force_read=True):
                return True
            if time.time() - start >= timeout:
                logger.error(f"等待 {{desc}} 超时（{{timeout}}秒，节点 {{node_name}}）")
                return False
            time.sleep(interval)

    def _wait_until_false(self, node_name: str, timeout: float = 300.0,
                          interval: float = 0.2, description: str = None) -> bool:
        """等待布尔节点变为 False（强制从服务器读取）。"""
        desc = description or node_name
        start = time.time()
        while True:
            if not self.get_node_value(node_name, force_read=True):
                return True
            if time.time() - start >= timeout:
                logger.error(f"等待 {{desc}} 超时（{{timeout}}秒，节点 {{node_name}}）")
                return False
            time.sleep(interval)
'''


def write_drivers(devices):
    written = []
    for did, info in devices.items():
        pkg = os.path.join(PKG_DIR, did, did)
        if not os.path.isdir(pkg):
            print(f"跳过（无包目录）: {did}")
            continue
        out = os.path.join(pkg, f"{did}_plc.py")
        with open(out, "w", encoding="utf-8") as f:
            f.write(render_file(did, info))
        written.append(out)
    return written


def prepare_rows(rows):
    """保留明确指定的逻辑节点，按设备检查触发、完成、设定和状态节点。"""
    used = set()
    members = set()
    for row in rows:
        device_id, name = row["device_id"], row["英文名"]
        member = (device_id, name)
        if member in members:
            raise ValueError(f"设备接口重名: {device_id}.{name}")
        members.add(member)
        param = row["参数(名:类型)"].strip()
        derived, mode = plc_node(row["类型"], name, param, zh=row["中文描述"])
        node = (row.get("PLC节点") or "").strip() or derived
        if row["类型"] == "property" and node == derived and (device_id, node) in used:
            node = f"{node}_{name}"
        nodes = (
            _split_trigger_node(node, row["中文描述"])
            if row["类型"] == "action" and not param else (node,)
        )
        for part in nodes:
            if (device_id, part) in used:
                raise ValueError(f"设备节点重名: {device_id}.{name}: {part}")
            used.add((device_id, part))
        row["PLC节点"] = node
        row["交互模式"] = mode


def rewrite_csv(rows):
    fields = ["设备大类", "device_id", "类型", "英文名", "中文描述", "参数(名:类型)", "PLC节点", "交互模式"]
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    rows = load_rows()
    prepare_rows(rows)
    category_paths = load_category_paths()
    devices = group_by_device(rows, category_paths)
    unexpected_paths = set(category_paths) - set(devices)
    if unexpected_paths:
        raise ValueError(f"分类清单存在未知设备: {', '.join(sorted(unexpected_paths))}")
    written = write_drivers(devices)
    rewrite_csv(rows)
    print(f"生成 {len(written)} 个 _plc.py，覆盖 {len(devices)} 个设备大类；CSV 已补充 PLC 方案列。")


if __name__ == "__main__":
    main()
