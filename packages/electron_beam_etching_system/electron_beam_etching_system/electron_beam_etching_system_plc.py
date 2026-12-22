"""
电子束刻蚀系统 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「电子束刻蚀系统」标准动作/属性映射为 PLC 节点读写：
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
    id="electron_beam_etching_system_plc",
    category=["样品处理仪器与设备", "表面处理设备", "电子束刻蚀系统"],
    description="电子束刻蚀系统 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="电子束刻蚀系统(PLC)",
)
class ElectronBeamEtchingSystemPLC(OpcUaClientWithSubscription):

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

    @action(description="设置刻蚀功率")
    def set_etching_power(self, etching_power: float = 0.0) -> Dict[str, Any]:
        """设置刻蚀功率：写入设定值节点 Etching_Power_Setpoint。"""
        self.set_node_value("Etching_Power_Setpoint", etching_power)
        return {"success": True, "message": "设置刻蚀功率已下发", "etching_power": etching_power}

    @action(description="设置真空度")
    def set_vacuum(self, vacuum: float = 0.0) -> Dict[str, Any]:
        """设置真空度：写入设定值节点 Vacuum_Setpoint。"""
        self.set_node_value("Vacuum_Setpoint", vacuum)
        return {"success": True, "message": "设置真空度已下发", "vacuum": vacuum}

    @action(description="设置刻蚀时间")
    def set_etching_time(self, etching_time: float = 0.0) -> Dict[str, Any]:
        """设置刻蚀时间：写入设定值节点 Etching_Time_Setpoint。"""
        self.set_node_value("Etching_Time_Setpoint", etching_time)
        return {"success": True, "message": "设置刻蚀时间已下发", "etching_time": etching_time}

    @action(description="设置样品台温度")
    def set_sample_stage_temp(self, sample_stage_temp: float = 0.0) -> Dict[str, Any]:
        """设置样品台温度：写入设定值节点 Sample_Stage_Temp_Setpoint。"""
        self.set_node_value("Sample_Stage_Temp_Setpoint", sample_stage_temp)
        return {"success": True, "message": "设置样品台温度已下发", "sample_stage_temp": sample_stage_temp}

    @action(description="设置刻蚀深度")
    def set_etching_depth(self, etching_depth: float = 0.0) -> Dict[str, Any]:
        """设置刻蚀深度：写入设定值节点 Etching_Depth_Setpoint。"""
        self.set_node_value("Etching_Depth_Setpoint", etching_depth)
        return {"success": True, "message": "设置刻蚀深度已下发", "etching_depth": etching_depth}

    @action(description="刻蚀")
    def etch(self) -> Dict[str, Any]:
        """刻蚀：写 Etch_Trigger 触发，等待 Etch_Complete 完成后复位。"""
        logger.info("刻蚀...")
        try:
            if not self.set_node_value("Etch_Trigger", True):
                raise ConnectionError("刻蚀失败：写入触发位失败")
            if not self._wait_until_true("Etch_Complete", description="刻蚀完成"):
                raise ValueError("刻蚀失败：动作未完成")
        finally:
            if not self.set_node_value("Etch_Trigger", False):
                raise ConnectionError("刻蚀失败：触发位复位失败")
        if not self._wait_until_false("Etch_Complete", description="刻蚀完成复位"):
            raise ValueError("刻蚀失败：完成状态复位超时")
        return {"success": True, "message": "刻蚀完成"}

    @action(description="等离子体")
    def plasma(self) -> Dict[str, Any]:
        """等离子体：写 Plasma_Trigger 触发，等待 Plasma_Complete 完成后复位。"""
        logger.info("等离子体...")
        try:
            if not self.set_node_value("Plasma_Trigger", True):
                raise ConnectionError("等离子体失败：写入触发位失败")
            if not self._wait_until_true("Plasma_Complete", description="等离子体完成"):
                raise ValueError("等离子体失败：动作未完成")
        finally:
            if not self.set_node_value("Plasma_Trigger", False):
                raise ConnectionError("等离子体失败：触发位复位失败")
        if not self._wait_until_false("Plasma_Complete", description="等离子体完成复位"):
            raise ValueError("等离子体失败：完成状态复位超时")
        return {"success": True, "message": "等离子体完成"}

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
    def vacuum_system_running(self) -> bool:
        """真空系统运行（读节点 Vacuum_System_Running）。"""
        v = self.get_node_value("Vacuum_System_Running")
        return v if v is not None else False

    @property
    @topic_config()
    def gas_supply_state(self) -> bool:
        """气体供应状态（读节点 Gas_Supply_State）。"""
        v = self.get_node_value("Gas_Supply_State")
        return v if v is not None else False

    @property
    @topic_config()
    def sample_stage_moving_state(self) -> bool:
        """样品台移动状态（读节点 Sample_Stage_Moving_State）。"""
        v = self.get_node_value("Sample_Stage_Moving_State")
        return v if v is not None else False

    @property
    @topic_config()
    def shield_door_off_state(self) -> bool:
        """屏蔽门关闭状态（读节点 Shield_Door_Off_State）。"""
        v = self.get_node_value("Shield_Door_Off_State")
        return v if v is not None else False

    @property
    @topic_config()
    def power_stable_state(self) -> bool:
        """功率稳定状态（读节点 Power_Stable_State）。"""
        v = self.get_node_value("Power_Stable_State")
        return v if v is not None else False

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码（读节点 Fault_Code）。"""
        v = self.get_node_value("Fault_Code")
        return v if v is not None else 0

    @property
    @topic_config()
    def current_power(self) -> float:
        """实际功率检测（读节点 Current_Power）。"""
        v = self.get_node_value("Current_Power")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def current_vacuum(self) -> float:
        """实际真空度检测（读节点 Current_Vacuum）。"""
        v = self.get_node_value("Current_Vacuum")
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
