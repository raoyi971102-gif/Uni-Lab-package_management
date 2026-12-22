"""
抽提萃取设备 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「抽提萃取设备」标准动作/属性映射为 PLC 节点读写：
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
    id="solvent_extractor_plc",
    category=["样品处理仪器与设备", "提取设备", "抽提萃取设备"],
    description="抽提萃取设备 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="抽提萃取设备(PLC)",
)
class SolventExtractorPLC(OpcUaClientWithSubscription):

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

    @action(description="设置运行时间")
    def set_run_time(self, run_time: float = 0.0) -> Dict[str, Any]:
        """设置运行时间：写入设定值节点 Run_Time_Setpoint。"""
        self.set_node_value("Run_Time_Setpoint", run_time)
        return {"success": True, "message": "设置运行时间已下发", "run_time": run_time}

    @action(description="设置加热温度")
    def set_heating_temperature(self, heating_temperature: float = 0.0) -> Dict[str, Any]:
        """设置加热温度：写入设定值节点 Heating_Temperature_Setpoint。"""
        self.set_node_value("Heating_Temperature_Setpoint", heating_temperature)
        return {"success": True, "message": "设置加热温度已下发", "heating_temperature": heating_temperature}

    @action(description="设置冷凝水流量")
    def set_condensate_flow(self, condensate_flow: float = 0.0) -> Dict[str, Any]:
        """设置冷凝水流量：写入设定值节点 Condensate_Flow_Setpoint。"""
        self.set_node_value("Condensate_Flow_Setpoint", condensate_flow)
        return {"success": True, "message": "设置冷凝水流量已下发", "condensate_flow": condensate_flow}

    @action(description="设置回流时间")
    def set_reflux_time(self, reflux_time: float = 0.0) -> Dict[str, Any]:
        """设置回流时间：写入设定值节点 Reflux_Time_Setpoint。"""
        self.set_node_value("Reflux_Time_Setpoint", reflux_time)
        return {"success": True, "message": "设置回流时间已下发", "reflux_time": reflux_time}

    @action(description="运行")
    def run(self) -> Dict[str, Any]:
        """运行：写 Run_Trigger 触发，等待 Run_Complete 完成后复位。"""
        logger.info("运行...")
        try:
            if not self.set_node_value("Run_Trigger", True):
                raise ConnectionError("运行失败：写入触发位失败")
            if not self._wait_until_true("Run_Complete", description="运行完成"):
                raise ValueError("运行失败：动作未完成")
        finally:
            if not self.set_node_value("Run_Trigger", False):
                raise ConnectionError("运行失败：触发位复位失败")
        if not self._wait_until_false("Run_Complete", description="运行完成复位"):
            raise ValueError("运行失败：完成状态复位超时")
        return {"success": True, "message": "运行完成"}

    @action(description="停止")
    def stop(self) -> Dict[str, Any]:
        """停止：写 Stop_Trigger 触发，等待 Stop_Complete 完成后复位。"""
        logger.info("停止...")
        try:
            if not self.set_node_value("Stop_Trigger", True):
                raise ConnectionError("停止失败：写入触发位失败")
            if not self._wait_until_true("Stop_Complete", description="停止完成"):
                raise ValueError("停止失败：动作未完成")
        finally:
            if not self.set_node_value("Stop_Trigger", False):
                raise ConnectionError("停止失败：触发位复位失败")
        if not self._wait_until_false("Stop_Complete", description="停止完成复位"):
            raise ValueError("停止失败：完成状态复位超时")
        return {"success": True, "message": "停止完成"}

    @action(description="复位")
    def reset(self) -> Dict[str, Any]:
        """复位：写 Reset_Trigger 触发，等待 Reset_Complete 完成后复位。"""
        logger.info("复位...")
        try:
            if not self.set_node_value("Reset_Trigger", True):
                raise ConnectionError("复位失败：写入触发位失败")
            if not self._wait_until_true("Reset_Complete", description="复位完成"):
                raise ValueError("复位失败：动作未完成")
        finally:
            if not self.set_node_value("Reset_Trigger", False):
                raise ConnectionError("复位失败：触发位复位失败")
        if not self._wait_until_false("Reset_Complete", description="复位完成复位"):
            raise ValueError("复位失败：完成状态复位超时")
        return {"success": True, "message": "复位完成"}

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
    def heating_state(self) -> bool:
        """加热状态（读节点 Heating_State）。"""
        v = self.get_node_value("Heating_State")
        return v if v is not None else False

    @property
    @topic_config()
    def condensation_state(self) -> bool:
        """冷凝状态（读节点 Condensation_State）。"""
        v = self.get_node_value("Condensation_State")
        return v if v is not None else False

    @property
    @topic_config()
    def reflux_state(self) -> bool:
        """回流状态（读节点 Reflux_State）。"""
        v = self.get_node_value("Reflux_State")
        return v if v is not None else False

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码（读节点 Fault_Code）。"""
        v = self.get_node_value("Fault_Code")
        return v if v is not None else 0

    @property
    @topic_config()
    def current_run_time(self) -> float:
        """实际运行时间（读节点 Current_Run_Time）。"""
        v = self.get_node_value("Current_Run_Time")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_heating_temperature(self) -> float:
        """实际加热温度（读节点 Current_Heating_Temperature）。"""
        v = self.get_node_value("Current_Heating_Temperature")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_condensate_flow(self) -> float:
        """实际冷凝水流量（读节点 Current_Condensate_Flow）。"""
        v = self.get_node_value("Current_Condensate_Flow")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_reflux_time(self) -> float:
        """实际回流时间（读节点 Current_Reflux_Time）。"""
        v = self.get_node_value("Current_Reflux_Time")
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
