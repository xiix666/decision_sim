"""Rosbag control panel: load/play/pause/stop a rosbag2 bag file."""
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QFileDialog, QSlider, QProgressBar,
)
from PyQt6.QtCore import Qt, pyqtSignal


class RosbagPanel(QWidget):
    """Panel with bag controls and a progress bar."""

    load_requested = pyqtSignal(str)   # bag path
    play_requested = pyqtSignal()
    pause_requested = pyqtSignal()
    stop_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)

        # Top row: load + status
        top = QHBoxLayout()
        self._btn_load = QPushButton("📂 加载 Bag")
        self._btn_load.setFixedHeight(28)
        self._btn_load.clicked.connect(self._on_load)
        top.addWidget(self._btn_load)

        self._label = QLabel("未加载 bag")
        self._label.setStyleSheet("color: #909399; font-size: 11px;")
        top.addWidget(self._label, 1)
        layout.addLayout(top)

        # Controls row
        ctrl = QHBoxLayout()
        self._btn_play = QPushButton("▶ 播放")
        self._btn_play.setFixedHeight(30)
        self._btn_play.setEnabled(False)
        self._btn_play.clicked.connect(self.play_requested.emit)
        ctrl.addWidget(self._btn_play)

        self._btn_pause = QPushButton("⏸ 暂停")
        self._btn_pause.setFixedHeight(30)
        self._btn_pause.setEnabled(False)
        self._btn_pause.clicked.connect(self.pause_requested.emit)
        ctrl.addWidget(self._btn_pause)

        self._btn_stop = QPushButton("⏹ 停止")
        self._btn_stop.setFixedHeight(30)
        self._btn_stop.setEnabled(False)
        self._btn_stop.clicked.connect(self.stop_requested.emit)
        ctrl.addWidget(self._btn_stop)
        layout.addLayout(ctrl)

        # Progress bar
        self._progress = QProgressBar()
        self._progress.setFixedHeight(16)
        self._progress.setTextVisible(True)
        self._progress.setFormat("%p%")
        self._progress.setValue(0)
        layout.addWidget(self._progress)

    def _on_load(self):
        path = QFileDialog.getExistingDirectory(self, "选择 rosbag2 目录", "")
        if path:
            self.load_requested.emit(path)

    def set_status(self, text: str):
        self._label.setText(text)

    def set_progress(self, ratio: float):
        self._progress.setValue(int(ratio * 100))

    def set_loaded(self, loaded: bool):
        self._btn_play.setEnabled(loaded)
        self._btn_stop.setEnabled(loaded)
        self._btn_pause.setEnabled(loaded)

    def set_playing(self, playing: bool):
        self._btn_play.setEnabled(not playing)
        self._btn_pause.setEnabled(playing)
