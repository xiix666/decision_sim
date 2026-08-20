"""CameraMsg configuration tab — 4 cameras × 5 robot types."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QTableWidget,
    QGroupBox, QFormLayout, QDoubleSpinBox, QSpinBox,
    QHeaderView, QAbstractItemView,
)
from PyQt6.QtCore import Qt


ROBOT_TYPES = ["英雄", "工程", "步兵1", "步兵2", "哨兵"]


class CameraTab(QWidget):
    """Tab for configuring CameraMsg (4 cameras, each with 5 robot detections)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._camera_tables = []
        self._speed_x_widgets = []
        self._speed_y_widgets = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        cam_tabs = QTabWidget()
        for cam_idx in range(4):
            table = self._make_camera_table()
            cam_tabs.addTab(table, f"相机{cam_idx + 1}")
            self._camera_tables.append(table)
        layout.addWidget(cam_tabs)

        grp_speed = QGroupBox("敌方速度 (speed_x[5] / speed_y[5], m/s)")
        form = QFormLayout(grp_speed)
        for ri, rtype in enumerate(ROBOT_TYPES):
            dsb_x = QDoubleSpinBox()
            dsb_x.setRange(-20.0, 20.0)
            dsb_x.setDecimals(2)
            dsb_x.setValue(0.0)
            form.addRow(f"{rtype} speed_x", dsb_x)
            self._speed_x_widgets.append(dsb_x)

            dsb_y = QDoubleSpinBox()
            dsb_y.setRange(-20.0, 20.0)
            dsb_y.setDecimals(2)
            dsb_y.setValue(0.0)
            form.addRow(f"{rtype} speed_y", dsb_y)
            self._speed_y_widgets.append(dsb_y)
        layout.addWidget(grp_speed)

    def _make_camera_table(self) -> QTableWidget:
        table = QTableWidget(5, 3)
        table.setHorizontalHeaderLabels(["ID", "X (map, m)", "Y (map, m)"])
        table.setVerticalHeaderLabels(ROBOT_TYPES)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)

        for ri in range(5):
            id_spin = QSpinBox()
            id_spin.setRange(0, 8)
            id_spin.setValue(0)
            table.setCellWidget(ri, 0, id_spin)

            x_spin = QDoubleSpinBox()
            x_spin.setRange(-10.0, 30.0)
            x_spin.setDecimals(3)
            x_spin.setValue(0.0)
            table.setCellWidget(ri, 1, x_spin)

            y_spin = QDoubleSpinBox()
            y_spin.setRange(-10.0, 30.0)
            y_spin.setDecimals(3)
            y_spin.setValue(0.0)
            table.setCellWidget(ri, 2, y_spin)

        return table

    def get_config(self) -> dict:
        cameras = []
        for ci in range(4):
            table = self._camera_tables[ci]
            robots = []
            for ri in range(5):
                id_w = table.cellWidget(ri, 0)
                x_w = table.cellWidget(ri, 1)
                y_w = table.cellWidget(ri, 2)
                robots.append({
                    "id": id_w.value(),
                    "x": x_w.value(),
                    "y": y_w.value(),
                })
            cameras.append({"robots": robots})

        return {
            "cameras": cameras,
            "speed_x": [w.value() for w in self._speed_x_widgets],
            "speed_y": [w.value() for w in self._speed_y_widgets],
        }

    def set_config(self, data: dict):
        cameras = data.get("cameras", [])
        for ci in range(min(4, len(cameras))):
            table = self._camera_tables[ci]
            robots = cameras[ci].get("robots", [])
            for ri in range(min(5, len(robots))):
                r = robots[ri]
                table.cellWidget(ri, 0).setValue(int(r.get("id", 0)))
                table.cellWidget(ri, 1).setValue(float(r.get("x", 0.0)))
                table.cellWidget(ri, 2).setValue(float(r.get("y", 0.0)))

        speed_x = data.get("speed_x", [0.0] * 5)
        speed_y = data.get("speed_y", [0.0] * 5)
        for i in range(5):
            if i < len(speed_x):
                self._speed_x_widgets[i].setValue(float(speed_x[i]))
            if i < len(speed_y):
                self._speed_y_widgets[i].setValue(float(speed_y[i]))

    def set_robot(self, cam_idx: int, robot_idx: int, x: float, y: float):
        """Set a robot's ID and position in a camera slot (e.g. from map right-click)."""
        if cam_idx < 0 or cam_idx >= len(self._camera_tables):
            return
        robot_ids = [1, 2, 3, 4, 7]  # hero, engineer, infantry3, infantry4, sentry
        table = self._camera_tables[cam_idx]
        table.cellWidget(robot_idx, 0).setValue(robot_ids[robot_idx])
        table.cellWidget(robot_idx, 1).setValue(x)
        table.cellWidget(robot_idx, 2).setValue(y)

    def set_robot_value(self, cam_idx: int, robot_idx: int, rid: int, x: float, y: float):
        """Set raw id/x/y in a camera slot (used by rosbag playback)."""
        if cam_idx < 0 or cam_idx >= len(self._camera_tables):
            return
        table = self._camera_tables[cam_idx]
        table.cellWidget(robot_idx, 0).setValue(int(rid))
        table.cellWidget(robot_idx, 1).setValue(float(x))
        table.cellWidget(robot_idx, 2).setValue(float(y))

    def clear_robot(self, cam_idx: int, robot_idx: int):
        """Clear a robot slot (set ID to 0)."""
        if cam_idx < 0 or cam_idx >= len(self._camera_tables):
            return
        table = self._camera_tables[cam_idx]
        table.cellWidget(robot_idx, 0).setValue(0)
        table.cellWidget(robot_idx, 1).setValue(0.0)
        table.cellWidget(robot_idx, 2).setValue(0.0)
