"""
旋转蒸发器 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「旋转蒸发器」标准动作/属性映射为 PLC 节点读写：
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
    id="rotary_evaporator_plc",
    category=["样品处理仪器与设备", "浓缩设备", "旋转蒸发器"],
    description="旋转蒸发器 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="旋转蒸发器(PLC)",
)
class RotaryEvaporatorPLC(OpcUaClientWithSubscription):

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

    @action(description="设置水浴温度")
    def set_water_bath_temp(self, water_bath_temp: float = 0.0) -> Dict[str, Any]:
        """设置水浴温度：写入设定值节点 Water_Bath_Temp_Setpoint。"""
        self.set_node_value("Water_Bath_Temp_Setpoint", water_bath_temp)
        return {"success": True, "message": "设置水浴温度已下发", "water_bath_temp": water_bath_temp}

    @action(description="蒸发")
    def evaporate(self) -> Dict[str, Any]:
        """蒸发：写 Evaporate_Trigger 触发，等待 Evaporate_Complete 完成后复位。"""
        logger.info("蒸发...")
        try:
            if not self.set_node_value("Evaporate_Trigger", True):
                raise ConnectionError("蒸发失败：写入触发位失败")
            if not self._wait_until_true("Evaporate_Complete", description="蒸发完成"):
                raise ValueError("蒸发失败：动作未完成")
        finally:
            if not self.set_node_value("Evaporate_Trigger", False):
                raise ConnectionError("蒸发失败：触发位复位失败")
        if not self._wait_until_false("Evaporate_Complete", description="蒸发完成复位"):
            raise ValueError("蒸发失败：完成状态复位超时")
        return {"success": True, "message": "蒸发完成"}

    @action(description="旋转")
    def rotate(self) -> Dict[str, Any]:
        """旋转：写 Rotate_Trigger 触发，等待 Rotate_Complete 完成后复位。"""
        logger.info("旋转...")
        try:
            if not self.set_node_value("Rotate_Trigger", True):
                raise ConnectionError("旋转失败：写入触发位失败")
            if not self._wait_until_true("Rotate_Complete", description="旋转完成"):
                raise ValueError("旋转失败：动作未完成")
        finally:
            if not self.set_node_value("Rotate_Trigger", False):
                raise ConnectionError("旋转失败：触发位复位失败")
        if not self._wait_until_false("Rotate_Complete", description="旋转完成复位"):
            raise ValueError("旋转失败：完成状态复位超时")
        return {"success": True, "message": "旋转完成"}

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
    def current_water_bath_temp(self) -> float:
        """实际水浴温度（读节点 Current_Water_Bath_Temp）。"""
        v = self.get_node_value("Current_Water_Bath_Temp")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def rotation_speed(self) -> float:
        """旋转转速（读节点 Rotation_Speed）。"""
        v = self.get_node_value("Rotation_Speed")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def vacuum(self) -> float:
        """真空度（读节点 Vacuum）。"""
        v = self.get_node_value("Vacuum")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def condensation_temperature(self) -> float:
        """冷凝温度（读节点 Condensation_Temperature）。"""
        v = self.get_node_value("Condensation_Temperature")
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
