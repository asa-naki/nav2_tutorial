cmake_minimum_required(VERSION 3.5)
project(nav2_keepout_zone_demo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch/
  DESTINATION share/${PROJECT_NAME}/launch
)

install(DIRECTORY config/
  DESTINATION share/${PROJECT_NAME}/config
)

install(DIRECTORY maps/
  DESTINATION share/${PROJECT_NAME}/maps
)

install(PROGRAMS scripts/generate_keepout_mask.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
