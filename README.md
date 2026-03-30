# nav2_tutorial

### navigation

1.cd ..

2.mkdir workspace/nav2_ws/src -p

3.cd workspace/nav2_ws/src

4.git clone <git@github.com>:asa-naki/nav2_tutorial.git

5.colcon build --symlink-install

6-1.ros2 launch simple_robot_bringup run_simple_robot_nav2.launch.py

6-2.ros2 launch nav2_bringup navigation_launch.py params_file:=/home/<your_user_name>/workspace/nav2_ws/src/simple_robot_bringup/config/nav2_params.yaml
