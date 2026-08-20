"""ReceiveLLC configuration tab — referee system data for the sentry decision node."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout,
    QSpinBox, QDoubleSpinBox, QComboBox, QScrollArea,
)
from PyQt6.QtCore import Qt


class ReceiveLLCTab(QWidget):
    """Tab for configuring ReceiveLLC message fields."""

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

        # Match Info
        grp_match = QGroupBox("比赛信息 / Match Info")
        form = QFormLayout(grp_match)

        gp = QSpinBox()
        gp.setRange(0, 4)
        gp.setValue(4)
        gp.setToolTip("game_progress: 0=未开始, 4=比赛进行中（触发行为树）")
        form.addRow("game_progress", gp)
        self._widgets["game_progress"] = gp

        srt = QSpinBox()
        srt.setRange(0, 420)
        srt.setValue(300)
        form.addRow("stage_remain_time", srt)
        self._widgets["stage_remain_time"] = srt

        rb = QComboBox()
        rb.addItems(["BLUE (0)", "RED (1)"])
        rb.setCurrentIndex(0)
        form.addRow("red_blue", rb)
        self._widgets["red_blue"] = rb
        layout.addWidget(grp_match)

        # HP
        grp_hp = QGroupBox("己方血量 / Self HP")
        form_hp = QFormLayout(grp_hp)
        hp_fields = [
            ("self_hero_hp", "hero_hp", 400),
            ("self_engineer_hp", "engineer_hp", 200),
            ("self_infantry3_hp", "infantry3_hp", 300),
            ("self_infantry4_hp", "infantry4_hp", 300),
            ("self_sentry_hp", "sentry_hp", 400),
            ("self_outpost_hp", "outpost_hp", 1000),
            ("self_base_hp", "base_hp", 5000),
        ]
        for key, label, default in hp_fields:
            sp = QSpinBox()
            sp.setRange(0, 10000)
            sp.setValue(default)
            form_hp.addRow(label, sp)
            self._widgets[key] = sp
        layout.addWidget(grp_hp)

        # Enemy status from referee system
        grp_enemy = QGroupBox("敌方状态 / Enemy Status")
        form_enemy = QFormLayout(grp_enemy)
        enemy_outpost_hp = QSpinBox()
        enemy_outpost_hp.setRange(0, 10000)
        enemy_outpost_hp.setValue(1000)
        form_enemy.addRow("enemy_outpost_hp", enemy_outpost_hp)
        self._widgets["enemy_outpost_hp"] = enemy_outpost_hp

        enemy_invincible = QSpinBox()
        enemy_invincible.setRange(0, 63)
        enemy_invincible.setValue(0)
        enemy_invincible.setToolTip(
            "bit0=信息波，bit1=英雄，bit2=工程，bit3=步兵3，bit4=步兵4，bit5=哨兵"
        )
        form_enemy.addRow("enemy_invincible (bitmask)", enemy_invincible)
        self._widgets["enemy_invincible"] = enemy_invincible
        layout.addWidget(grp_enemy)

        # Sentry Info
        grp_sentry = QGroupBox("哨兵信息 / Sentry Info")
        form_s = QFormLayout(grp_sentry)
        for axis, key in [("x", "self_pose_x"), ("y", "self_pose_y")]:
            dsb = QDoubleSpinBox()
            dsb.setRange(-10.0, 30.0)
            dsb.setDecimals(3)
            dsb.setValue(0.0)
            form_s.addRow(f"self_pose_{axis} (map frame)", dsb)
            self._widgets[key] = dsb

        ba = QSpinBox()
        ba.setRange(0, 1000)
        ba.setValue(300)
        form_s.addRow("bullets_allowance", ba)
        self._widgets["bullets_allowance"] = ba
        layout.addWidget(grp_sentry)

        # Teammate Positions
        grp_tm = QGroupBox("队友位置 / Teammate Pose")
        form_tm = QFormLayout(grp_tm)
        teammate_fields = [
            ("self_hero_pose", "hero_pose"),
            ("self_engineer_pose", "engineer_pose"),
            ("self_infantry3_pose", "infantry3_pose"),
            ("self_infantry4_pose", "infantry4_pose"),
        ]
        for base_key, label in teammate_fields:
            dsb_x = QDoubleSpinBox()
            dsb_x.setRange(-10.0, 30.0)
            dsb_x.setDecimals(3)
            dsb_x.setValue(0.0)
            form_tm.addRow(f"{label} x", dsb_x)
            self._widgets[f"{base_key}_x"] = dsb_x

            dsb_y = QDoubleSpinBox()
            dsb_y.setRange(-10.0, 30.0)
            dsb_y.setDecimals(3)
            dsb_y.setValue(0.0)
            form_tm.addRow(f"{label} y", dsb_y)
            self._widgets[f"{base_key}_y"] = dsb_y
        layout.addWidget(grp_tm)

        # Buffs & Other
        grp_buff = QGroupBox("增益与其它 / Buffs & Others")
        form_b = QFormLayout(grp_buff)
        buff_fields = [
            ("recovery_buff", "recovery_buff"),
            ("defence_buff", "defence_buff"),
            ("defence_debuff", "defence_debuff"),
            ("attack_buff", "attack_buff"),
        ]
        for key, label in buff_fields:
            sp = QSpinBox()
            sp.setRange(-1, 9999)
            sp.setValue(0)
            form_b.addRow(label, sp)
            self._widgets[key] = sp

        rg = QSpinBox()
        rg.setRange(0, 9999)
        rg.setValue(0)
        form_b.addRow("remain_gold", rg)
        self._widgets["remain_gold"] = rg

        si = QSpinBox()
        si.setRange(0, 255)
        si.setValue(0)
        si.setToolTip("bit0=Dart, bit1-2=Fortress")
        form_b.addRow("status_info", si)
        self._widgets["status_info"] = si
        layout.addWidget(grp_buff)

        layout.addStretch()
        scroll.setWidget(container)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def get_config(self) -> dict:
        cfg = {}
        for key, w in self._widgets.items():
            if isinstance(w, QComboBox):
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
            if isinstance(w, QComboBox):
                # Clamp index: some fields may have been stored as 0/1 ints
                idx = int(val)
                idx = max(0, min(idx, w.count() - 1))
                w.setCurrentIndex(idx)
            elif isinstance(w, QDoubleSpinBox):
                w.setValue(float(val))
            elif isinstance(w, QSpinBox):
                w.setValue(int(val))

    def set_pose(self, x: float, y: float):
        """Set self_pose_x/y from external source (e.g. map click)."""
        for key in ("self_pose_x", "self_pose_y"):
            if key in self._widgets:
                self._widgets[key].setValue(x if "x" in key else y)

    def set_field(self, key: str, value):
        """Set a single field value by key (used by rosbag playback)."""
        w = self._widgets.get(key)
        if w is None:
            return
        if isinstance(w, QComboBox):
            idx = int(value)
            w.setCurrentIndex(max(0, min(idx, w.count() - 1)))
        elif isinstance(w, QDoubleSpinBox):
            w.setValue(float(value))
        elif isinstance(w, QSpinBox):
            w.setValue(int(value))
