"""
超临界萃取设备 — 标准设备类模板 (Device Class Template)

定义「超临界萃取设备」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="supercritical_extractor",
    category=["样品处理仪器与设备", "提取设备", "超临界萃取设备"],
    description="超临界萃取设备标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="超临界萃取设备",
)
class SupercriticalExtractor:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "supercritical_extractor"
        self.config = config or {}
        self.data: Dict[str, Any] = {"status": "idle"}

    @action(description="初始化")
    def initialize(self) -> Dict[str, Any]:
        """初始化。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置运行模式")
    def set_mode(self, mode: str = "") -> Dict[str, Any]:
        """
        设置运行模式。

        Args:
            mode[运行模式]: 目标运行模式（具体取值由设备型号定义）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置运行时间")
    def set_run_time(self, run_time: float = 0.0) -> Dict[str, Any]:
        """
        设置运行时间。

        Args:
            run_time[运行时间]: 目标运行时间（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置萃取压力")
    def set_extraction_pressure(self, extraction_pressure: float = 0.0) -> Dict[str, Any]:
        """
        设置萃取压力。

        Args:
            extraction_pressure[萃取压力]: 目标萃取压力（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置萃取温度")
    def set_extraction_temperature(self, extraction_temperature: float = 0.0) -> Dict[str, Any]:
        """
        设置萃取温度。

        Args:
            extraction_temperature[萃取温度]: 目标萃取温度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置CO2流量")
    def set_co2_flow(self, co2_flow: float = 0.0) -> Dict[str, Any]:
        """
        设置CO2流量。

        Args:
            co2_flow[CO2流量]: 目标CO2流量（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置分离压力")
    def set_separation_pressure(self, separation_pressure: float = 0.0) -> Dict[str, Any]:
        """
        设置分离压力。

        Args:
            separation_pressure[分离压力]: 目标分离压力（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="运行")
    def run(self) -> Dict[str, Any]:
        """运行。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="停止")
    def stop(self) -> Dict[str, Any]:
        """停止。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="复位")
    def reset(self) -> Dict[str, Any]:
        """复位。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @property
    @topic_config()
    def status(self) -> str:
        """设备运行状态。"""
        return self.data.get("status", "idle")

    @property
    @topic_config()
    def fault(self) -> bool:
        """故障。"""
        return self.data.get("fault", False)

    @property
    @topic_config()
    def idle(self) -> bool:
        """空闲。"""
        return self.data.get("idle", False)

    @property
    @topic_config()
    def device_ready(self) -> bool:
        """设备就绪。"""
        return self.data.get("device_ready", False)

    @property
    @topic_config()
    def pressure_protection_state(self) -> bool:
        """压力保护状态。"""
        return self.data.get("pressure_protection_state", False)

    @property
    @topic_config()
    def temperature_protection_state(self) -> bool:
        """温度保护状态。"""
        return self.data.get("temperature_protection_state", False)

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码。"""
        return self.data.get("fault_code", 0)

    @property
    @topic_config()
    def current_run_time(self) -> float:
        """实际运行时间。"""
        return self.data.get("current_run_time", 0.0)

    @property
    @topic_config()
    def current_extraction_pressure(self) -> float:
        """实际萃取压力。"""
        return self.data.get("current_extraction_pressure", 0.0)

    @property
    @topic_config()
    def current_extraction_temperature(self) -> float:
        """实际萃取温度。"""
        return self.data.get("current_extraction_temperature", 0.0)

    @property
    @topic_config()
    def current_co2_flow(self) -> float:
        """实际CO2流量。"""
        return self.data.get("current_co2_flow", 0.0)

    @property
    @topic_config()
    def current_separation_pressure(self) -> float:
        """实际分离压力。"""
        return self.data.get("current_separation_pressure", 0.0)
