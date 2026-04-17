import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.descriptions import ParameterValue


def generate_launch_description():
    bringup_share = get_package_share_directory('simple_robot_bringup')
    pkg_share = get_package_share_directory('nav2_keepout_zone_demo')

    sdf_file = os.path.join(bringup_share, 'worlds', 'simple_robot_lidar.sdf')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_keepout_params.yaml')
    slam_params_file = os.path.join(bringup_share, 'config', 'slam_toolbox_params.yaml')

    keepout_mask_yaml = os.path.join(pkg_share, 'maps', 'keepout_mask.yaml')
    speed_limit_mask_yaml = os.path.join(pkg_share, 'maps', 'speed_limit_mask.yaml')

    return LaunchDescription([
        # Gazebo
        ExecuteProcess(
            cmd=['gz', 'sim', sdf_file],
            output='log',
            log_cmd=True,
        ),

        # RViz2
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='log',
        ),

        # Bridge: cmd_vel
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_cmd_vel',
            arguments=['/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist'],
            output='log',
        ),

        # Bridge: lidar
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_lidar',
            arguments=['/lidar@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan'],
            output='log',
        ),

        # Bridge: tf
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_tf',
            arguments=['/model/simple_robot/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'],
            remappings=[('/model/simple_robot/tf', '/tf')],
            output='log',
        ),

        # Bridge: odometry
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_odom',
            arguments=[
                '/model/simple_robot/odometry@nav_msgs/msg/Odometry@gz.msgs.Odometry',
            ],
            remappings=[('/model/simple_robot/odometry', '/odom')],
            output='log',
        ),

        # Static TF: base_link → lidar
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='static_tf_base_to_lidar',
            arguments=[
                '0.2', '0', '0.15', '0', '0', '0',
                'simple_robot/base_link', 'simple_robot/base_link/lidar',
            ],
            output='log',
        ),

        # SLAM Toolbox
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(
                    get_package_share_directory('slam_toolbox'),
                    'launch',
                    'online_async_launch.py',
                )
            ),
            launch_arguments={'slam_params_file': slam_params_file}.items(),
        ),

        # Nav2 Navigation
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(
                    get_package_share_directory('nav2_bringup'),
                    'launch',
                    'navigation_launch.py',
                )
            ),
            launch_arguments={'params_file': nav2_params_file}.items(),
        ),

        # --- Keepout Filter ---
        # CostmapFilterInfo server for Keepout zones (type=0)
        Node(
            package='nav2_map_server',
            executable='costmap_filter_info_server',
            name='keepout_costmap_filter_info_server',
            namespace='',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': True,
                'type': 0,  # 0 = Keepout/Preferred lanes filter
                'filter_info_topic': '/keepout_filter_info',
                'mask_topic': '/keepout_filter_mask',
            }],
        ),

        # Map server for keepout mask
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='keepout_filter_mask_server',
            namespace='',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': True,
                'yaml_filename': keepout_mask_yaml,
                'topic_name': '/keepout_filter_mask',
                'frame_id': 'map',
            }],
        ),

        # --- Speed Limit Filter ---
        # CostmapFilterInfo server for speed limits (type=1)
        Node(
            package='nav2_map_server',
            executable='costmap_filter_info_server',
            name='speed_costmap_filter_info_server',
            namespace='',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': True,
                'type': 1,  # 1 = Speed filter
                'filter_info_topic': '/speed_filter_info',
                'mask_topic': '/speed_filter_mask',
                'base': 100.0,         # Maximum speed percentage (100%)
                'multiplier': -1.0,    # Negative = percentage mode (OccGrid value = % to reduce)
            }],
        ),

        # Map server for speed limit mask
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='speed_filter_mask_server',
            namespace='',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': True,
                'yaml_filename': speed_limit_mask_yaml,
                'topic_name': '/speed_filter_mask',
                'frame_id': 'map',
            }],
        ),

        # Lifecycle manager for filter mask servers
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_costmap_filters',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': True,
                'autostart': True,
                'node_names': [
                    'keepout_costmap_filter_info_server',
                    'keepout_filter_mask_server',
                    'speed_costmap_filter_info_server',
                    'speed_filter_mask_server',
                ],
            }],
        ),
    ])
