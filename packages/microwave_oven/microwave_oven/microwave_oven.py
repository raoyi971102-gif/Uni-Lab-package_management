"""
微波炉 — 标准设备类模板 (Device Class Template)

定义「微波炉」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="microwave_oven",
    category=["加热、制冷及空气净化与调节设备", "恒温箱及类似设备", "高温箱", "微波炉"],
    description="微波炉标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="微波炉",
)
class MicrowaveOven:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "microwave_oven"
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

    @action(description="设置加热时间")
    def set_heating_time(self, heating_time: float = 0.0) -> Dict[str, Any]:
        """
        设置加热时间。

        Args:
            heating_time[加热时间]: 目标加热时间（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置加热模式")
    def set_heating_mode(self, heating_mode: str = "") -> Dict[str, Any]:
        """
        设置加热模式。

        Args:
            heating_mode[加热模式]: 目标加热模式（具体取值由设备型号定义）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置转盘转速")
    def set_turntable_speed(self, turntable_speed: float = 0.0) -> Dict[str, Any]:
        """
        设置转盘转速。

        Args:
            turntable_speed[转盘转速]: 目标转盘转速（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置功率")
    def set_power(self, power: float = 0.0) -> Dict[str, Any]:
        """
        设置功率。

        Args:
            power[功率]: 目标功率（单位依设备量程而定）。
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
    def fault_code(self) -> int:
        """故障代码。"""
        return self.data.get("fault_code", 0)

    @property
    @topic_config()
    def current_run_step(self) -> int:
        """当前运行步骤。"""
        return self.data.get("current_run_step", 0)

    @property
    @topic_config()
    def current_power(self) -> float:
        """实际功率。"""
        return self.data.get("current_power", 0.0)

    @property
    @topic_config()
    def remaining_heating_time(self) -> float:
        """剩余加热时间。"""
        return self.data.get("remaining_heating_time", 0.0)

    @property
    @topic_config()
    def humidity(self) -> float:
        """湿度监测。"""
        return self.data.get("humidity", 0.0)

    @property
    @topic_config()
    def weight(self) -> float:
        """重量检测。"""
        return self.data.get("weight", 0.0)

    @property
    @topic_config()
    def door_state(self) -> int:
        """门状态监测。"""
        return self.data.get("door_state", 0)
