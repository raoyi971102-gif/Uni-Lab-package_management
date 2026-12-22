"""
管式反应器 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「管式反应器」标准动作/属性映射为 PLC 节点读写：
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
    id="tubular_reactor_plc",
    category=["合成制备仪器与设备", "反应器", "管式反应器"],
    description="管式反应器 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="管式反应器(PLC)",
)
class TubularReactorPLC(OpcUaClientWithSubscription):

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

    @action(description="设置段1目标温度")
    def set_zone1_target_temp(self, zone1_target_temp: float = 0.0) -> Dict[str, Any]:
        """设置段1目标温度：写入设定值节点 Zone1_Target_Temp_Setpoint。"""
        self.set_node_value("Zone1_Target_Temp_Setpoint", zone1_target_temp)
        return {"success": True, "message": "设置段1目标温度已下发", "zone1_target_temp": zone1_target_temp}

    @action(description="设置段2目标温度")
    def set_zone2_target_temp(self, zone2_target_temp: float = 0.0) -> Dict[str, Any]:
        """设置段2目标温度：写入设定值节点 Zone2_Target_Temp_Setpoint。"""
        self.set_node_value("Zone2_Target_Temp_Setpoint", zone2_target_temp)
        return {"success": True, "message": "设置段2目标温度已下发", "zone2_target_temp": zone2_target_temp}

    @action(description="设置系统背压")
    def set_system_backpressure(self, system_backpressure: int = 0) -> Dict[str, Any]:
        """设置系统背压：写入设定值节点 System_Backpressure_Setpoint。"""
        self.set_node_value("System_Backpressure_Setpoint", system_backpressure)
        return {"success": True, "message": "设置系统背压已下发", "system_backpressure": system_backpressure}

    @action(description="段1控温")
    def control_temp_zone1(self) -> Dict[str, Any]:
        """段1控温：写 Control_Temp_Zone1_Trigger 触发，等待 Control_Temp_Zone1_Complete 完成后复位。"""
        logger.info("段1控温...")
        try:
            if not self.set_node_value("Control_Temp_Zone1_Trigger", True):
                raise ConnectionError("段1控温失败：写入触发位失败")
            if not self._wait_until_true("Control_Temp_Zone1_Complete", description="段1控温完成"):
                raise ValueError("段1控温失败：动作未完成")
        finally:
            if not self.set_node_value("Control_Temp_Zone1_Trigger", False):
                raise ConnectionError("段1控温失败：触发位复位失败")
        if not self._wait_until_false("Control_Temp_Zone1_Complete", description="段1控温完成复位"):
            raise ValueError("段1控温失败：完成状态复位超时")
        return {"success": True, "message": "段1控温完成"}

    @action(description="段2控温")
    def control_temp_zone2(self) -> Dict[str, Any]:
        """段2控温：写 Control_Temp_Zone2_Trigger 触发，等待 Control_Temp_Zone2_Complete 完成后复位。"""
        logger.info("段2控温...")
        try:
            if not self.set_node_value("Control_Temp_Zone2_Trigger", True):
                raise ConnectionError("段2控温失败：写入触发位失败")
            if not self._wait_until_true("Control_Temp_Zone2_Complete", description="段2控温完成"):
                raise ValueError("段2控温失败：动作未完成")
        finally:
            if not self.set_node_value("Control_Temp_Zone2_Trigger", False):
                raise ConnectionError("段2控温失败：触发位复位失败")
        if not self._wait_until_false("Control_Temp_Zone2_Complete", description="段2控温完成复位"):
            raise ValueError("段2控温失败：完成状态复位超时")
        return {"success": True, "message": "段2控温完成"}

    @action(description="进料泵")
    def feed_pump(self) -> Dict[str, Any]:
        """进料泵：写 Feed_Pump_Trigger 触发，等待 Feed_Pump_Complete 完成后复位。"""
        logger.info("进料泵...")
        try:
            if not self.set_node_value("Feed_Pump_Trigger", True):
                raise ConnectionError("进料泵失败：写入触发位失败")
            if not self._wait_until_true("Feed_Pump_Complete", description="进料泵完成"):
                raise ValueError("进料泵失败：动作未完成")
        finally:
            if not self.set_node_value("Feed_Pump_Trigger", False):
                raise ConnectionError("进料泵失败：触发位复位失败")
        if not self._wait_until_false("Feed_Pump_Complete", description="进料泵完成复位"):
            raise ValueError("进料泵失败：完成状态复位超时")
        return {"success": True, "message": "进料泵完成"}

    @action(description="背压阀调节")
    def adjust_backpressure_valve(self) -> Dict[str, Any]:
        """背压阀调节：写 Adjust_Backpressure_Valve_Trigger 触发，等待 Adjust_Backpressure_Valve_Complete 完成后复位。"""
        logger.info("背压阀调节...")
        try:
            if not self.set_node_value("Adjust_Backpressure_Valve_Trigger", True):
                raise ConnectionError("背压阀调节失败：写入触发位失败")
            if not self._wait_until_true("Adjust_Backpressure_Valve_Complete", description="背压阀调节完成"):
                raise ValueError("背压阀调节失败：动作未完成")
        finally:
            if not self.set_node_value("Adjust_Backpressure_Valve_Trigger", False):
                raise ConnectionError("背压阀调节失败：触发位复位失败")
        if not self._wait_until_false("Adjust_Backpressure_Valve_Complete", description="背压阀调节完成复位"):
            raise ValueError("背压阀调节失败：完成状态复位超时")
        return {"success": True, "message": "背压阀调节完成"}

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
    def current_zone_1_temperature(self) -> float:
        """段1实际温度（读节点 Current_Zone_1_Temperature）。"""
        v = self.get_node_value("Current_Zone_1_Temperature")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_zone_2_temperature(self) -> float:
        """段2实际温度（读节点 Current_Zone_2_Temperature）。"""
        v = self.get_node_value("Current_Zone_2_Temperature")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_backpressure(self) -> int:
        """实际背压监测（读节点 Current_Backpressure）。"""
        v = self.get_node_value("Current_Backpressure")
        return v if v is not None else 0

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
