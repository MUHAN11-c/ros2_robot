cmake_minimum_required(VERSION 3.10)
project(ros2_control_demo_description)

find_package(ament_cmake REQUIRED)

# 保留 DiffBot 的模型、材质和 RViz 布局。沿用上游包名和安装路径，
# 让示例的 Xacro include 和 Launch 继续按相同路径查找资源。
install(
  DIRECTORY diffbot/urdf diffbot/rviz
  DESTINATION share/${PROJECT_NAME}/diffbot
)

ament_package()
