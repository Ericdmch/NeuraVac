"""Run the RGB-D comparison with recorded camera data and wheel odometry TF."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('rgb_topic', description='Raw color image topic in the bag'),
        DeclareLaunchArgument('depth_topic', description='Depth registered to the color image'),
        DeclareLaunchArgument('camera_info_topic', description='Color camera calibration topic'),
        DeclareLaunchArgument('database_path', description='Absolute path for the RTAB-Map database'),
        Node(
            package='rtabmap_slam', executable='rtabmap', name='rtabmap',
            parameters=[{
                'use_sim_time': True,
                'frame_id': 'base_link',
                'odom_frame_id': 'odom',
                'map_frame_id': 'map',
                'subscribe_depth': True,
                'approx_sync': True,
                'approx_sync_max_interval': 0.05,
                'qos_image': 2,
                'qos_camera_info': 2,
                'database_path': ParameterValue(LaunchConfiguration('database_path'), value_type=str),
                'Grid/Sensor': '1',
            }],
            remappings=[
                ('rgb/image', LaunchConfiguration('rgb_topic')),
                ('depth/image', LaunchConfiguration('depth_topic')),
                ('rgb/camera_info', LaunchConfiguration('camera_info_topic')),
            ],
            output='screen',
        ),
    ])
