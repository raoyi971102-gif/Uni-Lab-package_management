"""
微通道反应器 — 标准设备类模板 (Device Class Template)

定义「微通道反应器」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="microchannel_reactor",
    category=["合成制备仪器与设备", "反应器", "微通道反应器"],
    description="微通道反应器标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="微通道反应器",
)
class MicrochannelReactor:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "microchannel_reactor"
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

    @action(description="设置混合比例")
    def set_mix_ratio(self, mix_ratio: float = 0.0) -> Dict[str, Any]:
        """
        设置混合比例。

        Args:
            mix_ratio[混合比例]: 目标混合比例（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="泵A启动")
    def start_pump_a(self) -> Dict[str, Any]:
        """泵A启动。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="泵B启动")
    def start_pump_b(self) -> Dict[str, Any]:
        """泵B启动。"""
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
    def module_1_temperature(self) -> float:
        """模块1温度。"""
        return self.data.get("module_1_temperature", 0.0)

    @property
    @topic_config()
    def module_2_temperature(self) -> float:
        """模块2温度。"""
        return self.data.get("module_2_temperature", 0.0)
