"""Run the Cartographer 2D comparison against a NeuraVac rosbag."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    config_dir = Path(get_package_share_directory('neuravac_mapping')) / 'config'
    return LaunchDescription([
        Node(
            package='cartographer_ros', executable='cartographer_node',
            parameters=[{'use_sim_time': True}],
            arguments=['-configuration_directory', str(config_dir),
                       '-configuration_basename', 'cartographer_2d.lua'],
            remappings=[('scan', '/scan'), ('odom', '/odom')],
            output='screen',
        ),
        Node(
            package='cartographer_ros', executable='cartographer_occupancy_grid_node',
            parameters=[{'use_sim_time': True}],
            arguments=['-resolution', '0.05'],
            output='screen',
        ),
    ])
