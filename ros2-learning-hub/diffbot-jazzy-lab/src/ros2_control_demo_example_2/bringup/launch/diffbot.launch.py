# Copyright 2020 ros2_control Development Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from launch import LaunchDescription # 启动描述符
from launch.actions import DeclareLaunchArgument # 声明启动参数
from launch.conditions import IfCondition # 条件
from launch.substitutions import Command, LaunchConfiguration, PathSubstitution # 命令、启动配置、路径替换

from launch_ros.actions import Node # 节点
from launch_ros.substitutions import FindPackageShare # 查找包共享


def generate_launch_description():
    # 启动参数控制可视化和硬件插件。控制管理器等机器人描述到达，
    # spawner 再通过管理器的服务加载、配置并激活控制器。
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "gui",
                default_value="true",
                description="Start RViz2 automatically with this launch file.",
            ),
            DeclareLaunchArgument(
                "use_mock_hardware",
                default_value="false",
                description="使用模拟硬件启动机器人，并将命令镜像到其状态.",
            ),
            # 控制管理器每秒计划执行 10 次 read → update → write。
            # 这个频率独立于 /cmd_vel 发布频率和 YAML 中的里程计发布率。
            Node(
                package="controller_manager",
                executable="ros2_control_node",
                name="controller_manager",
                parameters=[{"update_rate": 10}],
                output="both",
            ),
            # 展开 Xacro 并发布 /robot_description。use_mock_hardware:=true
            # 会在描述中选择 mock_components/GenericSystem。
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                output="both",
                parameters=[
                    {
                        "robot_description": Command(
                            [
                                "xacro",
                                " ",
                                PathSubstitution(FindPackageShare("ros2_control_demo_example_2"))
                                / "urdf"
                                / "diffbot.urdf.xacro",
                                " ",
                                "use_mock_hardware:=",
                                LaunchConfiguration("use_mock_hardware"),
                            ]
                        )
                    }
                ],
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                name="rviz2",
                output="log",
                arguments=[
                    "-d",
                    PathSubstitution(FindPackageShare("ros2_control_demo_description"))
                    / "diffbot/rviz"
                    / "diffbot.rviz",
                ],
                condition=IfCondition(LaunchConfiguration("gui")),
            ),
            Node(
                package="controller_manager",
                executable="spawner",
                name="controller_spawner",
                # 参数文件为控制器提供类型和关节名。重映射把差速控制器的
                # 私有速度话题 ~/cmd_vel 暴露为本实验使用的 /cmd_vel。
                arguments=[
                    "joint_state_broadcaster",
                    "diffbot_base_controller",
                    "--param-file",
                    PathSubstitution(FindPackageShare("ros2_control_demo_example_2"))
                    / "config"
                    / "diffbot_controllers.yaml",
                    "--controller-ros-args",
                    "-r ~/cmd_vel:=/cmd_vel",
                ],
            ),
        ]
    )
