import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.conditions import LaunchConfigurationEquals
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    bringup_share = get_package_share_directory('simple_robot_bringup')
    pkg_share = get_package_share_directory('nav2_planner_comparison')

    slam_params_file = os.path.join(bringup_share, 'config', 'slam_toolbox_params.yaml')

    planner_arg = DeclareLaunchArgument(
        'planner',
        default_value='navfn',
        description='プランナーの選択: navfn / smac2d / smac_hybrid / theta_star',
    )

    world_arg = DeclareLaunchArgument(
        'world',
        default_value='complex_maze',
        description='ワールドの選択: complex_maze / simple (既存ワールド)',
    )

    planner = LaunchConfiguration('planner')
    world = LaunchConfiguration('world')

    # プランナー名からパラメータファイルへのマッピング
    params_file = PathJoinSubstitution([
        pkg_share, 'config', [planner, '_params.yaml']
    ])

    # ワールドファイルの選択
    sdf_file = PathJoinSubstitution([
        pkg_share, 'worlds', [world, '.sdf']
    ])

    return LaunchDescription([
        planner_arg,
        world_arg,

        # Gazeboの起動
        ExecuteProcess(
            cmd=['gz', 'sim', sdf_file],
            output='log',
            log_cmd=True,
        ),

        # RViz2の起動
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='log',
        ),

        # ブリッジの起動: cmd_vel
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_cmd_vel',
            arguments=['/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist'],
            output='log',
        ),

        # ブリッジの起動: lidar
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_lidar',
            arguments=['/lidar@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan'],
            output='log',
        ),

        # ブリッジの起動: tf
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='bridge_tf',
            arguments=['/model/simple_robot/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'],
            remappings=[('/model/simple_robot/tf', '/tf')],
            output='log',
        ),

        # ブリッジの起動: odometry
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

        # static_transform_publisher (base_link → lidar)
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

        # Nav2 Navigation (選択されたプランナーのパラメータで起動)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(
                    get_package_share_directory('nav2_bringup'),
                    'launch',
                    'navigation_launch.py',
                )
            ),
            launch_arguments={'params_file': params_file}.items(),
        ),
    ])
