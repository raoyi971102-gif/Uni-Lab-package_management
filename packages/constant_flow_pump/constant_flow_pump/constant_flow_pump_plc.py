"""
恒流泵 — PLC(OPC UA) 交互驱动 (自动生成，请勿手改)

由 generate_plc_drivers.py 依据 device_templates_actions.csv 生成。
继承 OpcUaClientWithSubscription，把「恒流泵」标准动作/属性映射为 PLC 节点读写：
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
    id="constant_flow_pump_plc",
    category=["合成制备仪器与设备", "实验泵", "恒流泵"],
    description="恒流泵 PLC(OPC UA) 交互驱动：动作映射为节点读写。",
    display_name="恒流泵(PLC)",
)
class ConstantFlowPumpPLC(OpcUaClientWithSubscription):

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

    @action(description="设置流量")
    def set_flow(self, flow: float = 0.0) -> Dict[str, Any]:
        """设置流量：写入设定值节点 Flow_Setpoint。"""
        self.set_node_value("Flow_Setpoint", flow)
        return {"success": True, "message": "设置流量已下发", "flow": flow}

    @action(description="设置运行时间")
    def set_run_time(self, run_time: float = 0.0) -> Dict[str, Any]:
        """设置运行时间：写入设定值节点 Run_Time_Setpoint。"""
        self.set_node_value("Run_Time_Setpoint", run_time)
        return {"success": True, "message": "设置运行时间已下发", "run_time": run_time}

    @action(description="流量校准")
    def calibrate_flow(self) -> Dict[str, Any]:
        """流量校准：写 Calibrate_Flow_Trigger 触发，等待 Calibrate_Flow_Complete 完成后复位。"""
        logger.info("流量校准...")
        try:
            if not self.set_node_value("Calibrate_Flow_Trigger", True):
                raise ConnectionError("流量校准失败：写入触发位失败")
            if not self._wait_until_true("Calibrate_Flow_Complete", description="流量校准完成"):
                raise ValueError("流量校准失败：动作未完成")
        finally:
            if not self.set_node_value("Calibrate_Flow_Trigger", False):
                raise ConnectionError("流量校准失败：触发位复位失败")
        if not self._wait_until_false("Calibrate_Flow_Complete", description="流量校准完成复位"):
            raise ValueError("流量校准失败：完成状态复位超时")
        return {"success": True, "message": "流量校准完成"}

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
    def current_flow(self) -> float:
        """当前流量显示（读节点 Current_Flow）。"""
        v = self.get_node_value("Current_Flow")
        return v if v is not None else 0.0

    @property
    @topic_config()
    def cumulative_flow(self) -> float:
        """累计流量显示（读节点 Cumulative_Flow）。"""
        v = self.get_node_value("Cumulative_Flow")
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
