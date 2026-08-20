#!/usr/bin/env python3
"""Generate a multi-target test rosbag2 bag for the sentry simulator.

30-second match snippet with MULTIPLE enemy robots detected simultaneously:
- /receiveLLC_pack: game_progress=4, stage_remain_time counting down
- /gimbal_camera_topic: 5 enemy types (hero/eng/inf3/inf4/sentry) moving
                        on different trajectories, detected by different cameras
- /sentry/lock_enemy: switches target over time (hero → infantry3 → sentry)
- /cmd_vel_base: sentry moving

NO decision output topics — those are produced live by the decision node.

Usage:
    source install/setup.bash
    /usr/bin/python3.10 sentry_simulator/scripts/gen_multi_bag.py
"""
import os
import math
import rclpy
from rclpy.serialization import serialize_message
import rosbag2_py
from rosbag2_py import TopicMetadata
from rm_interfaces.msg import (
    ReceiveLLC, CameraMsg, SentryLockEnemy,
)
from geometry_msgs.msg import Twist, TransformStamped
from tf2_msgs.msg import TFMessage
from std_msgs.msg import Int32


# 5 robot types: index 0..4 = hero, engineer, infantry3, infantry4, sentry
# Fixed type IDs used by the decision node
ROBOT_IDS = [1, 2, 3, 4, 7]
ROBOT_NAMES = ["hero", "eng", "inf3", "inf4", "sent"]


def main():
    bag_path = "/tmp/test_multi_bag"
    if os.path.exists(bag_path):
        import shutil
        shutil.rmtree(bag_path)

    storage_options = rosbag2_py.StorageOptions(uri=bag_path, storage_id="sqlite3")
    converter_options = rosbag2_py.ConverterOptions("cdr", "cdr")
    writer = rosbag2_py.SequentialWriter()
    writer.open(storage_options, converter_options)

    topics = [
        ("/receiveLLC_pack", "rm_interfaces/msg/ReceiveLLC"),
        ("/gimbal_camera_topic", "rm_interfaces/msg/CameraMsg"),
        ("/sentry/lock_enemy", "rm_interfaces/msg/SentryLockEnemy"),
        ("/cmd_vel_base", "geometry_msgs/msg/Twist"),
        ("/aim_enable_nav", "std_msgs/msg/Int32"),
        ("/tf", "tf2_msgs/msg/TFMessage"),
    ]
    for name, type_str in topics:
        writer.create_topic(TopicMetadata(
            name=name, type=type_str, serialization_format="cdr"))

    # Enemy trajectories (center_x, center_y, radius, speed, phase)
    # Spread across the map so all 5 show at once
    trajectories = [
        (18.0, 5.0, 2.0, 0.6, 0.0),     # hero — upper right
        (10.0, 6.0, 1.5, 0.4, 1.0),     # engineer — upper center
        (14.0, 0.0, 2.5, 0.8, 2.0),     # infantry3 — center, fast
        (6.0, -3.0, 1.0, 0.3, 3.0),     # infantry4 — lower left
        (20.0, -2.0, 1.8, 0.5, 4.0),    # sentry — lower right
    ]
    # Which camera detects which enemy (cam_idx for each robot_idx)
    # Spread across 4 cameras
    camera_for = [0, 1, 0, 2, 3]  # hero→cam1, eng→cam2, inf3→cam1, inf4→cam3, sent→cam4

    # 30 seconds at 10Hz = 300 frames
    for i in range(300):
        t = i * 0.1  # seconds
        stamp_ns = int(t * 1e9)

        # --- /receiveLLC_pack ---
        llc = ReceiveLLC()
        llc.game_progress = 4
        llc.stage_remain_time = 240 - int(t)
        llc.red_blue = 0
        llc.self_sentry_hp = max(0, 400 - int(t * 2))
        llc.self_hero_hp = 400
        llc.self_engineer_hp = 200
        llc.self_infantry3_hp = 300
        llc.self_infantry4_hp = 300
        llc.self_outpost_hp = 1000
        llc.self_base_hp = 5000
        llc.enemy_outpost_hp = 1000
        llc.enemy_invincible = 0
        llc.bullets_allowance = 300
        llc.self_pose_x = 8.0
        llc.self_pose_y = 1.0
        writer.write("/receiveLLC_pack", serialize_message(llc), stamp_ns)

        aim_enable_nav = Int32()
        aim_enable_nav.data = 0
        writer.write("/aim_enable_nav", serialize_message(aim_enable_nav), stamp_ns)

        # --- /gimbal_camera_topic --- all 5 enemies detected
        cam = CameraMsg()
        cam.header.stamp.sec = int(t)
        cam.header.stamp.nanosec = int((t - int(t)) * 1e9)
        cam.header.frame_id = "map"

        for ri, (cx, cy, r, sp, ph) in enumerate(trajectories):
            ex = cx + r * math.cos(t * sp + ph)
            ey = cy + r * math.sin(t * sp + ph)
            ci = camera_for[ri]
            # Fill the right camera array
            if ci == 0:
                cam.id_1[ri] = ROBOT_IDS[ri]
                cam.enemy_pose_1_x[ri] = ex
                cam.enemy_pose_1_y[ri] = ey
            elif ci == 1:
                cam.id_2[ri] = ROBOT_IDS[ri]
                cam.enemy_pose_2_x[ri] = ex
                cam.enemy_pose_2_y[ri] = ey
            elif ci == 2:
                cam.id_3[ri] = ROBOT_IDS[ri]
                cam.enemy_pose_3_x[ri] = ex
                cam.enemy_pose_3_y[ri] = ey
            elif ci == 3:
                cam.id_4[ri] = ROBOT_IDS[ri]
                cam.enemy_pose_4_x[ri] = ex
                cam.enemy_pose_4_y[ri] = ey
        writer.write("/gimbal_camera_topic", serialize_message(cam), stamp_ns)

        # --- /sentry/lock_enemy --- switch target over time
        le = SentryLockEnemy()
        if t < 10.0:
            le.lock_enemy_id = 1      # hero
        elif t < 20.0:
            le.lock_enemy_id = 3      # infantry3
        else:
            le.lock_enemy_id = 7      # enemy sentry
        writer.write("/sentry/lock_enemy", serialize_message(le), stamp_ns)

        # --- /cmd_vel_base ---
        vel = Twist()
        vel.linear.x = 0.3 * math.sin(t * 0.3)
        vel.linear.y = 0.2 * math.cos(t * 0.3)
        writer.write("/cmd_vel_base", serialize_message(vel), stamp_ns)

        # --- /tf --- sentry (base_link) moving in map frame: a figure-8
        tfm = TFMessage()
        ts = TransformStamped()
        ts.header.stamp.sec = int(t)
        ts.header.stamp.nanosec = int((t - int(t)) * 1e9)
        ts.header.frame_id = "map"
        ts.child_frame_id = "base_link"
        ts.transform.translation.x = 8.0 + 3.0 * math.sin(t * 0.4)
        ts.transform.translation.y = 1.0 + 2.0 * math.sin(t * 0.8)
        ts.transform.rotation.w = 1.0
        tfm.transforms.append(ts)
        writer.write("/tf", serialize_message(tfm), stamp_ns)

    del writer
    print(f"Multi-target bag written to: {bag_path}")
    print(f"Duration: 30s, 300 frames × 5 input topics = 1500 messages")
    print(f"5 enemies moving simultaneously, detected by 4 cameras:")
    print(f"Sentry (base_link) moving in a figure-8 via /tf")
    for ri, name in enumerate(ROBOT_NAMES):
        cx, cy, r, sp, ph = trajectories[ri]
        print(f"  {name} (id={ROBOT_IDS[ri]}): cam{camera_for[ri]+1}, "
              f"orbit center=({cx},{cy}) r={r}")
    print(f"Lock enemy switches: 0-10s hero, 10-20s infantry3, 20-30s sentry")


if __name__ == "__main__":
    main()
