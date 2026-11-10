# DiffBot 实验 01 · ROS 2 Jazzy 与 Mock 硬件

用三个终端跑完一条链路。终端 A 运行 DiffBot，终端 B 检查系统并发速度，终端 C 读取左右轮状态。每步先对照预期输出，再进入下一步。这个实验使用本机的 Jazzy、ros2_control、ros2_controllers、Xacro 和 colcon。

`src/` 里的两个包可以直接构建。`reading/` 保存带中文注释的上游源码副本，供最后一节逐段阅读。

## 1. 构建并确认加载了本项目

打开终端 A，进入项目目录。

```bash
# 加载 Jazzy underlay，确认本终端的 ROS 2 发行版。
cd /home/mu/Desktop/ros2_jazzy_tracked_refs/ros2-learning-hub/diffbot-jazzy-lab
source /opt/ros/jazzy/setup.bash
printf 'ROS_DISTRO=%s\n' "$ROS_DISTRO"

# 只扫描本项目的 src。构建 DiffBot 及其模型包，关闭上游自动测试构建。
colcon list --base-paths src
colcon build --base-paths src --packages-up-to ros2_control_demo_example_2 \
  --cmake-args -DBUILD_TESTING=OFF

# 构建成功后加载本项目的 overlay，核对实际找到的示例包安装路径。
source install/setup.bash
ros2 pkg prefix ros2_control_demo_example_2
```

**应看到** `ROS_DISTRO=jazzy`。`colcon list` 列出 `ros2_control_demo_description` 和 `ros2_control_demo_example_2`。构建的 `Summary` 显示 `2 packages finished`，`ros2 pkg prefix` 输出本目录下的 `install/ros2_control_demo_example_2` 路径。当前 Jazzy 软件包可能打印 `tl_expected` 弃用警告，构建结果以 `Summary` 为准。

## 2. 启动 Mock 硬件

继续在终端 A 执行。保持这个终端运行。

```bash
# 使用 Fast DDS、本机发现与独立实验域。终端 B、C 要使用相同设置。
# 如果域号已被本机其他实验使用，三个终端一起改成一个空闲的域号。
unset ROS_STATIC_PEERS ROS_LOCALHOST_ONLY ROS_DISCOVERY_SERVER
export ROS_DOMAIN_ID=97 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_LOG_DIR="$PWD/log/ros"

# true 选择 GenericSystem 软件硬件。gui:=false 关闭 RViz，可在纯终端环境练习。
ros2 launch ros2_control_demo_example_2 diffbot.launch.py \
  use_mock_hardware:=true gui:=false
```

**应看到** `DiffBot` 初始化和激活的日志，以及 `Configured and activated joint_state_broadcaster`、`Configured and activated diffbot_base_controller`。等待这两条出现。`spawner` 完成后会退出，控制管理器继续运行。本机版本在收到有效速度前会打印 `Velocity command timed out. Braking.`，此时轮速目标为零。要用 RViz 观察模型，可在下次启动时传 `gui:=true`。

## 3. 确认硬件、控制器和话题都就绪

分别打开终端 B 和 C。在两者中各执行一次同样的环境设置。

```bash
# 加载刚才构建的包，并加入终端 A 的本机实验域。
cd /home/mu/Desktop/ros2_jazzy_tracked_refs/ros2-learning-hub/diffbot-jazzy-lab
source /opt/ros/jazzy/setup.bash
source install/setup.bash
unset ROS_STATIC_PEERS ROS_LOCALHOST_ONLY ROS_DISCOVERY_SERVER
export ROS_DOMAIN_ID=97 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_LOG_DIR="$PWD/log/ros"
```

用终端 B 检查系统。

```bash
# 检查加载的是哪个硬件插件、控制器是否激活以及命令接口的使用权。
ros2 control list_hardware_components
ros2 control list_controllers
ros2 control list_hardware_interfaces

# 检查输入话题的消息类型与实际订阅者。
ros2 topic info /cmd_vel --verbose
```

**应看到** 下面四个检查点。

- 硬件名 `DiffBot`，插件 `mock_components/GenericSystem`，状态 `active`。
- `joint_state_broadcaster` 和 `diffbot_base_controller` 都是 `active`。
- `left_wheel_joint/velocity` 和 `right_wheel_joint/velocity` 命令接口都有 `[available] [claimed]`。`claimed` 表示差速控制器已经取得对应接口的写权限。另有左右轮的 `position`、`velocity` 状态接口。`diffbot_base_controller/linear/velocity` 与 `diffbot_base_controller/angular/velocity` 是供控制器串联使用的参考接口，本实验通过话题传入速度，因此它们显示 `[unclaimed]`。
- `/cmd_vel` 的类型为 `geometry_msgs/msg/TwistStamped`，订阅节点为 `diffbot_base_controller`。启动发布前可以看到 `Publisher count: 0`。

在终端 C 先采一条静止时的反馈。

```bash
# 只取一帧，然后返回提示符。name[i] 与 position[i]、velocity[i] 对应。
ros2 topic echo /joint_states --once
```

**应看到** `left_wheel_joint`、`right_wheel_joint`，速度均为 `0.0`。`position` 单位为 rad，`velocity` 单位为 rad/s。按名字和数组下标对应左右轮，显示顺序可能随运行环境变化。

若终端 B 一直等 `/controller_manager` 的服务，先确认 A 已完成启动，再比对两个终端的 `ROS_DOMAIN_ID` 与 `ROS_AUTOMATIC_DISCOVERY_RANGE`。若提示找不到示例包，回到第 1 步检查 `ros2 pkg prefix`。

## 4. 发直行指令

在终端 B 执行并保持发布。

```bash
# 每秒发 10 条。header: auto 为每条消息填当前时间戳。
# linear.x 是前向速度 0.15 m/s，angular.z 是偏航角速度 0.0 rad/s。
ros2 topic pub --rate 10 /cmd_vel geometry_msgs/msg/TwistStamped \
  '{header: auto, twist: {linear: {x: 0.15}, angular: {z: 0.0}}}'
```

**应看到** B 持续打印 `publishing #…`。等约 1 秒，在 C 再运行 `ros2 topic echo /joint_states --once`。两轮速度稳定后都约为 **10 rad/s**，因为 `0.15 m/s ÷ 0.015 m = 10 rad/s`。多采一次，两个位置值会继续增大。

## 5. 发转向指令

在 B 按 Ctrl+C 停掉直行发布，然后执行下方命令。

```bash
# 前向速度仍为 0.15 m/s，增加正向偏航 0.6 rad/s，模型向左转。
# 保持 10 Hz 发布，在 C 等稳定后重新采一帧关节状态。
ros2 topic pub --rate 10 /cmd_vel geometry_msgs/msg/TwistStamped \
  '{header: auto, twist: {linear: {x: 0.15}, angular: {z: 0.6}}}'
```

**应看到** 左轮约 **8 rad/s**，右轮约 **12 rad/s**。刚切换时可能采到过渡值，等约 1 秒重采。在 C 还可以执行 `ros2 topic echo /diffbot_base_controller/cmd_vel_out --once`，观察限幅后的车体速度。稳定时 `linear.x` 约为 `0.15`，`angular.z` 约为 `0.6`，单位仍为 m/s 和 rad/s。

再停掉 B 当前的发布，把命令中 `linear.x` 改为 `0.0` 并重发，保持 `angular.z=0.6`。**应看到** 左轮约 **−2 rad/s**，右轮约 **+2 rad/s**，即原地左转。

## 6. 验证指令超时

在 B 按 Ctrl+C 停止发布，等待约 1 至 2 秒。C 再执行 `ros2 topic echo /joint_states --once`。

**应看到** 两个 `velocity` 最终回到 `0.0`，`position` 保持停下时累计的角度。`cmd_vel_timeout` 是 0.5 s，从最后一条消息的时间戳算起。过期后目标速度变为零，再经过控制器限幅。记录结果后，在终端 A 按 Ctrl+C 结束实验。

## 7. 从 `/cmd_vel` 追到左右轮接口

### 入口由 Launch 接好

在启动文件找 `--controller-ros-args`。`-r ~/cmd_vel:=/cmd_vel` 把差速控制器的私有话题重映射成实验用的 `/cmd_vel`。同一文件把 `use_mock_hardware` 传给 Xacro。展开后，`<ros2_control>` 选择 `mock_components/GenericSystem`，并为每侧关节声明一个 `velocity` 命令接口、两个 `position` 和 `velocity` 状态接口。[启动文件](src/ros2_control_demo_example_2/bringup/launch/diffbot.launch.py) · [接口声明](src/ros2_control_demo_example_2/description/ros2_control/diffbot.ros2_control.xacro)

### 控制周期取出车体速度

在控制器源码搜索 `create_subscription<TwistStamped>`。订阅回调检查激活状态和时间戳，把有效消息放入缓冲区。控制器处于话题输入模式时，`update_reference_from_subscribers()` 在控制周期取出 `twist.linear.x` 与 `twist.angular.z`。然后 `update_and_write_commands()` 按速度、加速度等配置限幅。`cmd_vel_out` 对应限幅后的两个车体量。[差速控制器源码](reading/ros2_controllers/diff_drive_controller.cpp) · [控制器参数](src/ros2_control_demo_example_2/bringup/config/diffbot_controllers.yaml)

### 车体速度换成轮轴角速度

在平面、理想无滑移的差速模型里，设车体前向速度为 `v`（m/s），偏航角速度为 `Ω`（rad/s），左右轮距为 `b`（m），左右轮半径为 `r左`、`r右`（m）。左右轮中心沿车体前向的线速度分别为 `v左`、`v右`（m/s）。

1. 中心前向速度是两侧平均值，`v = (v左 + v右) / 2`。
2. 右轮比左轮多走的速度差对应转向，`Ω = (v右 − v左) / b`。
3. 把和 `2v` 与差 `Ωb` 联立，得到 `v左 = v − Ωb/2` 和 `v右 = v + Ωb/2`。
4. 用各侧线速度除以各自的半径，得到 `ω左 = v左/r左` 和 `ω右 = v右/r右`，单位 rad/s。这对应源码中的 `velocity_left` 和 `velocity_right`。

第 5 步稳定后，`Ωb/2 = 0.6 × 0.10 / 2 = 0.03 m/s`。左轮 `0.12 / 0.015 = 8 rad/s`，右轮 `0.18 / 0.015 = 12 rad/s`。源码先将 YAML 的修正系数乘进轮距和半径，本例这些系数都是 `1.0`。[Jazzy 差速运动学](https://control.ros.org/jazzy/doc/ros2_controllers/doc/mobile_robot_kinematics.html#differential-drive-robot)

### 轮速写入接口，再作为 Mock 状态读回

在 `update_and_write_commands()` 尾部找 `set_value(velocity_left)` 和 `set_value(velocity_right)`。它们写入 `left_wheel_joint/velocity`、`right_wheel_joint/velocity` 命令接口，也就是第 3 步显示 `[claimed]` 的两个接口。[命令写入位置](reading/ros2_controllers/diff_drive_controller.cpp)

`ros2_control_node` 的循环顺序是 `read → update → write`。`GenericSystem::write()` 直接返回成功，目标值留在命令接口中。下一轮 `read()` 在速度模式下把上一轮的目标轮速镜像到速度状态，启用 `calculate_dynamics` 后再用 `位置 += 轮速 × 实际周期秒数` 更新轮轴角度。状态广播器把读到的关节状态发布到 `/joint_states`。[控制循环](reading/ros2_control/ros2_control_node.cpp) · [Mock 读取](reading/ros2_control/generic_system.cpp) · [Mock 写入](reading/ros2_control/generic_system.hpp)

本例 YAML 的 `open_loop: true` 使 `/diffbot_base_controller/odom` 由车体指令积分。要检验 Mock 是否把轮速命令传到了状态接口，以 `/joint_states` 为观察点。[Jazzy Mock 组件](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/mock_components_userdoc.html)

## 本机验证记录

2026-11-10 在本机 ROS 2 Jazzy 与 Fast DDS 环境完成了两个包的构建，以及不启动 RViz 的 Mock 实验。两个控制器均激活，两侧轮速接口均被占用，`/cmd_vel` 识别到一个 `TwistStamped` 订阅者。

- 静止时左右轮均为 `0.0 rad/s`。
- 直行时左右轮均为 `10.0 rad/s`，复采时两侧位置持续增长。
- 前进左转时左轮 `8.0 rad/s`、右轮 `12.0 rad/s`。`cmd_vel_out` 报告 `0.15 m/s` 和 `0.6 rad/s`。
- 原地左转时左轮 `−2.0 rad/s`、右轮 `+2.0 rad/s`。停止发布后两轮回到 `0.0 rad/s`。

## 来源与版本

- `src/` 来自 `ros2_control_demos` 的 Jazzy 快照。模型包保留 DiffBot 使用的资源，实验用到的 Launch、YAML 和 Xacro 加了中文注释。[上游提交](https://github.com/ros-controls/ros2_control_demos/tree/fbab026e147824971c97996f3789f97c2ee9e9ac) · [许可证](src/LICENSE.ros2_control_demos)
- `reading/ros2_controllers/` 和 `reading/ros2_control/` 来自工作区的 Jazzy 快照，分别对应 `diff_drive_controller` 4.43.1 和框架 4.50.0。实际运行使用本机安装的 `diff_drive_controller` 4.42.1、`controller_manager` 和 `hardware_interface` 4.48.1。上面的实测记录对应二进制包，逐段注释对应源码快照。[控制器上游提交](https://github.com/ros-controls/ros2_controllers/tree/bee185cbb98815116af9cfb00ff595b0b800e91a) · [控制器许可证](reading/ros2_controllers/LICENSE) · [框架上游提交](https://github.com/ros-controls/ros2_control/tree/f9e24287fc1d6996e5ba1656a9ee24e5f33adef7) · [框架许可证](reading/ros2_control/LICENSE)
