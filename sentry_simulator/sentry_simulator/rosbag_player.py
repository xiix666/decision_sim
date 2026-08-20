"""Rosbag player: reads messages from a bag and publishes them at the original timestamps."""
import threading
import time
import os

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, HistoryPolicy
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
import rosbag2_py
from PyQt6.QtCore import QObject, pyqtSignal


# Topic → (msg_type_string, publisher_factory)
# Only topics the simulator cares about (inputs + outputs for display)
BAG_TOPICS = {
    "/receiveLLC_pack": "rm_interfaces/msg/ReceiveLLC",
    "/gimbal_camera_topic": "rm_interfaces/msg/CameraMsg",
    "/sentry/lock_enemy": "rm_interfaces/msg/SentryLockEnemy",
    "/cmd_vel_base": "geometry_msgs/msg/Twist",
    "/goal_pose_op": "geometry_msgs/msg/PoseStamped",
    "/radar/sentry/proposed_goal": "rm_interfaces/msg/RadarProposedNavGoal",
    "/decision_change": "std_msgs/msg/Int32",
    "/aim_enable_nav": "std_msgs/msg/Int32",
    "/goal_pose": "geometry_msgs/msg/PoseStamped",
    "/nav_pack": "rm_interfaces/msg/NavMsg",
    "/status_pack": "rm_interfaces/msg/StatusMsg",
    "/sentry/radar/nav_feedback": "rm_interfaces/msg/SentryNavFeedback",
    "/enemy_invincible": "rm_interfaces/msg/EnemyInvincible",
    "/rm_task": "std_msgs/msg/Int32",
    "/tf": "tf2_msgs/msg/TFMessage",
}


class RosbagPlayer(QObject):
    """Reads a rosbag2 bag file and republishes messages in real time.

    Emits:
      - progress_signal(float): 0..1 playback progress
      - finished_signal(): playback finished
      - msg_signal(str, object): (topic, deserialized_msg) for GUI display
      - error_signal(str): error message
    """

    progress_signal = pyqtSignal(float)
    finished_signal = pyqtSignal()
    msg_signal = pyqtSignal(str, object)
    error_signal = pyqtSignal(str)
    status_signal = pyqtSignal(str)  # human-readable status

    def __init__(self, node: Node):
        super().__init__()
        self._node = node
        self._reader = None
        self._thread = None
        self._stop_flag = threading.Event()
        self._pause_flag = threading.Event()
        self._rate = 1.0
        self._bag_path = ""
        self._publishers = {}
        self._total_messages = 0
        self._played = 0
        self._setup_publishers()

    def _setup_publishers(self):
        qos = QoSProfile(depth=10, history=HistoryPolicy.KEEP_LAST)
        for topic, type_str in BAG_TOPICS.items():
            try:
                msg_type = get_message(type_str)
                self._publishers[topic] = self._node.create_publisher(msg_type, topic, qos)
            except Exception as e:
                print(f"[RosbagPlayer] Failed to create publisher for {topic}: {e}")

    def load_bag(self, bag_path: str) -> bool:
        """Open the bag and return True on success."""
        if not os.path.exists(bag_path):
            self.error_signal.emit(f"Bag not found: {bag_path}")
            return False
        try:
            self._bag_path = bag_path
            # Count messages via metadata
            info = rosbag2_py.Info()
            metadata = info.read_metadata(bag_path, "")
            self._total_messages = metadata.message_count
            self.status_signal.emit(f"Loaded: {os.path.basename(bag_path)} ({self._total_messages} msgs)")
            return True
        except Exception as e:
            self.error_signal.emit(f"Failed to load bag: {e}")
            return False

    def play(self):
        """Start playback in a background thread."""
        if not self._bag_path:
            self.error_signal.emit("No bag loaded")
            return
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_flag.clear()
        self._pause_flag.clear()
        self._played = 0
        self._thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._thread.start()

    def _playback_loop(self):
        try:
            storage_options = rosbag2_py.StorageOptions(uri=self._bag_path, storage_id="")
            converter_options = rosbag2_py.ConverterOptions(
                input_serialization_format="cdr", output_serialization_format="cdr"
            )
            reader = rosbag2_py.SequentialReader()
            reader.open(storage_options, converter_options)

            # Build topic → type map
            topic_types = {}
            for t in reader.get_all_topics_and_types():
                topic_types[t.name] = t.type

            first_stamp_ns = None
            prev_stamp_ns = None

            while not self._stop_flag.is_set():
                # Handle pause
                while self._pause_flag.is_set() and not self._stop_flag.is_set():
                    time.sleep(0.05)
                if self._stop_flag.is_set():
                    break

                try:
                    has_next = reader.has_next()
                except Exception:
                    break
                if not has_next:
                    break

                topic, data, stamp_ns = reader.read_next()

                # Wait for wall-clock time to match the bag timestamp
                if prev_stamp_ns is not None:
                    delta_ns = stamp_ns - prev_stamp_ns
                    if delta_ns > 0:
                        sleep_s = (delta_ns / 1e9) / self._rate
                        # Sleep in small increments to allow pause/stop responsiveness
                        end = time.monotonic() + sleep_s
                        while time.monotonic() < end:
                            if self._stop_flag.is_set():
                                break
                            while self._pause_flag.is_set() and not self._stop_flag.is_set():
                                time.sleep(0.02)
                            time.sleep(0.01)
                prev_stamp_ns = stamp_ns

                # Deserialize and publish
                type_str = topic_types.get(topic, None)
                if type_str is None:
                    continue
                try:
                    msg_type = get_message(type_str)
                    msg = deserialize_message(data, msg_type)
                except Exception:
                    continue

                pub = self._publishers.get(topic)
                if pub is not None:
                    try:
                        pub.publish(msg)
                    except Exception as e:
                        print(f"[RosbagPlayer] publish failed {topic}: {e}")

                self._played += 1
                self.msg_signal.emit(topic, msg)
                if self._total_messages > 0:
                    self.progress_signal.emit(self._played / self._total_messages)

            self.status_signal.emit("Playback finished" if not self._stop_flag.is_set() else "Stopped")
        except Exception as e:
            self.error_signal.emit(f"Playback error: {e}")
        finally:
            self.finished_signal.emit()

    def pause(self):
        self._pause_flag.set()
        self.status_signal.emit("Paused")

    def resume(self):
        self._pause_flag.clear()
        self.status_signal.emit("Playing")

    def stop(self):
        self._stop_flag.set()
        self._pause_flag.clear()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def set_rate(self, rate: float):
        self._rate = max(0.1, min(rate, 5.0))

    def is_playing(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and not self._pause_flag.is_set()

    def is_paused(self) -> bool:
        return self._pause_flag.is_set()
