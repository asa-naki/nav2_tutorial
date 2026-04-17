import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """
    Real robot navigation launch template.

    This is a TEMPLATE — adjust paths, topic names, and frame IDs
    to match your actual robot hardware.
    """
    pkg_share = get_package_share_directory('nav2_real_robot_guide')

    nav2_params_file = os.path.join(pkg_share, 'config', 'real_robot_nav2_params.yaml')

    # Declare launch arguments
    map_file_arg = DeclareLaunchArgument(
        'map',
        description='Full path to the map YAML file to load'
    )

    urdf_file_arg = DeclareLaunchArgument(
        'urdf',
        description='Full path to the robot URDF/xacro file'
    )

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=nav2_params_file,
        description='Full path to Nav2 params YAML file'
    )

    use_rviz_arg = DeclareLaunchArgument(
        'use_rviz',
        default_value='true',
        description='Whether to launch RViz2'
    )

    return LaunchDescription([
        map_file_arg,
        urdf_file_arg,
        params_file_arg,
        use_rviz_arg,

        # ----------------------------------------------------------
        # Robot State Publisher (URDF → TF)
        # Reads the URDF and publishes the robot's link transforms.
        # Replace 'urdf' argument with your robot's URDF file path.
        # ----------------------------------------------------------
        # Node(
        #     package='robot_state_publisher',
        #     executable='robot_state_publisher',
        #     name='robot_state_publisher',
        #     output='screen',
        #     parameters=[{
        #         'use_sim_time': False,
        #         'robot_description': open(LaunchConfiguration('urdf')).read(),
        #     }],
        # ),

        # ----------------------------------------------------------
        # LiDAR Driver
        # Uncomment and adjust for your LiDAR hardware.
        # Examples: rplidar_ros, sick_scan, velodyne, livox_ros_driver2
        # ----------------------------------------------------------
        # Node(
        #     package='rplidar_ros',
        #     executable='rplidar_node',
        #     name='rplidar_node',
        #     parameters=[{
        #         'serial_port': '/dev/ttyUSB0',
        #         'serial_baudrate': 115200,
        #         'frame_id': 'laser',
        #         'angle_compensate': True,
        #     }],
        #     output='screen',
        # ),

        # ----------------------------------------------------------
        # Static TF: base_link → laser
        # Adjust the transform to match your LiDAR mounting position.
        # Use URDF if available; otherwise set manually here.
        # ----------------------------------------------------------
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='static_tf_base_to_laser',
            arguments=[
                # x, y, z, yaw, pitch, roll
                '0.2', '0', '0.15', '0', '0', '0',
                'base_link', 'laser',  # <-- Adjust frame IDs
            ],
            output='screen',
        ),

        # ----------------------------------------------------------
        # Nav2 Bringup (Localization + Navigation)
        # This launches map_server, AMCL, and all Nav2 servers.
        # ----------------------------------------------------------
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(
                    get_package_share_directory('nav2_bringup'),
                    'launch',
                    'bringup_launch.py',
                )
            ),
            launch_arguments={
                'map': LaunchConfiguration('map'),
                'params_file': LaunchConfiguration('params_file'),
                'use_sim_time': 'false',
            }.items(),
        ),

        # ----------------------------------------------------------
        # RViz2 (optional)
        # ----------------------------------------------------------
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
        ),
    ])
