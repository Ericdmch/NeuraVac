"""Keep the pure Python suite runnable outside a ROS 2 workspace."""
import os
from importlib.util import find_spec


# A sourced ROS environment should fail loudly if its Python bindings or
# generated interfaces are broken. Only omit these modules on non-ROS hosts.
collect_ignore = []
if not os.environ.get("ROS_VERSION") and find_spec("rclpy") is None:
    collect_ignore = [
        "neuravac_mapping/tests/test_autonomy_ros.py",
        "neuravac_mapping/tests/test_ros_nodes.py",
        "neuravac_mapping/tests/test_watchdog_ros.py",
        "neuravac_slam/test/test_lidar_coordinates.py",
        "neuravac_slam/tests/test_collision_mapping.py",
        "neuravac_slam/tests/test_pose_frames.py",
        "neuravac_slam/tests/test_scan_deskew.py",
        "roomba/tests/test_encoder_odometry.py",
        "roomba/tests/test_lift_recovery.py",
        "vision/tests/test_ros_image_input.py",
        "web/tests/test_camera.py",
        "web/tests/test_controls.py",
        "web/tests/test_encoder_telemetry.py",
        "web/tests/test_roomba_effects.py",
        "web/tests/test_slam_pose.py",
        "web/tests/test_slam_reset.py",
        "web/tests/test_task_queue.py",
    ]


def pytest_terminal_summary(terminalreporter):
    if collect_ignore:
        terminalreporter.write_line(
            f"ROS 2 unavailable. Excluded {len(collect_ignore)} ROS-dependent test modules."
        )
