"""
粉碎机 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「粉碎机」标准动作/属性映射为 PLC 节点读写：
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
    id="crusher_plc",
    category=["样品处理仪器与设备", "粉碎设备", "粉碎机"],
    description="粉碎机 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="粉碎机(PLC)",
)
class CrusherPLC(OpcUaClientWithSubscription):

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

    @action(description="初始化")
    def initialize(self) -> Dict[str, Any]:
        """初始化：写 Initialize_Trigger 触发，等待 Initialize_Complete 完成后复位。"""
        logger.info("初始化...")
        try:
            if not self.set_node_value("Initialize_Trigger", True):
                raise ConnectionError("初始化失败：写入触发位失败")
            if not self._wait_until_true("Initialize_Complete", description="初始化完成"):
                raise ValueError("初始化失败：动作未完成")
        finally:
            if not self.set_node_value("Initialize_Trigger", False):
                raise ConnectionError("初始化失败：触发位复位失败")
        if not self._wait_until_false("Initialize_Complete", description="初始化完成复位"):
            raise ValueError("初始化失败：完成状态复位超时")
        return {"success": True, "message": "初始化完成"}

    @action(description="设置运行模式")
    def set_mode(self, mode: str = "") -> Dict[str, Any]:
        """设置运行模式：写入设定值节点 Mode_Setpoint。"""
        self.set_node_value("Mode_Setpoint", mode)
        return {"success": True, "message": "设置运行模式已下发", "mode": mode}

    @action(description="设置转速")
    def set_speed(self, speed: float = 0.0) -> Dict[str, Any]:
        """设置转速：写入设定值节点 Speed_Setpoint。"""
        self.set_node_value("Speed_Setpoint", speed)
        return {"success": True, "message": "设置转速已下发", "speed": speed}

    @action(description="粉碎")
    def crush(self) -> Dict[str, Any]:
        """粉碎：写 Crush_Trigger 触发，等待 Crush_Complete 完成后复位。"""
        logger.info("粉碎...")
        try:
            if not self.set_node_value("Crush_Trigger", True):
                raise ConnectionError("粉碎失败：写入触发位失败")
            if not self._wait_until_true("Crush_Complete", description="粉碎完成"):
                raise ValueError("粉碎失败：动作未完成")
        finally:
            if not self.set_node_value("Crush_Trigger", False):
                raise ConnectionError("粉碎失败：触发位复位失败")
        if not self._wait_until_false("Crush_Complete", description="粉碎完成复位"):
            raise ValueError("粉碎失败：完成状态复位超时")
        return {"success": True, "message": "粉碎完成"}

    @action(description="清料")
    def clear_material(self) -> Dict[str, Any]:
        """清料：写 Clear_Material_Trigger 触发，等待 Clear_Material_Complete 完成后复位。"""
        logger.info("清料...")
        try:
            if not self.set_node_value("Clear_Material_Trigger", True):
                raise ConnectionError("清料失败：写入触发位失败")
            if not self._wait_until_true("Clear_Material_Complete", description="清料完成"):
                raise ValueError("清料失败：动作未完成")
        finally:
            if not self.set_node_value("Clear_Material_Trigger", False):
                raise ConnectionError("清料失败：触发位复位失败")
        if not self._wait_until_false("Clear_Material_Complete", description="清料完成复位"):
            raise ValueError("清料失败：完成状态复位超时")
        return {"success": True, "message": "清料完成"}

    @property
    @topic_config()
    def status(self) -> str:
        """设备运行状态（读节点 Status）。"""
        v = self.get_node_value("Status")
        return v if v is not None else ""

    @property
    @topic_config()
    def fault(self) -> bool:
        """故障（读节点 Fault）。"""
        v = self.get_node_value("Fault")
        return v if v is not None else False

    @property
    @topic_config()
    def idle(self) -> bool:
        """空闲（读节点 Idle）。"""
        v = self.get_node_value("Idle")
        return v if v is not None else False

    @property
    @topic_config()
    def device_ready(self) -> bool:
        """设备就绪（读节点 Device_Ready）。"""
        v = self.get_node_value("Device_Ready")
        return v if v is not None else False

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码（读节点 Fault_Code）。"""
        v = self.get_node_value("Fault_Code")
        return v if v is not None else 0

    @property
    @topic_config()
    def current_speed(self) -> float:
        """实际转速（读节点 Current_Speed）。"""
        v = self.get_node_value("Current_Speed")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def discharge_particle_size(self) -> int:
        """出料粒度（读节点 Discharge_Particle_Size）。"""
        v = self.get_node_value("Discharge_Particle_Size")
        return v if v is not None else 0

    @property
    @topic_config()
    def feeding_speed(self) -> float:
        """进料速度（读节点 Feeding_Speed）。"""
        v = self.get_node_value("Feeding_Speed")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def motor_current(self) -> float:
        """电机电流（读节点 Motor_Current）。"""
        v = self.get_node_value("Motor_Current")
        return v if v is not None else 0.0

    def _wait_until_true(self, node_name: str, timeout: float = 300.0,
                         interval: float = 0.2, description: str = None) -> bool:
        """等待布尔节点变为 True（强制从服务器读取，避免订阅缓存过期）。"""
        desc = description or node_name
        start = time.time()
        while True:
            if self.get_node_value(node_name, force_read=True):
                return True
            if time.time() - start >= timeout:
                logger.error(f"等待 {desc} 超时（{timeout}秒，节点 {node_name}）")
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
                logger.error(f"等待 {desc} 超时（{timeout}秒，节点 {node_name}）")
                return False
            time.sleep(interval)
