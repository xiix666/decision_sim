"""Main window: top-level layout wiring all panels and the ROS2 node together."""
import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QPushButton, QStatusBar, QFileDialog, QMessageBox, QLabel,
    QDialog, QFormLayout, QComboBox, QDialogButtonBox,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtGui import QAction, QKeySequence

from .config_panel import ConfigPanel
from .map_panel import MapPanel, MapCanvas
from .output_panel import OutputPanel
from .rosbag_panel import RosbagPanel
from ..config_manager import ConfigManager
from ..rosbag_player import RosbagPlayer, BAG_TOPICS


class EnemyMarkerDialog(QDialog):
    """Dialog to select camera + robot type when right-clicking the map."""

    ROBOT_NAMES = ["英雄 (hero)", "工程 (engineer)", "步兵3 (infantry3)", "步兵4 (infantry4)", "哨兵 (sentry)"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("标记敌方位置")
        self.setMinimumWidth(260)
        layout = QFormLayout(self)

        self._cam = QComboBox()
        self._cam.addItems(["相机1", "相机2", "相机3", "相机4"])
        layout.addRow("选择相机:", self._cam)

        self._robot = QComboBox()
        self._robot.addItems(self.ROBOT_NAMES)
        layout.addRow("选择兵种:", self._robot)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addRow(btns)

    def result(self):
        return (self._cam.currentIndex(), self._robot.currentIndex())


class MapWindow(QMainWindow):
    """Detached fullscreen-capable map window sharing the main canvas."""

    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.setWindowTitle("map_uc — 地图")
        self.setMinimumSize(800, 500)
        self._canvas = canvas
        self.setCentralWidget(self._canvas)
        self._canvas.setMinimumHeight(400)

    def closeEvent(self, event):
        # Reparent canvas back to the main panel
        main = self.parent()
        if main is not None:
            main._map_panel.layout().insertWidget(0, self._canvas)
            main._btn_detach.setText("⛶ 弹出地图")
        super().closeEvent(event)


class MainWindow(QMainWindow):
    """Top-level main window of the Sentry Decision Simulator."""

    def __init__(self, ros_node):
        super().__init__()
        self._ros_node = ros_node
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.timeout.connect(self._update_status_bar)
        self._elapsed_seconds = 0
        self._map_window = None
        self._rosbag_player = RosbagPlayer(ros_node)

        self.setWindowTitle("Sentry Decision Simulator")
        self.setMinimumSize(1600, 950)

        pkg_dir = Path(__file__).resolve().parent.parent.parent
        # Search for map files in multiple locations
        map_img = ""
        map_yaml = ""
        search_dirs = [
            pkg_dir.parent,                                     # decesion_sim/
            pkg_dir.parent / "..",                              # workspace root
            Path.home() / "Desktop" / "decesion_sim",           # common location
            Path("/home") / os.environ.get("USER", "xx") / "Desktop" / "decesion_sim",
        ]
        for d in search_dirs:
            img = str(d / "map_uc.png")
            yml = str(d / "map_uc.yaml")
            if os.path.exists(img) and os.path.exists(yml):
                map_img = img
                map_yaml = yml
                break
        # Fallback: look in share/sentry_simulator/config
        if not map_img:
            try:
                from ament_index_python import get_package_share_directory
                share_dir = get_package_share_directory("sentry_simulator")
                map_img = os.path.join(share_dir, "map_uc.png")
                map_yaml = os.path.join(share_dir, "map_uc.yaml")
            except Exception:
                pass

        self._map_img = map_img
        self._map_yaml = map_yaml
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f6fa;
            }
            QPushButton {
                border-radius: 4px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 600;
                border: 1px solid #c0c4cc;
                background: #ffffff;
                color: #303133;
                min-width: 80px;
            }
            QPushButton:hover {
                border-color: #409eff;
                color: #409eff;
            }
            QPushButton:pressed {
                background: #ecf5ff;
            }
            QPushButton:disabled {
                background: #f5f7fa;
                color: #c0c4cc;
                border-color: #e4e7ed;
            }
            QGroupBox {
                font-weight: 600;
                border: 1px solid #e4e7ed;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 14px;
                background: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                color: #606266;
            }
            QSpinBox, QDoubleSpinBox, QComboBox {
                max-width: 120px;
                border: 1px solid #dcdfe6;
                border-radius: 3px;
                padding: 2px 4px;
                background: #ffffff;
            }
            QSpinBox::down-button, QSpinBox::up-button,
            QDoubleSpinBox::down-button, QDoubleSpinBox::up-button {
                border: none;
                background: transparent;
                width: 14px;
            }
            QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
                border-color: #409eff;
            }
            QComboBox QAbstractItemView {
                background: #ffffff;
                border: 1px solid #dcdfe6;
                selection-background-color: #ecf5ff;
                selection-color: #303133;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                padding: 4px 8px;
                min-height: 22px;
            }
            QComboBox QAbstractItemView::item:hover {
                background: #ecf5ff;
                color: #409eff;
            }
            QComboBox QAbstractItemView::item:selected {
                background: #d9ecff;
                color: #303133;
            }
            QTabWidget::pane {
                border: 1px solid #e4e7ed;
                border-radius: 4px;
                background: #ffffff;
            }
            QTabBar::tab {
                padding: 6px 16px;
                margin-right: 2px;
                border: 1px solid #e4e7ed;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                background: #f5f7fa;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                font-weight: bold;
                border-bottom: 2px solid #409eff;
            }
            QSplitter::handle {
                width: 4px;
                height: 4px;
                background: #e4e7ed;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)

        self._build_ui()
        self._connect_signals()

        last_config_path = os.path.expanduser("~/.sentry_simulator/last_config.json")
        if os.path.exists(last_config_path):
            data = ConfigManager.load_config(last_config_path)
            self._config_panel.set_config(data)
            self._ros_node.update_config(data)
            self._append_log("system", f"Loaded last config: {last_config_path}")

    def _toggle_map_window(self):
        if self._map_window is None or not self._map_window.isVisible():
            # Reparent the real canvas to the popup window
            canvas = self._map_panel._canvas
            self._map_panel.layout().removeWidget(canvas)
            self._map_window = MapWindow(canvas, self)
            self._map_window.setCentralWidget(canvas)
            self._map_window.destroyed.connect(self._on_map_window_closed)
            self._map_window.show()
            self._btn_detach.setText("⛶ 收回地图")
            self._append_log("system", "Map window detached")
        else:
            self._map_window.close()
            self._map_window = None

    def _on_map_window_closed(self):
        if self._map_window is not None:
            canvas = self._map_window._canvas
            self._map_panel.layout().insertWidget(0, canvas)
            self._btn_detach.setText("⛶ 弹出地图")
        self._map_window = None

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(6, 6, 6, 6)
        root_layout.setSpacing(6)

        # Left: config panel + control buttons
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)

        self._config_panel = ConfigPanel()
        left_layout.addWidget(self._config_panel, 1)

        # Buttons in a clean row
        btn_container = QWidget()
        btn_layout = QVBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 4, 0, 0)
        btn_layout.setSpacing(5)

        self._btn_start = QPushButton("▶ 开始发布")
        self._btn_start.setFixedHeight(34)
        self._btn_start.setStyleSheet(
            "QPushButton { background: #409eff; color: white; border-color: #409eff; }"
            "QPushButton:hover { background: #66b1ff; border-color: #66b1ff; color: white; }"
            "QPushButton:pressed { background: #3a8ee6; }"
            "QPushButton:disabled { background: #a0cfff; color: white; border-color: #a0cfff; }"
        )
        self._btn_stop = QPushButton("⏹ 停止发布")
        self._btn_stop.setEnabled(False)
        self._btn_stop.setFixedHeight(34)
        self._btn_stop.setStyleSheet(
            "QPushButton { background: #f56c6c; color: white; border-color: #f56c6c; }"
            "QPushButton:hover { background: #f89898; border-color: #f89898; color: white; }"
            "QPushButton:pressed { background: #e85b5b; }"
            "QPushButton:disabled { background: #fab6b6; color: white; border-color: #fab6b6; }"
        )

        self._btn_save = QPushButton("💾 保存")
        self._btn_load = QPushButton("📂 加载")

        btn_layout.addWidget(self._btn_start)
        btn_layout.addWidget(self._btn_stop)
        btn_layout.addWidget(self._btn_save)
        btn_layout.addWidget(self._btn_load)

        left_layout.addWidget(btn_container)
        left_widget.setMaximumWidth(400)

        # Right: map (top) + output (bottom)
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.setHandleWidth(1)

        self._map_panel = MapPanel(self._map_img, self._map_yaml)
        self._map_panel.setMinimumHeight(480)
        right_splitter.addWidget(self._map_panel)

        # Rosbag control panel (between map and output)
        self._rosbag_panel = RosbagPanel()
        right_splitter.addWidget(self._rosbag_panel)

        self._output_panel = OutputPanel()
        self._output_panel.setMinimumHeight(260)
        right_splitter.addWidget(self._output_panel)

        right_splitter.setStretchFactor(0, 6)
        right_splitter.setStretchFactor(1, 1)
        right_splitter.setStretchFactor(2, 3)

        # Detach button: add to MapPanel's layout
        self._btn_detach = QPushButton("⛶ 弹出地图")
        self._btn_detach.setFixedHeight(26)
        self._btn_detach.setToolTip("弹出/收回独立地图窗口")
        self._btn_detach.setStyleSheet(
            "QPushButton { border-radius: 3px; padding: 2px 10px; font-size: 11px;"
            "background: #f5f7fa; border: 1px solid #dcdfe6; color: #606266; }"
            "QPushButton:hover { background: #ecf5ff; border-color: #409eff; color: #409eff; }"
        )
        self._btn_detach.clicked.connect(self._toggle_map_window)
        self._map_panel.layout().addWidget(self._btn_detach)

        # Main horizontal splitter
        h_splitter = QSplitter(Qt.Orientation.Horizontal)
        h_splitter.addWidget(left_widget)
        h_splitter.addWidget(right_splitter)
        h_splitter.setStretchFactor(0, 3)
        h_splitter.setStretchFactor(1, 8)
        h_splitter.setHandleWidth(1)

        root_layout.addWidget(h_splitter)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("就绪 — 点击「开始发布」启动仿真 | 发布中按 Enter 即时应用修改")
        self._status_label.setStyleSheet("color: #909399;")
        self._status_bar.addWidget(self._status_label)

    def _connect_signals(self):
        self._btn_start.clicked.connect(self._on_start)
        self._btn_stop.clicked.connect(self._on_stop)
        self._btn_save.clicked.connect(self._on_save)
        self._btn_load.clicked.connect(self._on_load)

        ros = self._ros_node
        ros.goal_pose_signal.connect(self._map_panel.plot_goal)
        ros.goal_pose_signal.connect(self._output_panel.on_goal_pose)
        ros.nav_msg_signal.connect(self._output_panel.on_nav_msg)
        ros.status_msg_signal.connect(self._output_panel.on_status_msg)
        ros.nav_feedback_signal.connect(self._output_panel.on_nav_feedback)
        ros.enemy_invincible_signal.connect(self._output_panel.on_enemy_invincible)
        ros.rm_task_signal.connect(self._output_panel.on_rm_task)
        ros.log_signal.connect(self._append_log)

        self._map_panel.map_clicked.connect(self._on_map_clicked)
        self._map_panel.map_right_clicked.connect(self._on_map_right_clicked)
        self._map_panel.enemy_marker_removed.connect(self._on_enemy_marker_removed)

        # Rosbag player signals
        self._rosbag_panel.load_requested.connect(self._on_bag_load)
        self._rosbag_panel.play_requested.connect(self._on_bag_play)
        self._rosbag_panel.pause_requested.connect(self._on_bag_pause)
        self._rosbag_panel.stop_requested.connect(self._on_bag_stop)
        self._rosbag_player.progress_signal.connect(self._rosbag_panel.set_progress)
        self._rosbag_player.status_signal.connect(self._rosbag_panel.set_status)
        self._rosbag_player.finished_signal.connect(self._on_bag_finished)
        self._rosbag_player.msg_signal.connect(self._on_bag_msg)
        self._rosbag_player.error_signal.connect(
            lambda e: QMessageBox.warning(self, "Rosbag 错误", e)
        )

    def _on_map_clicked(self, x: float, y: float):
        """Map left-click → set TF pose (map→base_link) and mark self on map."""
        self._ros_node._tf_broadcaster.update_pose(x, y)
        self._config_panel.other_topics_tab.set_tf_pose(x, y)
        self._map_panel.plot_self_pose(x, y)
        self._apply_live_edit()

    def _on_map_right_clicked(self, x: float, y: float):
        dlg = EnemyMarkerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            cam_idx, robot_idx = dlg.result()
            self._config_panel.camera_tab.set_robot(cam_idx, robot_idx, x, y)
            label = f"cam{cam_idx+1} {['hero','eng','inf3','inf4','sent'][robot_idx]}"
            self._map_panel.add_enemy_marker(x, y, label, cam_idx, robot_idx)
            self._apply_live_edit()
            self._append_log("system", f"Enemy marker: {label} → ({x:.2f}, {y:.2f})")

    def _on_enemy_marker_removed(self, x: float, y: float):
        config = self._config_panel.get_config()
        cameras = config.get("camera", {}).get("cameras", [])
        found = False
        for ci in range(min(4, len(cameras))):
            robots = cameras[ci].get("robots", [])
            for ri in range(min(5, len(robots))):
                r = robots[ri]
                rx, ry = r.get("x", 0.0), r.get("y", 0.0)
                if abs(rx - x) < 0.3 and abs(ry - y) < 0.3 and r.get("id", 0) != 0:
                    self._config_panel.camera_tab.clear_robot(ci, ri)
                    found = True
                    break
            if found:
                break
        if found:
            self._apply_live_edit()
            self._append_log("system", "Enemy marker removed, CameraMsg slot cleared")

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._apply_live_edit()
        else:
            super().keyPressEvent(event)

    def _apply_live_edit(self):
        if not self._ros_node._publishing:
            return
        config = self._config_panel.get_config()
        # Detect user edits to stage_remain_time → reset countdown from new value
        gui_srt = config.get("receive_llc", {}).get("stage_remain_time", None)
        if gui_srt is not None and gui_srt != self._ros_node._countdown_value:
            self._ros_node.reset_countdown(int(gui_srt))
            self._append_log("system", f"Countdown reset to {int(gui_srt)}s")
        self._ros_node.update_config(config)
        tf_cfg = config.get("other_topics", {})
        self._ros_node._tf_broadcaster.update_pose(
            float(tf_cfg.get("tf_pose_x", 0.0)),
            float(tf_cfg.get("tf_pose_y", 0.0)),
        )
        self._append_log("system", "Live config applied (Enter)")

    # ---- Rosbag handlers ----

    def _on_bag_load(self, path: str):
        if self._rosbag_player.load_bag(path):
            self._rosbag_panel.set_loaded(True)
            self._append_log("system", f"Bag loaded: {path}")
        else:
            self._rosbag_panel.set_loaded(False)

    def _on_bag_play(self):
        # Stop normal publishing to avoid conflicts
        if self._ros_node._publishing:
            self._on_stop()
        self._rosbag_player.play()
        self._rosbag_panel.set_playing(True)
        self._append_log("system", "Rosbag playback started")

    def _on_bag_pause(self):
        self._rosbag_player.pause()
        self._rosbag_panel.set_playing(False)

    def _on_bag_stop(self):
        self._rosbag_player.stop()
        self._rosbag_panel.set_playing(False)
        self._rosbag_panel.set_progress(0.0)

    def _on_bag_finished(self):
        self._rosbag_panel.set_playing(False)

    def _on_bag_msg(self, topic: str, msg):
        """Handle a message read from the bag: fill input panels and/or display output."""
        # Output topics → display in output panel + map
        if topic == "/goal_pose":
            x, y = msg.pose.position.x, msg.pose.position.y
            self._map_panel.plot_goal(x, y)
            self._output_panel.on_goal_pose(x, y)
            self._append_log("/goal_pose", f"({x:.3f}, {y:.3f})")
        elif topic == "/nav_pack":
            self._output_panel.on_nav_msg(msg.nav_unable)
            self._append_log("/nav_pack", f"nav_unable={msg.nav_unable}")
        elif topic == "/status_pack":
            self._output_panel.on_status_msg(msg.sentry_stance)
            self._append_log("/status_pack", f"sentry_stance={msg.sentry_stance}")
        elif topic == "/sentry/radar/nav_feedback":
            data = {
                "current_x": msg.current_x, "current_y": msg.current_y,
                "effective_goal_x": msg.effective_goal_x, "effective_goal_y": msg.effective_goal_y,
                "bullets_allowance": msg.bullets_allowance,
                "replanned_by_costmap": msg.replanned_by_costmap,
                "lock_pursuit_ing": msg.lock_pursuit_ing,
                "lock_enemy_id": msg.lock_enemy_id, "time_back": msg.time_back,
                "enemy_count": msg.enemy_count,
            }
            self._output_panel.on_nav_feedback(data)
        elif topic == "/enemy_invincible":
            self._output_panel.on_enemy_invincible(list(msg.enemy_invincible))
        elif topic == "/rm_task":
            self._output_panel.on_rm_task(msg.data)
        # Input topics → fill into config panels (read-only display)
        elif topic == "/receiveLLC_pack":
            self._fill_llc_from_msg(msg)
            # Self pose comes from TF (map→base_link), broadcast from GUI tf_pose
            self._broadcast_tf_and_mark_self()
        elif topic == "/gimbal_camera_topic":
            self._fill_camera_from_msg(msg)
            # Mark detected enemies on the map
            self._plot_camera_enemies(msg)
        elif topic == "/sentry/lock_enemy":
            self._config_panel.other_topics_tab.set_lock_enemy(msg.lock_enemy_id)
        elif topic == "/cmd_vel_base":
            self._config_panel.other_topics_tab.set_cmd_vel(msg.linear.x, msg.linear.y)
        elif topic == "/aim_enable_nav":
            self._config_panel.other_topics_tab.set_aim_enable_nav(msg.data)
        elif topic == "/tf":
            # Extract map→base_link transform and mark self pose
            for tf in msg.transforms:
                if tf.header.frame_id == "map" and tf.child_frame_id == "base_link":
                    x = tf.transform.translation.x
                    y = tf.transform.translation.y
                    self._config_panel.other_topics_tab.set_tf_pose(x, y)
                    self._ros_node._tf_broadcaster.update_pose(x, y)
                    self._ros_node._tf_broadcaster.broadcast()
                    self._map_panel.plot_self_pose(x, y)
                    break

    def _fill_llc_from_msg(self, msg):
        """Fill ReceiveLLC tab fields from a bag message."""
        llc = self._config_panel.llc_tab
        llc.set_field("game_progress", msg.game_progress)
        llc.set_field("stage_remain_time", msg.stage_remain_time)
        llc.set_field("red_blue", msg.red_blue)
        llc.set_field("self_hero_hp", msg.self_hero_hp)
        llc.set_field("self_engineer_hp", msg.self_engineer_hp)
        llc.set_field("self_infantry3_hp", msg.self_infantry3_hp)
        llc.set_field("self_infantry4_hp", msg.self_infantry4_hp)
        llc.set_field("self_sentry_hp", msg.self_sentry_hp)
        llc.set_field("self_outpost_hp", msg.self_outpost_hp)
        llc.set_field("self_base_hp", msg.self_base_hp)
        llc.set_field("enemy_outpost_hp", msg.enemy_outpost_hp)
        llc.set_field("self_pose_x", msg.self_pose_x)
        llc.set_field("self_pose_y", msg.self_pose_y)
        llc.set_field("bullets_allowance", msg.bullets_allowance)
        llc.set_field("self_hero_pose_x", msg.self_hero_pose_x)
        llc.set_field("self_hero_pose_y", msg.self_hero_pose_y)
        llc.set_field("self_engineer_pose_x", msg.self_engineer_pose_x)
        llc.set_field("self_engineer_pose_y", msg.self_engineer_pose_y)
        llc.set_field("self_infantry3_pose_x", msg.self_infantry3_pose_x)
        llc.set_field("self_infantry3_pose_y", msg.self_infantry3_pose_y)
        llc.set_field("self_infantry4_pose_x", msg.self_infantry4_pose_x)
        llc.set_field("self_infantry4_pose_y", msg.self_infantry4_pose_y)
        llc.set_field("remain_gold", msg.remain_gold)
        llc.set_field("recovery_buff", msg.recovery_buff)
        llc.set_field("defence_buff", msg.defence_buff)
        llc.set_field("defence_debuff", msg.defence_debuff)
        llc.set_field("attack_buff", msg.attack_buff)
        llc.set_field("status_info", msg.status_info)
        llc.set_field("enemy_invincible", msg.enemy_invincible)

    def _fill_camera_from_msg(self, msg):
        """Fill Camera tab from a bag CameraMsg."""
        cam_tab = self._config_panel.camera_tab
        id_arrays = [msg.id_1, msg.id_2, msg.id_3, msg.id_4]
        x_arrays = [msg.enemy_pose_1_x, msg.enemy_pose_2_x, msg.enemy_pose_3_x, msg.enemy_pose_4_x]
        y_arrays = [msg.enemy_pose_1_y, msg.enemy_pose_2_y, msg.enemy_pose_3_y, msg.enemy_pose_4_y]
        for ci in range(4):
            for ri in range(5):
                cam_tab.set_robot_value(ci, ri, int(id_arrays[ci][ri]),
                                       float(x_arrays[ci][ri]), float(y_arrays[ci][ri]))

    def _plot_camera_enemies(self, msg):
        """Plot detected enemies from a CameraMsg on the map (orange dots)."""
        id_arrays = [msg.id_1, msg.id_2, msg.id_3, msg.id_4]
        x_arrays = [msg.enemy_pose_1_x, msg.enemy_pose_2_x, msg.enemy_pose_3_x, msg.enemy_pose_4_x]
        y_arrays = [msg.enemy_pose_1_y, msg.enemy_pose_2_y, msg.enemy_pose_3_y, msg.enemy_pose_4_y]
        # Collect unique enemy positions (any camera that detected it)
        seen = {}  # robot_idx -> (x, y)
        for ci in range(4):
            for ri in range(5):
                if id_arrays[ci][ri] != 0:
                    seen[ri] = (float(x_arrays[ci][ri]), float(y_arrays[ci][ri]))
        self._map_panel.plot_camera_enemies(seen)

    def _broadcast_tf_and_mark_self(self):
        """Broadcast TF (map→base_link) from GUI tf_pose and mark self on map.
        Used during rosbag playback (which has no TF) so the self-pose marker
        tracks the same source the decision node uses.
        """
        tf_cfg = self._config_panel.get_config().get("other_topics", {})
        x = float(tf_cfg.get("tf_pose_x", 0.0))
        y = float(tf_cfg.get("tf_pose_y", 0.0))
        self._ros_node._tf_broadcaster.update_pose(x, y)
        self._ros_node._tf_broadcaster.broadcast()
        self._map_panel.plot_self_pose(x, y)

    def _on_start(self):
        config = self._config_panel.get_config()
        self._ros_node.update_config(config)
        tf_cfg = config.get("other_topics", {})
        self._ros_node._tf_broadcaster.update_pose(
            float(tf_cfg.get("tf_pose_x", 0.0)),
            float(tf_cfg.get("tf_pose_y", 0.0)),
        )
        self._ros_node.start_publishing()
        self._btn_start.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._elapsed_seconds = 0
        self._elapsed_timer.start(1000)
        self._status_label.setText("● 发布中...")
        self._status_label.setStyleSheet("color: #67c23a; font-weight: bold;")

    def _on_stop(self):
        self._ros_node.stop_publishing()
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._elapsed_timer.stop()
        self._status_label.setText("○ 已停止")
        self._status_label.setStyleSheet("color: #909399;")

    def _on_save(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存配置", os.path.expanduser("~"), "JSON Files (*.json)"
        )
        if not path:
            return
        config = self._config_panel.get_config()
        if ConfigManager.save_config(config, path):
            self._append_log("system", f"Config saved: {path}")
        else:
            QMessageBox.warning(self, "保存失败", f"无法保存配置到 {path}")

    def _on_load(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "加载配置", os.path.expanduser("~"), "JSON Files (*.json)"
        )
        if not path:
            return
        data = ConfigManager.load_config(path)
        self._config_panel.set_config(data)
        self._ros_node.update_config(data)
        self._append_log("system", f"Config loaded: {path}")

    def _append_log(self, topic: str, message: str):
        self._output_panel.append_log(topic, message)

    def _update_status_bar(self):
        self._elapsed_seconds += 1
        mins, secs = divmod(self._elapsed_seconds, 60)
        self._status_label.setText(
            f"● 发布中 | 运行: {mins:02d}:{secs:02d} | 按 Enter 应用修改"
        )

    def closeEvent(self, event):
        if self._map_window is not None:
            self._map_window.close()
        self._rosbag_player.stop()
        last_path = os.path.expanduser("~/.sentry_simulator/last_config.json")
        config = self._config_panel.get_config()
        ConfigManager.save_config(config, last_path)
        self._ros_node.stop_publishing()
        event.accept()
