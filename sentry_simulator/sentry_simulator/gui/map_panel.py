"""Map panel: displays map_uc.png as background with goal point overlay."""
import os
import yaml
import numpy as np
from PIL import Image

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib import font_manager
import matplotlib

# Register Chinese font — use font file directly for reliability
_CJK_FONT_FILE = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
if os.path.exists(_CJK_FONT_FILE):
    font_manager.fontManager.addfont(_CJK_FONT_FILE)
    # The font name inside the .ttc is "Noto Sans CJK SC" (or JP/HK/KR)
    # Use the first CJK variant found
    for fp in font_manager.fontManager.ttflist:
        if "Noto Sans CJK" in fp.name and os.path.samefile(fp.fname, _CJK_FONT_FILE):
            _FONT_FAMILY = fp.name
            break
    else:
        _FONT_FAMILY = "Noto Sans CJK SC"
    matplotlib.rcParams["font.family"] = _FONT_FAMILY
    matplotlib.rcParams["axes.unicode_minus"] = False
else:
    _FONT_FAMILY = "sans-serif"


class MapCanvas(FigureCanvasQTAgg):
    """Matplotlib canvas showing the map_uc map with goal point overlay."""

    map_clicked = pyqtSignal(float, float)
    map_right_clicked = pyqtSignal(float, float)
    enemy_marker_removed = pyqtSignal(float, float)

    def __init__(self, map_image_path: str, map_yaml_path: str):
        # Figure size matches the map aspect ratio: 571×321 → ~16:9 landscape
        self.fig = Figure(figsize=(14, 8), dpi=100)
        self.fig.subplots_adjust(left=0.06, right=0.98, top=0.96, bottom=0.08)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setMinimumHeight(400)

        self._goal_point = None
        self._goal_text = None
        self._tf_marker = None
        self._enemy_markers = []  # list of (marker, text, cam_idx, robot_idx)
        self._drag_active = False
        self._drag_start_xy = None

        self._extent = [-3.68, 24.87, -7.96, 8.09]
        if os.path.exists(map_yaml_path):
            try:
                with open(map_yaml_path, "r") as f:
                    yaml_data = yaml.safe_load(f)
                res = float(yaml_data.get("resolution", 0.05))
                ox, oy = yaml_data.get("origin", [-3.68, -7.96, 0.0])[:2]
                if os.path.exists(map_image_path):
                    img = Image.open(map_image_path)
                    w_m = img.width * res
                    h_m = img.height * res
                    self._extent = [ox, ox + w_m, oy, oy + h_m]
            except Exception as e:
                print(f"[MapCanvas] Failed to read map yaml: {e}")

        if os.path.exists(map_image_path):
            try:
                img = Image.open(map_image_path)
                self.ax.imshow(img, extent=self._extent, aspect="equal", origin="upper")
            except Exception as e:
                self.ax.text(0.5, 0.5, f"Map load failed:\n{e}",
                             transform=self.ax.transAxes, ha="center", va="center",
                             fontsize=14, color="red")
        else:
            self.ax.text(0.5, 0.5, f"Map image not found:\n{map_image_path}",
                         transform=self.ax.transAxes, ha="center", va="center",
                         fontsize=14, color="red")

        self.ax.set_xlabel("X (map, m)", fontsize=11)
        self.ax.set_ylabel("Y (map, m)", fontsize=11)
        self.ax.set_title("map_uc — 左键设哨兵位置 | 右键标敌方 | 滚轮缩放 | 中键拖动", fontsize=10, fontweight="bold")
        self.ax.grid(True, alpha=0.25, linestyle="--")
        self.ax.tick_params(labelsize=9)

        # Mark map origin
        self.ax.plot(0, 0, "k+", markersize=14, markeredgewidth=2, zorder=3, alpha=0.6)
        self.ax.annotate("origin (0,0)", (0, 0), textcoords="offset points",
                         xytext=(10, -12), fontsize=8, color="black", alpha=0.6)

        # Mouse events
        self.fig.canvas.mpl_connect("button_press_event", self._on_press)
        self.fig.canvas.mpl_connect("button_release_event", self._on_release)
        self.fig.canvas.mpl_connect("motion_notify_event", self._on_motion)
        self.fig.canvas.mpl_connect("scroll_event", self._on_scroll)

    def _on_press(self, event):
        if event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return
        x, y = float(event.xdata), float(event.ydata)

        if event.button == 2:  # middle button → start drag
            self._drag_active = True
            self._drag_start_xy = (event.x, event.y)
            self.setCursor("closedhand" if hasattr(self, "cursor") else None)

        elif event.button == 3:  # right click
            # Check near existing enemy marker → remove
            for i, (marker, text, cam_idx, robot_idx) in enumerate(self._enemy_markers):
                mx, my = marker.get_data()
                if abs(float(mx[0]) - x) < 0.5 and abs(float(my[0]) - y) < 0.5:
                    marker.remove()
                    text.remove()
                    self._enemy_markers.pop(i)
                    self.draw()
                    self.enemy_marker_removed.emit(x, y)
                    return
            # Otherwise: emit to show dialog, marker drawn after accept
            self.map_right_clicked.emit(x, y)

        elif event.button == 1:  # left → TF pose
            if self._tf_marker:
                self._tf_marker.remove()
            self._tf_marker = self.ax.plot(x, y, "bx", markersize=12, markeredgewidth=2, zorder=4)[0]
            self.draw()
            self.map_clicked.emit(x, y)

    def _on_release(self, event):
        if self._drag_active:
            self._drag_active = False
            self._drag_start_xy = None

    def _on_motion(self, event):
        if not self._drag_active or self._drag_start_xy is None:
            return
        if event.xdata is None or event.ydata is None:
            return
        dx = event.x - self._drag_start_xy[0]
        dy = event.y - self._drag_start_xy[1]
        self._drag_start_xy = (event.x, event.y)
        # Convert screen pixels to data coordinates
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        bbox = self.ax.get_window_extent()
        w_px = bbox.width
        h_px = bbox.height
        if w_px == 0 or h_px == 0:
            return
        dx_data = -dx * (xlim[1] - xlim[0]) / w_px
        dy_data = -dy * (ylim[1] - ylim[0]) / h_px
        self.ax.set_xlim([xlim[0] + dx_data, xlim[1] + dx_data])
        self.ax.set_ylim([ylim[0] + dy_data, ylim[1] + dy_data])
        self.draw()

    def add_enemy_marker(self, x: float, y: float, label: str, cam_idx: int = -1, robot_idx: int = -1):
        """Draw enemy marker (called after dialog accepted)."""
        marker = self.ax.plot(x, y, "g^", markersize=10, zorder=4, alpha=0.85)[0]
        text = self.ax.annotate(f" {label}", (x, y), fontsize=7, color="green",
                                fontweight="bold", zorder=4, alpha=0.85,
                                textcoords="offset points", xytext=(5, 5))
        self._enemy_markers.append((marker, text, cam_idx, robot_idx))
        if len(self._enemy_markers) > 30:
            old_m, old_t, _, _ = self._enemy_markers.pop(0)
            old_m.remove()
            old_t.remove()
        self.draw()

    def _on_scroll(self, event):
        """Scroll to zoom the map (mouse-centered)."""
        if event.inaxes != self.ax:
            return
        if event.button == "up":
            scale = 0.75
        elif event.button == "down":
            scale = 1.0 / 0.75
        else:
            return

        xdata, ydata = event.xdata, event.ydata
        if xdata is None or ydata is None:
            return
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        new_w = (xlim[1] - xlim[0]) * scale
        new_h = (ylim[1] - ylim[0]) * scale
        rx = (xdata - xlim[0]) / (xlim[1] - xlim[0])
        ry = (ydata - ylim[0]) / (ylim[1] - ylim[0])
        self.ax.set_xlim([xdata - rx * new_w, xdata + (1 - rx) * new_w])
        self.ax.set_ylim([ydata - ry * new_h, ydata + (1 - ry) * new_h])
        self.draw()

    def plot_goal(self, x: float, y: float):
        if self._goal_point:
            self._goal_point.remove()
            self._goal_point = None
        if self._goal_text:
            self._goal_text.remove()
            self._goal_text = None

        self._goal_point = self.ax.plot(x, y, "ro", markersize=10, zorder=5)[0]
        self._goal_text = self.ax.annotate(
            f"  ({x:.2f}, {y:.2f})",
            (x, y),
            fontsize=10,
            color="red",
            fontweight="bold",
            zorder=5,
        )
        self.draw()

    def plot_self_pose(self, x: float, y: float):
        """Plot/update the sentry's own position (blue filled circle)."""
        if self._tf_marker:
            self._tf_marker.remove()
        self._tf_marker = self.ax.plot(x, y, "o", color="#1e88e5", markersize=10,
                                       zorder=6, alpha=0.9)[0]
        self.draw()

    def plot_camera_enemies(self, seen: dict):
        """Plot detected enemies from cameras. seen: {robot_idx: (x, y)}.
        Draws orange diamonds, one per detected enemy type.
        """
        # Remove old camera enemy markers
        for m in getattr(self, "_cam_markers", []):
            m.remove()
        self._cam_markers = []
        labels = ["hero", "eng", "inf3", "inf4", "sent"]
        for ri, (x, y) in seen.items():
            if ri >= len(labels):
                continue
            m = self.ax.plot(x, y, "D", color="#ff9800", markersize=9,
                             zorder=5, alpha=0.85)[0]
            t = self.ax.annotate(f" {labels[ri]}", (x, y), fontsize=7,
                                 color="#e65100", fontweight="bold", zorder=5,
                                 textcoords="offset points", xytext=(5, 5))
            self._cam_markers.append(m)
            self._cam_markers.append(t)
        self.draw()


class MapPanel(QWidget):
    """Panel containing the map canvas and coordinate label."""

    map_clicked = pyqtSignal(float, float)
    map_right_clicked = pyqtSignal(float, float)
    enemy_marker_removed = pyqtSignal(float, float)

    def __init__(self, map_image_path: str, map_yaml_path: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._canvas = MapCanvas(map_image_path, map_yaml_path)
        self._canvas.map_clicked.connect(self.map_clicked.emit)
        self._canvas.map_right_clicked.connect(self.map_right_clicked.emit)
        self._canvas.enemy_marker_removed.connect(self.enemy_marker_removed.emit)
        layout.addWidget(self._canvas)

        self._coord_label = QLabel("目标点: 等待 /goal_pose ...")
        self._coord_label.setStyleSheet(
            "QLabel { font-size: 14px; font-weight: bold; color: #c0392b; padding: 4px; }"
        )
        layout.addWidget(self._coord_label)

    def plot_goal(self, x: float, y: float):
        self._canvas.plot_goal(x, y)
        self._coord_label.setText(f"目标点: ({x:.3f}, {y:.3f})")

    def plot_self_pose(self, x: float, y: float):
        """Plot/update sentry own position."""
        self._canvas.plot_self_pose(x, y)

    def plot_camera_enemies(self, seen: dict):
        """Plot detected enemies from cameras."""
        self._canvas.plot_camera_enemies(seen)

    def add_enemy_marker(self, x: float, y: float, label: str, cam_idx: int = -1, robot_idx: int = -1):
        """Draw enemy marker (called from main_window after dialog accept)."""
        self._canvas.add_enemy_marker(x, y, label, cam_idx, robot_idx)
