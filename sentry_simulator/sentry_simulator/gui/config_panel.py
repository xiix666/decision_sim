"""Config panel container: holds the three config tabs in a QTabWidget."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTabWidget

from .widgets.receive_llc_tab import ReceiveLLCTab
from .widgets.camera_tab import CameraTab
from .widgets.other_topics_tab import OtherTopicsTab


class ConfigPanel(QWidget):
    """Configuration panel with three tabs for all simulator inputs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._tabs = QTabWidget()
        self._llc_tab = ReceiveLLCTab()
        self._camera_tab = CameraTab()
        self._other_tab = OtherTopicsTab()

        self._tabs.addTab(self._llc_tab, "裁判数据")
        self._tabs.addTab(self._camera_tab, "相机数据")
        self._tabs.addTab(self._other_tab, "其他话题")

        layout.addWidget(self._tabs)

    @property
    def other_topics_tab(self) -> OtherTopicsTab:
        return self._other_tab

    @property
    def llc_tab(self) -> ReceiveLLCTab:
        return self._llc_tab

    @property
    def camera_tab(self):
        return self._camera_tab

    def get_config(self) -> dict:
        return {
            "receive_llc": self._llc_tab.get_config(),
            "camera": self._camera_tab.get_config(),
            "other_topics": self._other_tab.get_config(),
        }

    def set_config(self, data: dict):
        self._llc_tab.set_config(data.get("receive_llc", {}))
        self._camera_tab.set_config(data.get("camera", {}))
        self._other_tab.set_config(data.get("other_topics", {}))
