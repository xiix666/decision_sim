#!/usr/bin/env python3
"""Entry point for the Sentry Decision Simulator."""
import sys
import os
import threading

import rclpy
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from .ros2_node import SimulatorROSNode
from .gui.main_window import MainWindow


def main():
    """Main entry point: initializes Qt, rclpy, creates and shows the main window."""
    # High-DPI is enabled by default in Qt6; these attributes are PyQt6 >= 6.1 only
    try:
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    except AttributeError:
        pass
    try:
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    except AttributeError:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("Sentry Decision Simulator")

    try:
        rclpy.init(args=sys.argv)
    except Exception as e:
        QMessageBox.critical(
            None, "ROS2 初始化失败",
            f"无法初始化 rclpy:\n{e}\n\n请确保已 source ROS2 环境并编译 rm_interfaces。"
        )
        return 1

    ros_node = SimulatorROSNode()

    spin_thread = threading.Thread(target=rclpy.spin, args=(ros_node,), daemon=True)
    spin_thread.start()

    window = MainWindow(ros_node)
    window.show()

    exit_code = app.exec()

    rclpy.shutdown()
    spin_thread.join(timeout=2.0)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
