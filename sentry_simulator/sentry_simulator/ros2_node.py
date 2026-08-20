"""ROS2 communication node: publishes all upstream topics, subscribes to all downstream topics."""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from geometry_msgs.msg import PoseStamped, Twist
from std_msgs.msg import Int32
from rm_interfaces.msg import (
    ReceiveLLC,
    CameraMsg,
    NavMsg,
    StatusMsg,
    SentryLockEnemy,
    SentryNavFeedback,
    EnemyInvincible,
    RadarProposedNavGoal,
)
from PyQt6.QtCore import QObject, pyqtSignal

from .tf_broadcaster import TFBroadcaster


class SimulatorROSNode(Node, QObject):
    """ROS2 node that bridges GUI config ↔ ROS2 topics for the sentry simulator."""

    goal_pose_signal = pyqtSignal(float, float)
    nav_msg_signal = pyqtSignal(int)
    status_msg_signal = pyqtSignal(int)
    nav_feedback_signal = pyqtSignal(dict)
    enemy_invincible_signal = pyqtSignal(list)
    rm_task_signal = pyqtSignal(int)
    log_signal = pyqtSignal(str, str)

    def __init__(self):
        Node.__init__(self, "sentry_simulator")
        QObject.__init__(self)
        self._publishing = False
        self._config = {}
        self._countdown_running = False
        self._countdown_value = 300
        self._countdown_last_tick = 0.0  # seconds from get_clock()
        self._setup_publishers()
        self._setup_subscribers()
        self._tf_broadcaster = TFBroadcaster(self)

        self._timer_10hz = self.create_timer(0.1, self._publish_periodic_10hz)
        self._timer_20hz = self.create_timer(0.05, self._publish_lock_enemy)
        self._timer_10hz.cancel()
        self._timer_20hz.cancel()

    def _setup_publishers(self):
        qos10 = QoSProfile(depth=10, history=HistoryPolicy.KEEP_LAST)
        qos20 = QoSProfile(
            depth=20,
            history=HistoryPolicy.KEEP_LAST,
            reliability=ReliabilityPolicy.BEST_EFFORT,
        )
        self._pub_llc = self.create_publisher(ReceiveLLC, "/receiveLLC_pack", qos10)
        self._pub_camera = self.create_publisher(CameraMsg, "/gimbal_camera_topic", qos10)
        self._pub_lock_enemy = self.create_publisher(SentryLockEnemy, "/sentry/lock_enemy", qos20)
        self._pub_cmd_vel = self.create_publisher(Twist, "/cmd_vel_base", qos10)
        self._pub_goal_op = self.create_publisher(PoseStamped, "/goal_pose_op", qos10)
        self._pub_radar = self.create_publisher(RadarProposedNavGoal, "/radar/sentry/proposed_goal", qos10)
        self._pub_decision = self.create_publisher(Int32, "/decision_change", qos10)
        self._pub_aim_enable_nav = self.create_publisher(Int32, "/aim_enable_nav", qos10)

    def _setup_subscribers(self):
        self._sub_goal_pose = self.create_subscription(
            PoseStamped, "/goal_pose", self._on_goal_pose, 10
        )
        self._sub_nav_msg = self.create_subscription(
            NavMsg, "/nav_pack", self._on_nav_msg, 10
        )
        self._sub_status_msg = self.create_subscription(
            StatusMsg, "/status_pack", self._on_status_msg, 10
        )
        self._sub_nav_feedback = self.create_subscription(
            SentryNavFeedback, "/sentry/radar/nav_feedback", self._on_nav_feedback, 10
        )
        self._sub_enemy_invincible = self.create_subscription(
            EnemyInvincible, "/enemy_invincible", self._on_enemy_invincible, 10
        )
        self._sub_rm_task = self.create_subscription(
            Int32, "/rm_task", self._on_rm_task, 10
        )

    def update_config(self, data: dict):
        self._config = data

    def start_publishing(self):
        self._publishing = True
        self._timer_10hz.reset()
        self._timer_20hz.reset()
        # Start countdown from GUI value
        cfg = self._config.get("receive_llc", {})
        self._countdown_value = cfg.get("stage_remain_time", 300)
        self._countdown_last_tick = self.get_clock().now().nanoseconds * 1e-9
        self._countdown_running = True
        self.log_signal.emit("system", "Publishing STARTED")

    def stop_publishing(self):
        self._publishing = False
        self._timer_10hz.cancel()
        self._timer_20hz.cancel()
        self._countdown_running = False
        self.log_signal.emit("system", "Publishing STOPPED")

    def update_countdown_initial(self, seconds: int):
        """Set the countdown start value (called when user changes stage_remain_time)."""
        self._countdown_value = int(seconds)

    def reset_countdown(self, seconds: int):
        """Reset the countdown to a new value and restart the wall-clock reference."""
        self._countdown_value = int(seconds)
        self._countdown_last_tick = self.get_clock().now().nanoseconds * 1e-9

    def _publish_periodic_10hz(self):
        if not self._publishing:
            return
        self._publish_receive_llc()
        self._publish_camera()
        self._publish_cmd_vel()
        self._publish_goal_pose_op()
        self._publish_radar_goal()
        self._publish_decision_change()
        self._publish_aim_enable_nav()
        self._tf_broadcaster.broadcast()

    def _publish_receive_llc(self):
        cfg = self._config.get("receive_llc", {})
        msg = ReceiveLLC()

        # Countdown: decrement stage_remain_time by wall-clock seconds
        now_s = self.get_clock().now().nanoseconds * 1e-9
        if self._countdown_running:
            elapsed = now_s - self._countdown_last_tick
            decrement = int(elapsed)  # whole seconds passed
            if decrement > 0:
                self._countdown_value = max(0, self._countdown_value - decrement)
                self._countdown_last_tick += float(decrement)
            msg.stage_remain_time = self._countdown_value
        else:
            msg.stage_remain_time = cfg.get("stage_remain_time", 300)

        msg.game_progress = cfg.get("game_progress", 4)
        msg.red_blue = cfg.get("red_blue", 0)
        msg.self_hero_hp = cfg.get("self_hero_hp", 400)
        msg.self_engineer_hp = cfg.get("self_engineer_hp", 200)
        msg.self_infantry3_hp = cfg.get("self_infantry3_hp", 300)
        msg.self_infantry4_hp = cfg.get("self_infantry4_hp", 300)
        msg.self_sentry_hp = cfg.get("self_sentry_hp", 400)
        msg.self_outpost_hp = cfg.get("self_outpost_hp", 1000)
        msg.self_base_hp = cfg.get("self_base_hp", 5000)
        msg.enemy_outpost_hp = cfg.get("enemy_outpost_hp", 1000)
        msg.self_pose_x = float(cfg.get("self_pose_x", 0.0))
        msg.self_pose_y = float(cfg.get("self_pose_y", 0.0))
        msg.bullets_allowance = cfg.get("bullets_allowance", 300)
        msg.self_hero_pose_x = float(cfg.get("self_hero_pose_x", 0.0))
        msg.self_hero_pose_y = float(cfg.get("self_hero_pose_y", 0.0))
        msg.self_engineer_pose_x = float(cfg.get("self_engineer_pose_x", 0.0))
        msg.self_engineer_pose_y = float(cfg.get("self_engineer_pose_y", 0.0))
        msg.self_infantry3_pose_x = float(cfg.get("self_infantry3_pose_x", 0.0))
        msg.self_infantry3_pose_y = float(cfg.get("self_infantry3_pose_y", 0.0))
        msg.self_infantry4_pose_x = float(cfg.get("self_infantry4_pose_x", 0.0))
        msg.self_infantry4_pose_y = float(cfg.get("self_infantry4_pose_y", 0.0))
        msg.remain_gold = cfg.get("remain_gold", 0)
        msg.recovery_buff = cfg.get("recovery_buff", 0)
        msg.defence_buff = cfg.get("defence_buff", 0)
        msg.defence_debuff = cfg.get("defence_debuff", 0)
        msg.attack_buff = cfg.get("attack_buff", 0)
        msg.status_info = cfg.get("status_info", 0)
        msg.enemy_invincible = cfg.get("enemy_invincible", 0)
        self._pub_llc.publish(msg)

    def _publish_camera(self):
        cfg = self._config.get("camera", {})
        msg = CameraMsg()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "map"
        cameras = cfg.get("cameras", [])
        id_arrays = [msg.id_1, msg.id_2, msg.id_3, msg.id_4]
        x_arrays = [msg.enemy_pose_1_x, msg.enemy_pose_2_x, msg.enemy_pose_3_x, msg.enemy_pose_4_x]
        y_arrays = [msg.enemy_pose_1_y, msg.enemy_pose_2_y, msg.enemy_pose_3_y, msg.enemy_pose_4_y]
        for ci in range(4):
            robots = cameras[ci]["robots"] if ci < len(cameras) else []
            for ri in range(5):
                r = robots[ri] if ri < len(robots) else {"id": 0, "x": 0.0, "y": 0.0}
                id_arrays[ci][ri] = r.get("id", 0)
                x_arrays[ci][ri] = float(r.get("x", 0.0))
                y_arrays[ci][ri] = float(r.get("y", 0.0))
        speed_x = cfg.get("speed_x", [0.0] * 5)
        speed_y = cfg.get("speed_y", [0.0] * 5)
        for i in range(5):
            msg.speed_x[i] = float(speed_x[i]) if i < len(speed_x) else 0.0
            msg.speed_y[i] = float(speed_y[i]) if i < len(speed_y) else 0.0
        self._pub_camera.publish(msg)

    def _publish_cmd_vel(self):
        cfg = self._config.get("other_topics", {})
        msg = Twist()
        msg.linear.x = float(cfg.get("cmd_vel_x", 0.0))
        msg.linear.y = float(cfg.get("cmd_vel_y", 0.0))
        self._pub_cmd_vel.publish(msg)

    def _publish_lock_enemy(self):
        if not self._publishing:
            return
        cfg = self._config.get("other_topics", {})
        msg = SentryLockEnemy()
        msg.lock_enemy_id = cfg.get("lock_enemy_id", 0)
        self._pub_lock_enemy.publish(msg)

    def _publish_goal_pose_op(self):
        cfg = self._config.get("other_topics", {})
        msg = PoseStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "map"
        msg.pose.position.x = float(cfg.get("goal_pose_op_x", 0.0))
        msg.pose.position.y = float(cfg.get("goal_pose_op_y", 0.0))
        msg.pose.position.z = 0.0
        msg.pose.orientation.w = 1.0
        self._pub_goal_op.publish(msg)

    def _publish_radar_goal(self):
        cfg = self._config.get("other_topics", {})
        msg = RadarProposedNavGoal()
        msg.radar_goal_x = float(cfg.get("radar_goal_x", 0.0))
        msg.radar_goal_y = float(cfg.get("radar_goal_y", 0.0))
        msg.time_go = cfg.get("time_go", 0)
        msg.radar_advice_stance = cfg.get("radar_advice_stance", -1)
        self._pub_radar.publish(msg)

    def _publish_decision_change(self):
        cfg = self._config.get("other_topics", {})
        msg = Int32()
        msg.data = cfg.get("decision_change", 2)
        self._pub_decision.publish(msg)

    def _publish_aim_enable_nav(self):
        cfg = self._config.get("other_topics", {})
        msg = Int32()
        msg.data = int(cfg.get("aim_enable_nav", 0))
        self._pub_aim_enable_nav.publish(msg)

    def _on_goal_pose(self, msg: PoseStamped):
        x, y = msg.pose.position.x, msg.pose.position.y
        self.goal_pose_signal.emit(float(x), float(y))
        self.log_signal.emit("/goal_pose", f"({x:.3f}, {y:.3f})")

    def _on_nav_msg(self, msg: NavMsg):
        self.nav_msg_signal.emit(msg.nav_unable)
        label = "导航" if msg.nav_unable == 1 else "不导航"
        self.log_signal.emit("/nav_pack", f"nav_unable={msg.nav_unable} ({label})")

    def _on_status_msg(self, msg: StatusMsg):
        self.status_msg_signal.emit(msg.sentry_stance)
        labels = {1: "进攻姿态", 2: "防御姿态", 3: "移动姿态"}
        label = labels.get(msg.sentry_stance, f"未知({msg.sentry_stance})")
        self.log_signal.emit("/status_pack", f"sentry_stance={msg.sentry_stance} ({label})")

    def _on_nav_feedback(self, msg: SentryNavFeedback):
        data = {
            "current_x": msg.current_x,
            "current_y": msg.current_y,
            "effective_goal_x": msg.effective_goal_x,
            "effective_goal_y": msg.effective_goal_y,
            "bullets_allowance": msg.bullets_allowance,
            "replanned_by_costmap": msg.replanned_by_costmap,
            "lock_pursuit_ing": msg.lock_pursuit_ing,
            "lock_enemy_id": msg.lock_enemy_id,
            "time_back": msg.time_back,
            "enemy_count": msg.enemy_count,
            "enemy_id": list(msg.enemy_id),
            "enemy_x": list(msg.enemy_x),
            "enemy_y": list(msg.enemy_y),
        }
        self.nav_feedback_signal.emit(data)
        self.log_signal.emit("/sentry/radar/nav_feedback",
                             f"pos=({msg.current_x:.2f},{msg.current_y:.2f}) "
                             f"goal=({msg.effective_goal_x:.2f},{msg.effective_goal_y:.2f}) "
                             f"lock={msg.lock_enemy_id} pursuit={msg.lock_pursuit_ing}")

    def _on_enemy_invincible(self, msg: EnemyInvincible):
        inv = list(msg.enemy_invincible)
        self.enemy_invincible_signal.emit(inv)
        active = [str(v) for v in inv if v != 0]
        self.log_signal.emit("/enemy_invincible",
                             f"slots={inv} active={active if active else 'none'}")

    def _on_rm_task(self, msg: Int32):
        self.rm_task_signal.emit(msg.data)
        self.log_signal.emit("/rm_task", f"task_id={msg.data}")
