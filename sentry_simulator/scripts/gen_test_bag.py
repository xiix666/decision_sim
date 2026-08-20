#!/usr/bin/env python3
"""Generate a test rosbag2 bag for the sentry simulator.

Simulates a 20-second match snippet containing ONLY the input topics
that the decision node consumes (the ones configurable in the left panel):
- /receiveLLC_pack
- /gimbal_camera_topic
- /sentry/lock_enemy
- /cmd_vel_base
- /goal_pose_op
- /radar/sentry/proposed_goal
- /decision_change
- /aim_enable_nav

NO decision output topics are recorded — those are produced live by the
decision node during playback, so you can compare them against expectations.

Usage:
    source install/setup.bash
    /usr/bin/python3.10 sentry_simulator/scripts/gen_test_bag.py
"""
import os
import math
import rclpy
from rclpy.serialization import serialize_message
import rosbag2_py
from rosbag2_py import TopicMetadata
from rm_interfaces.msg import (
    ReceiveLLC, CameraMsg, SentryLockEnemy, RadarProposedNavGoal,
)
from geometry_msgs.msg import PoseStamped, Twist
from std_msgs.msg import Int32


def main():
    bag_path = "/tmp/test_sentry_bag"
    if os.path.exists(bag_path):
        import shutil
        shutil.rmtree(bag_path)

    storage_options = rosbag2_py.StorageOptions(uri=bag_path, storage_id="sqlite3")
    converter_options = rosbag2_py.ConverterOptions("cdr", "cdr")
    writer = rosbag2_py.SequentialWriter()
    writer.open(storage_options, converter_options)

    # ONLY input topics (left panel)
    topics = [
        ("/receiveLLC_pack", "rm_interfaces/msg/ReceiveLLC"),
        ("/gimbal_camera_topic", "rm_interfaces/msg/CameraMsg"),
        ("/sentry/lock_enemy", "rm_interfaces/msg/SentryLockEnemy"),
        ("/cmd_vel_base", "geometry_msgs/msg/Twist"),
        ("/aim_enable_nav", "std_msgs/msg/Int32"),
    ]
    for name, type_str in topics:
        writer.create_topic(TopicMetadata(
            name=name, type=type_str, serialization_format="cdr"))

    # 20 seconds at 10Hz = 200 frames
    for i in range(200):
        t = i * 0.1  # seconds
        stamp_ns = int(t * 1e9)

        # --- /receiveLLC_pack ---
        llc = ReceiveLLC()
        llc.game_progress = 4
        llc.stage_remain_time = 200 - int(t)
        llc.red_blue = 0
        llc.self_sentry_hp = max(0, 400 - int(t * 5))  # HP drops over time
        llc.self_hero_hp = 400
        llc.self_engineer_hp = 200
        llc.self_infantry3_hp = 300
        llc.self_infantry4_hp = 300
        llc.self_outpost_hp = 1000
        llc.self_base_hp = 5000
        llc.enemy_outpost_hp = 1000
        llc.enemy_invincible = 0
        llc.bullets_allowance = 300
        llc.self_pose_x = 5.0 + 0.05 * i  # sentry moving right
        llc.self_pose_y = 2.0
        writer.write("/receiveLLC_pack", serialize_message(llc), stamp_ns)

        aim_enable_nav = Int32()
        aim_enable_nav.data = 0
        writer.write("/aim_enable_nav", serialize_message(aim_enable_nav), stamp_ns)

        # --- /gimbal_camera_topic ---
        cam = CameraMsg()
        cam.header.stamp.sec = int(t)
        cam.header.stamp.nanosec = int((t - int(t)) * 1e9)
        cam.header.frame_id = "map"
        # Camera 1 detects enemy hero moving in a circle after t=5s
        if t >= 5.0:
            cam.id_1[0] = 1  # hero
            cam.enemy_pose_1_x[0] = 15.0 + 3.0 * math.cos(t * 0.5)
            cam.enemy_pose_1_y[0] = 5.0 + 3.0 * math.sin(t * 0.5)
        writer.write("/gimbal_camera_topic", serialize_message(cam), stamp_ns)

        # --- /sentry/lock_enemy --- lock hero at t=8s
        le = SentryLockEnemy()
        le.lock_enemy_id = 1 if t >= 8.0 else 0
        writer.write("/sentry/lock_enemy", serialize_message(le), stamp_ns)

        # --- /cmd_vel_base --- sentry moving
        vel = Twist()
        vel.linear.x = 0.5  # constant rightward
        vel.linear.y = 0.0
        writer.write("/cmd_vel_base", serialize_message(vel), stamp_ns)

    del writer
    print(f"Test bag written to: {bag_path}")
    print(f"Duration: 20s, 200 frames × 4 input topics = 800 messages")
    print(f"Topics (inputs only): /receiveLLC_pack, /gimbal_camera_topic, "
          f"/sentry/lock_enemy, /cmd_vel_base")
    print(f"Load it in the simulator's Rosbag panel, then run the decision node "
          f"to see its /goal_pose output.")


if __name__ == "__main__":
    main()
