"""
注射泵 — 标准设备类模板 (Device Class Template)

定义「注射泵」这一设备大类的标准动作(action)与状态属性(property)。
同一大类下不同品牌的设备都应实现这套统一接口，使一套工作流可跨品牌控制整类设备。

注意: 本文件只定义标准接口, 未实现动作会抛出 NotImplementedError。真实实现由各品牌驱动继承/对接。
来源: 电气通讯协议标准化 device_action_spec.json
"""

from typing import Any, Dict, Optional

from unilabos.registry.decorators import device, action, topic_config


@device(
    id="syringe_pump",
    category=["合成制备仪器与设备", "实验泵", "注射泵"],
    description="注射泵标准接口：同一大类跨品牌统一的动作与参数。",
    display_name="注射泵",
)
class SyringePump:

    def __init__(self, device_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None, **kwargs):
        """
        初始化设备。

        Args:
            device_id[设备ID]: 设备实例 ID。
            config[设备配置]: 设备启动配置。
        """
        self.device_id = device_id or "syringe_pump"
        self.config = config or {}
        self.data: Dict[str, Any] = {"status": "idle"}

    @action(description="初始化")
    def initialize(self) -> Dict[str, Any]:
        """初始化。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置绝对位置")
    def set_position(self, position: float = 0.0) -> Dict[str, Any]:
        """
        设置绝对位置。

        Args:
            position[绝对位置]: 目标绝对位置（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置抽液位置")
    def set_aspirate_position(self, aspirate_position: float = 0.0) -> Dict[str, Any]:
        """
        设置抽液位置。

        Args:
            aspirate_position[抽液位置]: 目标抽液位置（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="设置排液位置")
    def set_dispense_position(self, dispense_position: float = 0.0) -> Dict[str, Any]:
        """
        设置排液位置。

        Args:
            dispense_position[排液位置]: 目标排液位置（单位依设备量程而定）。
        """
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="绝对控制")
    def move_absolute(self) -> Dict[str, Any]:
        """绝对控制。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="抽液")
    def aspirate(self) -> Dict[str, Any]:
        """抽液。"""
        raise NotImplementedError("请在设备包中实现该动作")

    @action(description="排液")
    def dispense(self) -> Dict[str, Any]:
        """排液。"""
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
    def fault_code(self) -> int:
        """故障代码。"""
        return self.data.get("fault_code", 0)

    @property
    @topic_config()
    def current_position(self) -> float:
        """当前位置显示。"""
        return self.data.get("current_position", 0.0)
