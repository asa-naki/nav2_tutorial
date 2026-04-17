cmake_minimum_required(VERSION 3.5)
project(nav2_waypoint_demo)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(nav2_msgs REQUIRED)

add_executable(send_waypoints src/send_waypoints.cpp)
ament_target_dependencies(send_waypoints
  rclcpp
  rclcpp_action
  geometry_msgs
  nav2_msgs
)

install(TARGETS send_waypoints
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch/
  DESTINATION share/${PROJECT_NAME}/launch
)

install(DIRECTORY config/
  DESTINATION share/${PROJECT_NAME}/config
)

ament_package()
