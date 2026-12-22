"""
砂浴 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「砂浴」标准动作/属性映射为 PLC 节点读写：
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
    id="sand_bath_plc",
    category=["加热、制冷及空气净化与调节设备", "固体浴", "砂浴"],
    description="砂浴 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="砂浴(PLC)",
)
class SandBathPLC(OpcUaClientWithSubscription):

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

    @action(description="设置温度")
    def set_temperature(self, temperature: float = 0.0) -> Dict[str, Any]:
        """设置温度：写入设定值节点 Temperature_Setpoint。"""
        self.set_node_value("Temperature_Setpoint", temperature)
        return {"success": True, "message": "设置温度已下发", "temperature": temperature}

    @action(description="设置升温速率")
    def set_ramp_rate(self, ramp_rate: float = 0.0) -> Dict[str, Any]:
        """设置升温速率：写入设定值节点 Ramp_Rate_Setpoint。"""
        self.set_node_value("Ramp_Rate_Setpoint", ramp_rate)
        return {"success": True, "message": "设置升温速率已下发", "ramp_rate": ramp_rate}

    @action(description="运行倒计时")
    def run_countdown(self) -> Dict[str, Any]:
        """运行倒计时：写 Run_Countdown_Trigger 触发，等待 Run_Countdown_Complete 完成后复位。"""
        logger.info("运行倒计时...")
        try:
            if not self.set_node_value("Run_Countdown_Trigger", True):
                raise ConnectionError("运行倒计时失败：写入触发位失败")
            if not self._wait_until_true("Run_Countdown_Complete", description="运行倒计时完成"):
                raise ValueError("运行倒计时失败：动作未完成")
        finally:
            if not self.set_node_value("Run_Countdown_Trigger", False):
                raise ConnectionError("运行倒计时失败：触发位复位失败")
        if not self._wait_until_false("Run_Countdown_Complete", description="运行倒计时完成复位"):
            raise ValueError("运行倒计时失败：完成状态复位超时")
        return {"success": True, "message": "运行倒计时完成"}

    @action(description="加热启动")
    def start_heating(self) -> Dict[str, Any]:
        """加热启动：写 Start_Heating_Trigger 触发，等待 Start_Heating_Complete 完成后复位。"""
        logger.info("加热启动...")
        try:
            if not self.set_node_value("Start_Heating_Trigger", True):
                raise ConnectionError("加热启动失败：写入触发位失败")
            if not self._wait_until_true("Start_Heating_Complete", description="加热启动完成"):
                raise ValueError("加热启动失败：动作未完成")
        finally:
            if not self.set_node_value("Start_Heating_Trigger", False):
                raise ConnectionError("加热启动失败：触发位复位失败")
        if not self._wait_until_false("Start_Heating_Complete", description="加热启动完成复位"):
            raise ValueError("加热启动失败：完成状态复位超时")
        return {"success": True, "message": "加热启动完成"}

    @action(description="搅拌启动")
    def start_stirring(self) -> Dict[str, Any]:
        """搅拌启动：写 Start_Stirring_Trigger 触发，等待 Start_Stirring_Complete 完成后复位。"""
        logger.info("搅拌启动...")
        try:
            if not self.set_node_value("Start_Stirring_Trigger", True):
                raise ConnectionError("搅拌启动失败：写入触发位失败")
            if not self._wait_until_true("Start_Stirring_Complete", description="搅拌启动完成"):
                raise ValueError("搅拌启动失败：动作未完成")
        finally:
            if not self.set_node_value("Start_Stirring_Trigger", False):
                raise ConnectionError("搅拌启动失败：触发位复位失败")
        if not self._wait_until_false("Start_Stirring_Complete", description="搅拌启动完成复位"):
            raise ValueError("搅拌启动失败：完成状态复位超时")
        return {"success": True, "message": "搅拌启动完成"}

    @action(description="升温速率控制")
    def control_ramp_rate(self) -> Dict[str, Any]:
        """升温速率控制：写 Control_Ramp_Rate_Trigger 触发，等待 Control_Ramp_Rate_Complete 完成后复位。"""
        logger.info("升温速率控制...")
        try:
            if not self.set_node_value("Control_Ramp_Rate_Trigger", True):
                raise ConnectionError("升温速率控制失败：写入触发位失败")
            if not self._wait_until_true("Control_Ramp_Rate_Complete", description="升温速率控制完成"):
                raise ValueError("升温速率控制失败：动作未完成")
        finally:
            if not self.set_node_value("Control_Ramp_Rate_Trigger", False):
                raise ConnectionError("升温速率控制失败：触发位复位失败")
        if not self._wait_until_false("Control_Ramp_Rate_Complete", description="升温速率控制完成复位"):
            raise ValueError("升温速率控制失败：完成状态复位超时")
        return {"success": True, "message": "升温速率控制完成"}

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
    def fault_code(self) -> int:
        """故障代码（读节点 Fault_Code）。"""
        v = self.get_node_value("Fault_Code")
        return v if v is not None else 0

    @property
    @topic_config()
    def current_temperature(self) -> float:
        """实际温度（读节点 Current_Temperature）。"""
        v = self.get_node_value("Current_Temperature")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def stir_speed(self) -> float:
        """搅拌速度（读节点 Stir_Speed）。"""
        v = self.get_node_value("Stir_Speed")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def run_time(self) -> float:
        """运行时间（读节点 Run_Time）。"""
        v = self.get_node_value("Run_Time")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def remaining_time(self) -> float:
        """剩余时间（读节点 Remaining_Time）。"""
        v = self.get_node_value("Remaining_Time")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def preheat_time(self) -> float:
        """预热时间（读节点 Preheat_Time）。"""
        v = self.get_node_value("Preheat_Time")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def holding_time(self) -> float:
        """保温时间（读节点 Holding_Time）。"""
        v = self.get_node_value("Holding_Time")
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
