"""
匀浆机 — 标准设备类模板 (Device Class Template)

定义「匀浆机」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="blender_homogenizer",
    category=["样品处理仪器与设备", "混合与分散设备", "匀浆机"],
    description="匀浆机标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="匀浆机",
)
class BlenderHomogenizer:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "blender_homogenizer"
        self.config = config or {}
        self.data: Dict[str, Any] = {"status": "idle"}

    @action(description="初始化")
    def initialize(self) -> Dict[str, Any]:
        """初始化。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置匀浆转速")
    def set_blend_speed(self, blend_speed: float = 0.0) -> Dict[str, Any]:
        """
        设置匀浆转速。

        Args:
            blend_speed[匀浆转速]: 目标匀浆转速（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置匀浆时间")
    def set_blend_time(self, blend_time: float = 0.0) -> Dict[str, Any]:
        """
        设置匀浆时间。

        Args:
            blend_time[匀浆时间]: 目标匀浆时间（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置匀浆模式")
    def set_blend_mode(self, blend_mode: str = "") -> Dict[str, Any]:
        """
        设置匀浆模式。

        Args:
            blend_mode[匀浆模式]: 目标匀浆模式（具体取值由设备型号定义）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置脉冲间隔")
    def set_pulse_interval(self, pulse_interval: float = 0.0) -> Dict[str, Any]:
        """
        设置脉冲间隔。

        Args:
            pulse_interval[脉冲间隔]: 目标脉冲间隔（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置脉冲宽度")
    def set_pulse_width(self, pulse_width: int = 0) -> Dict[str, Any]:
        """
        设置脉冲宽度。

        Args:
            pulse_width[脉冲宽度]: 目标脉冲宽度（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置扭矩限制")
    def set_torque_limit(self, torque_limit: float = 0.0) -> Dict[str, Any]:
        """
        设置扭矩限制。

        Args:
            torque_limit[扭矩限制]: 目标扭矩限制（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置时间")
    def set_time(self, time: float = 0.0) -> Dict[str, Any]:
        """
        设置时间。

        Args:
            time[时间]: 目标时间（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="匀浆")
    def blend(self) -> Dict[str, Any]:
        """匀浆。"""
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
    def safety_lock_state(self) -> bool:
        """安全锁状态。"""
        return self.data.get("safety_lock_state", False)

    @property
    @topic_config()
    def fault_code(self) -> int:
        """故障代码。"""
        return self.data.get("fault_code", 0)

    @property
    @topic_config()
    def current_speed(self) -> float:
        """当前转速显示。"""
        return self.data.get("current_speed", 0.0)

    @property
    @topic_config()
    def current_time(self) -> float:
        """当前时间显示。"""
        return self.data.get("current_time", 0.0)

    @property
    @topic_config()
    def current_torque(self) -> float:
        """当前扭矩显示。"""
        return self.data.get("current_torque", 0.0)
