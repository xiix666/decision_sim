"""TF broadcaster: sends base_link → map transform for sentry pose."""
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster


class TFBroadcaster:
    """Broadcasts base_link → map TF transform at the configured sentry pose."""

    def __init__(self, node):
        self._node = node
        self._broadcaster = TransformBroadcaster(node)
        self._x = 0.0
        self._y = 0.0

    def update_pose(self, x: float, y: float):
        """Update the sentry pose to broadcast."""
        self._x = x
        self._y = y

    def broadcast(self):
        """Send the current base_link → map transform."""
        t = TransformStamped()
        t.header.stamp = self._node.get_clock().now().to_msg()
        t.header.frame_id = "map"
        t.child_frame_id = "base_link"
        t.transform.translation.x = self._x
        t.transform.translation.y = self._y
        t.transform.translation.z = 0.0
        t.transform.rotation.w = 1.0
        self._broadcaster.sendTransform(t)
