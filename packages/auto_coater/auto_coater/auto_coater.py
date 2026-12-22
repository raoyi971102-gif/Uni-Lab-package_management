"""
自动涂布机 — 标准设备类模板 (Device Class Template)

定义「自动涂布机」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="auto_coater",
    category=["样品处理仪器与设备", "样品制备设备", "自动涂布机"],
    description="自动涂布机标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="自动涂布机",
)
class AutoCoater:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "auto_coater"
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

    @action(description="设置涂布速度")
    def set_coating_speed(self, coating_speed: float = 0.0) -> Dict[str, Any]:
        """
        设置涂布速度。

        Args:
            coating_speed[涂布速度]: 目标涂布速度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置涂布厚度")
    def set_coating_thickness(self, coating_thickness: float = 0.0) -> Dict[str, Any]:
        """
        设置涂布厚度。

        Args:
            coating_thickness[涂布厚度]: 目标涂布厚度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置涂布宽度")
    def set_coating_width(self, coating_width: int = 0) -> Dict[str, Any]:
        """
        设置涂布宽度。

        Args:
            coating_width[涂布宽度]: 目标涂布宽度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置刮刀压力")
    def set_blade_pressure(self, blade_pressure: float = 0.0) -> Dict[str, Any]:
        """
        设置刮刀压力。

        Args:
            blade_pressure[刮刀压力]: 目标刮刀压力（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置干燥温度")
    def set_drying_temperature(self, drying_temperature: float = 0.0) -> Dict[str, Any]:
        """
        设置干燥温度。

        Args:
            drying_temperature[干燥温度]: 目标干燥温度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置干燥时间")
    def set_drying_time(self, drying_time: float = 0.0) -> Dict[str, Any]:
        """
        设置干燥时间。

        Args:
            drying_time[干燥时间]: 目标干燥时间（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置涂布次数")
    def set_coating_count(self, coating_count: int = 0) -> Dict[str, Any]:
        """
        设置涂布次数。

        Args:
            coating_count[涂布次数]: 目标涂布次数（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置刮刀角度")
    def set_blade_angle(self, blade_angle: float = 0.0) -> Dict[str, Any]:
        """
        设置刮刀角度。

        Args:
            blade_angle[刮刀角度]: 目标刮刀角度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="启动")
    def start(self) -> Dict[str, Any]:
        """启动。"""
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
    def running_completed(self) -> bool:
        """运行完成。"""
        return self.data.get("running_completed", False)

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码。"""
        return self.data.get("fault_code", 0)
