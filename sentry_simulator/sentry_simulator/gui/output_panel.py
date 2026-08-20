"""Output panel: structured display + scrollable log for decision node outputs."""
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QGroupBox, QGridLayout,
    QLabel, QPlainTextEdit, QScrollArea,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class StructuredOutputWidget(QScrollArea):
    """Real-time structured display of latest decision output values, scrollable."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        inner = QWidget()
        layout = QVBoxLayout(inner)

        # Goal pose highlight
        grp_goal = QGroupBox("/goal_pose — Target Point")
        g_layout = QVBoxLayout(grp_goal)
        self._goal_label = QLabel("Waiting...")
        self._goal_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._goal_label.setFont(QFont("monospace", 16, QFont.Weight.Bold))
        self._goal_label.setStyleSheet("QLabel { color: #c0392b; padding: 8px; }")
        g_layout.addWidget(self._goal_label)
        layout.addWidget(grp_goal)

        # Nav + Status
        grp_ns = QGroupBox("Nav & Status")
        grid = QGridLayout(grp_ns)
        grid.addWidget(QLabel("NavMsg.nav_unable:"), 0, 0)
        self._nav_label = QLabel("-")
        grid.addWidget(self._nav_label, 0, 1)
        grid.addWidget(QLabel("StatusMsg.sentry_stance:"), 1, 0)
        self._status_label = QLabel("-")
        grid.addWidget(self._status_label, 1, 1)
        grid.addWidget(QLabel("/rm_task:"), 2, 0)
        self._task_label = QLabel("-")
        grid.addWidget(self._task_label, 2, 1)
        layout.addWidget(grp_ns)

        # NavFeedback
        grp_nf = QGroupBox("/sentry/radar/nav_feedback")
        grid_nf = QGridLayout(grp_nf)
        nf_keys = [
            ("current_x/y", "current"), ("effective_goal_x/y", "effective_goal"),
            ("lock_enemy_id", "lock_enemy_id"), ("lock_pursuit_ing", "lock_pursuit_ing"),
            ("bullets_allowance", "bullets_allowance"),
            ("replanned_by_costmap", "replanned_by_costmap"),
            ("time_back", "time_back"), ("enemy_count", "enemy_count"),
        ]
        self._nf_labels = {}
        for row, (label, key) in enumerate(nf_keys):
            grid_nf.addWidget(QLabel(f"{label}:"), row, 0)
            lbl = QLabel("-")
            grid_nf.addWidget(lbl, row, 1)
            self._nf_labels[key] = lbl
        layout.addWidget(grp_nf)

        # Enemy Invincible
        grp_ei = QGroupBox("/enemy_invincible (7 slots)")
        grid_ei = QGridLayout(grp_ei)
        slot_names = ["hero[0]", "eng[1]", "inf3[2]", "inf4[3]", "sent[4]", "outp[5]", "base[6]"]
        self._ei_labels = []
        for i, name in enumerate(slot_names):
            grid_ei.addWidget(QLabel(name), i // 4, (i % 4) * 2)
            lbl = QLabel("0")
            grid_ei.addWidget(lbl, i // 4, (i % 4) * 2 + 1)
            self._ei_labels.append(lbl)
        layout.addWidget(grp_ei)

        layout.addStretch()
        self.setWidget(inner)

    def set_goal(self, x: float, y: float):
        self._goal_label.setText(f"({x:.3f}, {y:.3f})")

    def set_nav(self, val: int):
        label = "导航(1)" if val == 1 else "不导航(0)"
        self._nav_label.setText(f"{val} ({label})")

    def set_status(self, val: int):
        labels = {1: "进攻姿态", 2: "防御姿态", 3: "移动姿态"}
        self._status_label.setText(f"{val} ({labels.get(val, '未知')})")

    def set_task(self, val: int):
        self._task_label.setText(str(val))

    def set_nav_feedback(self, data: dict):
        self._nf_labels["current"].setText(
            f"({data.get('current_x', 0):.2f}, {data.get('current_y', 0):.2f})")
        self._nf_labels["effective_goal"].setText(
            f"({data.get('effective_goal_x', 0):.2f}, {data.get('effective_goal_y', 0):.2f})")
        self._nf_labels["lock_enemy_id"].setText(str(data.get("lock_enemy_id", 0)))
        self._nf_labels["lock_pursuit_ing"].setText(str(data.get("lock_pursuit_ing", False)))
        self._nf_labels["bullets_allowance"].setText(str(data.get("bullets_allowance", 0)))
        self._nf_labels["replanned_by_costmap"].setText(str(data.get("replanned_by_costmap", False)))
        self._nf_labels["time_back"].setText(str(data.get("time_back", 0)))
        self._nf_labels["enemy_count"].setText(str(data.get("enemy_count", 0)))

    def set_enemy_invincible(self, slots: list):
        for i, val in enumerate(slots):
            if i < len(self._ei_labels):
                self._ei_labels[i].setText(str(val))
                if val != 0:
                    self._ei_labels[i].setStyleSheet("QLabel { color: red; font-weight: bold; }")
                else:
                    self._ei_labels[i].setStyleSheet("")


class LogWidget(QPlainTextEdit):
    """Scrollable log panel with timestamp."""

    MAX_LINES = 5000

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(self.MAX_LINES)
        self.setFont(QFont("monospace", 9))

    def append_log(self, topic: str, message: str):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        text = f"[{ts}] {topic} → {message}"
        self.appendPlainText(text)


class OutputPanel(QTabWidget):
    """Output display panel with structured view and log tabs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._structured = StructuredOutputWidget()
        self._log = LogWidget()

        self.addTab(self._structured, "结构化面板")
        self.addTab(self._log, "实时日志")

    def on_goal_pose(self, x: float, y: float):
        self._structured.set_goal(x, y)

    def on_nav_msg(self, nav_unable: int):
        self._structured.set_nav(nav_unable)

    def on_status_msg(self, stance: int):
        self._structured.set_status(stance)

    def on_nav_feedback(self, data: dict):
        self._structured.set_nav_feedback(data)

    def on_enemy_invincible(self, slots: list):
        self._structured.set_enemy_invincible(slots)

    def on_rm_task(self, task_id: int):
        self._structured.set_task(task_id)

    def append_log(self, topic: str, message: str):
        self._log.append_log(topic, message)
