"""Other topics configuration tab — lock enemy, cmd_vel, hand target, radar, decision, TF."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout,
    QSpinBox, QDoubleSpinBox, QComboBox, QScrollArea,
)
from PyQt6.QtCore import Qt


class OtherTopicsTab(QWidget):
    """Tab for configuring non-ReceiveLLC, non-Camera ROS2 topics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._widgets = {}
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(2, 2, 6, 2)

        # Lock Enemy
        grp_lock = QGroupBox("锁敌目标 (SentryLockEnemy, 20Hz)")
        form = QFormLayout(grp_lock)
        le = QSpinBox()
        le.setRange(0, 8)
        le.setValue(0)
        le.setToolTip("0=未锁敌, 1=英雄, 2=工程, 3=步兵1, 4=步兵2, 6=前哨站, 7=哨兵, 8=基地")
        form.addRow("lock_enemy_id", le)
        self._widgets["lock_enemy_id"] = le
        layout.addWidget(grp_lock)

        # cmd_vel
        grp_vel = QGroupBox("哨兵速度 (cmd_vel_base, 10Hz)")
        form_v = QFormLayout(grp_vel)
        for axis, key in [("x", "cmd_vel_x"), ("y", "cmd_vel_y")]:
            dsb = QDoubleSpinBox()
            dsb.setRange(-10.0, 10.0)
            dsb.setDecimals(3)
            dsb.setValue(0.0)
            form_v.addRow(f"linear.{axis} (m/s)", dsb)
            self._widgets[key] = dsb
        layout.addWidget(grp_vel)

        # Hand Goal (continuous, published at 10Hz)
        grp_hand = QGroupBox("手标点 (goal_pose_op, 10Hz持续)")
        form_h = QFormLayout(grp_hand)
        for axis, key in [("x", "goal_pose_op_x"), ("y", "goal_pose_op_y")]:
            dsb = QDoubleSpinBox()
            dsb.setRange(-10.0, 30.0)
            dsb.setDecimals(3)
            dsb.setValue(0.0)
            form_h.addRow(f"手标 {axis}", dsb)
            self._widgets[key] = dsb
        layout.addWidget(grp_hand)

        # Radar Goal (continuous, published at 10Hz)
        grp_radar = QGroupBox("雷达目标 (RadarProposedNavGoal, 10Hz持续)")
        form_r = QFormLayout(grp_radar)
        for axis, key in [("x", "radar_goal_x"), ("y", "radar_goal_y")]:
            dsb = QDoubleSpinBox()
            dsb.setRange(-10.0, 30.0)
            dsb.setDecimals(3)
            dsb.setValue(0.0)
            form_r.addRow(f"radar_goal_{axis}", dsb)
            self._widgets[key] = dsb
        tg = QSpinBox()
        tg.setRange(0, 999999)
        tg.setValue(0)
        form_r.addRow("time_go", tg)
        self._widgets["time_go"] = tg
        st = QSpinBox()
        st.setRange(-1, 3)
        st.setValue(-1)
        st.setToolTip("-1=未指定, 1=进攻, 2=防御, 3=移动")
        form_r.addRow("radar_advice_stance", st)
        self._widgets["radar_advice_stance"] = st
        layout.addWidget(grp_radar)

        # Decision Change
        grp_dec = QGroupBox("决策模式 (decision_change)")
        form_d = QFormLayout(grp_dec)
        dc = QComboBox()
        dc.addItems(["Defense (2)", "Offense (1)"])
        dc.setCurrentIndex(0)
        form_d.addRow("decision_change", dc)
        self._widgets["decision_change"] = dc
        layout.addWidget(grp_dec)

        # Auto-aim navigation permission
        grp_aim = QGroupBox("自瞄导航 (/aim_enable_nav, 10Hz)")
        form_aim = QFormLayout(grp_aim)
        aim_enable_nav = QComboBox()
        aim_enable_nav.addItems(["0", "1"])
        aim_enable_nav.setCurrentIndex(0)
        form_aim.addRow("aim_enable_nav", aim_enable_nav)
        self._widgets["aim_enable_nav"] = aim_enable_nav
        layout.addWidget(grp_aim)

        # TF Pose
        grp_tf = QGroupBox("TF 哨兵位姿 (base_link→map, 10Hz)")
        form_tf = QFormLayout(grp_tf)
        for axis, key in [("x", "tf_pose_x"), ("y", "tf_pose_y")]:
            dsb = QDoubleSpinBox()
            dsb.setRange(-10.0, 30.0)
            dsb.setDecimals(3)
            dsb.setValue(0.0)
            form_tf.addRow(f"TF pose {axis}", dsb)
            self._widgets[key] = dsb
        layout.addWidget(grp_tf)

        layout.addStretch()
        scroll.setWidget(container)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def get_config(self) -> dict:
        cfg = {}
        for key, w in self._widgets.items():
            if isinstance(w, QComboBox) and key == "decision_change":
                cfg[key] = 2 - w.currentIndex()
            elif isinstance(w, QComboBox):
                cfg[key] = w.currentIndex()
            elif isinstance(w, QDoubleSpinBox):
                cfg[key] = w.value()
            elif isinstance(w, QSpinBox):
                cfg[key] = w.value()
        return cfg

    def set_config(self, data: dict):
        for key, w in self._widgets.items():
            if key not in data:
                continue
            val = data[key]
            if isinstance(w, QComboBox) and key == "decision_change":
                w.setCurrentIndex(0 if int(val) == 2 else 1)
            elif isinstance(w, QComboBox):
                w.setCurrentIndex(int(val))
            elif isinstance(w, QDoubleSpinBox):
                w.setValue(float(val))
            elif isinstance(w, QSpinBox):
                w.setValue(int(val))

    def set_tf_pose(self, x: float, y: float):
        """Set TF pose fields from external source (e.g. map click)."""
        for key in ("tf_pose_x", "tf_pose_y"):
            if key in self._widgets:
                self._widgets[key].setValue(x if "x" in key else y)

    def set_lock_enemy(self, lock_id: int):
        """Set lock_enemy_id from external source (e.g. rosbag)."""
        w = self._widgets.get("lock_enemy_id")
        if w is not None:
            w.setValue(int(lock_id))

    def set_cmd_vel(self, vx: float, vy: float):
        """Set cmd_vel from external source (e.g. rosbag)."""
        wx = self._widgets.get("cmd_vel_x")
        wy = self._widgets.get("cmd_vel_y")
        if wx is not None:
            wx.setValue(float(vx))
        if wy is not None:
            wy.setValue(float(vy))

    def set_aim_enable_nav(self, value: int):
        """Set /aim_enable_nav from external input such as rosbag playback."""
        w = self._widgets.get("aim_enable_nav")
        if w is not None:
            w.setCurrentIndex(1 if int(value) == 1 else 0)
