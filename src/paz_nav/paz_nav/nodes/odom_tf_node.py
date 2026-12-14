import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster


class OdomTfNode(Node):
    def __init__(self):
        super().__init__("paz_odom_tf")
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("odom_frame", "odom")
        self.declare_parameter("map_frame", "map")
        self.base_frame = self.get_parameter("base_frame").value
        self.odom_frame = self.get_parameter("odom_frame").value
        self.broadcaster = TransformBroadcaster(self)
        static = StaticTransformBroadcaster(self)
        identity = TransformStamped()
        identity.header.stamp = self.get_clock().now().to_msg()
        identity.header.frame_id = self.get_parameter("map_frame").value
        identity.child_frame_id = self.odom_frame
        identity.transform.rotation.w = 1.0
        static.sendTransform(identity)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)

    def on_odometry(self, message: Odometry) -> None:
        transform = TransformStamped()
        transform.header = message.header
        transform.header.frame_id = self.odom_frame
        transform.child_frame_id = self.base_frame
        pose = message.pose.pose
        transform.transform.translation.x = pose.position.x
        transform.transform.translation.y = pose.position.y
        transform.transform.translation.z = pose.position.z
        transform.transform.rotation = pose.orientation
        self.broadcaster.sendTransform(transform)


def main(args=None):
    rclpy.init(args=args)
    node = OdomTfNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
