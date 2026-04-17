# Nav2 実機移行ガイド

シミュレーション環境で動作する Nav2 ナビゲーションを、実機のロボットに移行するための包括的なガイドです。

## 目次

1. [シミュレーションと実機の主な違い](#シミュレーションと実機の主な違い)
2. [移行チェックリスト](#移行チェックリスト)
3. [ステップ1: use_sim_time を無効にする](#ステップ1-use_sim_time-を無効にする)
4. [ステップ2: URDF / ロボットモデル](#ステップ2-urdf--ロボットモデル)
5. [ステップ3: LiDAR ドライバ](#ステップ3-lidar-ドライバ)
6. [ステップ4: オドメトリとモーターコントローラ](#ステップ4-オドメトリとモーターコントローラ)
7. [ステップ5: フレーム ID の統一](#ステップ5-フレーム-id-の統一)
8. [ステップ6: マップの作成](#ステップ6-マップの作成)
9. [ステップ7: Nav2 パラメータのチューニング](#ステップ7-nav2-パラメータのチューニング)
10. [ステップ8: ネットワーク設定](#ステップ8-ネットワーク設定)
11. [トラブルシューティング](#トラブルシューティング)
12. [付属ファイル](#付属ファイル)

---

## シミュレーションと実機の主な違い

| 項目 | シミュレーション | 実機 |
|------|----------------|------|
| `use_sim_time` | `true` | `false` |
| フレーム ID | `simple_robot/base_link` 等 | `base_link` 等（名前空間なし） |
| LiDAR トピック | `/lidar` (Gazebo bridge) | `/scan` (LiDAR ドライバ) |
| オドメトリ | Gazebo プラグイン → bridge | ros2_control / モータドライバ |
| TF | Gazebo + static_transform_publisher | robot_state_publisher + odom publisher |
| 速度指令 | Gazebo DiffDrive plugin | ros2_control / 直接モータ制御 |
| 時刻ソース | Gazebo `/clock` | システムクロック |
| センサーノイズ | 設定可能、理想的 | 実環境依存、予測困難 |

## 移行チェックリスト

- [ ] すべての `use_sim_time` を `false` に変更
- [ ] フレーム ID を実機に合わせて変更（URDF と一致 させる）
- [ ] LiDAR ドライバをインストール・設定
- [ ] オドメトリ（ros2_control またはモータドライバ）を設定
- [ ] URDF ファイルを実機用に作成・調整
- [ ] robot_state_publisher で TF ツリーを公開
- [ ] 地図を作成（slam_toolbox）
- [ ] AMCL パラメータをチューニング
- [ ] コントローラの速度制限を実機に合わせて調整
- [ ] collision_monitor を有効化・チューニング
- [ ] ネットワーク設定（ROS_DOMAIN_ID, DDS）

---

## ステップ1: use_sim_time を無効にする

シミュレーションでは Gazebo が `/clock` トピックを公開し、すべてのノードがシミュレーション時刻を使用します。実機ではシステムクロックを使うため、**すべてのノード** で `use_sim_time: false` に変更します。

```yaml
# シミュレーション (変更前)
amcl:
  ros__parameters:
    use_sim_time: true    # ← Gazebo の /clock を使用

# 実機 (変更後)
amcl:
  ros__parameters:
    use_sim_time: false   # ← システムクロックを使用
```

> **注意**: `use_sim_time: true` のままだと、`/clock` トピックが存在しないため TF のタイムアウトが発生し、ナビゲーションが動作しません。

変更が必要なノード:
- amcl, bt_navigator, controller_server, planner_server
- local_costmap, global_costmap
- behavior_server, waypoint_follower, velocity_smoother
- collision_monitor, map_server, smoother_server

## ステップ2: URDF / ロボットモデル

### シミュレーションとの違い

シミュレーションでは SDF ファイルで定義されたロボットモデルを Gazebo が直接使用しますが、実機では **URDF（Unified Robot Description Format）** を使用します。

### URDF の役割

1. **robot_state_publisher**: URDF からリンク間の静的 TF を公開
2. **ロボットの形状定義**: RViz2 での可視化、コストマップのフットプリント
3. **ros2_control 設定**: ハードウェアインターフェースの定義

### 最小限の URDF 例

```xml
<?xml version="1.0"?>
<robot name="my_robot" xmlns:xacro="http://www.ros.org/wiki/xacro">
  <!-- Base Link -->
  <link name="base_link">
    <visual>
      <geometry>
        <box size="0.5 0.3 0.1"/>
      </geometry>
    </visual>
    <collision>
      <geometry>
        <box size="0.5 0.3 0.1"/>
      </geometry>
    </collision>
  </link>

  <!-- Laser Link -->
  <link name="laser">
    <visual>
      <geometry>
        <cylinder radius="0.03" length="0.05"/>
      </geometry>
    </visual>
  </link>

  <!-- Base → Laser Joint -->
  <joint name="laser_joint" type="fixed">
    <parent link="base_link"/>
    <child link="laser"/>
    <origin xyz="0.2 0.0 0.15" rpy="0 0 0"/>
  </joint>
</robot>
```

### robot_state_publisher の起動

```python
# Launch file example
import xacro

urdf_file = os.path.join(pkg_share, 'urdf', 'my_robot.urdf.xacro')
robot_description = xacro.process_file(urdf_file).toxml()

Node(
    package='robot_state_publisher',
    executable='robot_state_publisher',
    parameters=[{
        'robot_description': robot_description,
        'use_sim_time': False,
    }],
)
```

## ステップ3: LiDAR ドライバ

### 主要な LiDAR と対応する ROS2 パッケージ

| LiDAR | パッケージ | トピック名 | フレーム ID |
|-------|-----------|-----------|------------|
| RPLiDAR A1/A2/A3 | `rplidar_ros` | `/scan` | `laser` |
| SICK TiM | `sick_scan_xd` | `/scan` | `scanner` |
| Hokuyo UST | `urg_node` | `/scan` | `laser` |
| Velodyne VLP-16 | `velodyne` | `/scan` | `velodyne` |
| YDLIDAR | `ydlidar_ros2_driver` | `/scan` | `laser_frame` |
| Livox MID-360 | `livox_ros_driver2` | `/livox/lidar` | `livox_frame` |

### RPLiDAR の設定例

```bash
# インストール
sudo apt install ros-jazzy-rplidar-ros

# udev ルールの設定（USB デバイスの固定）
echo 'KERNEL=="ttyUSB*", ATTRS{idVendor}=="10c4", ATTRS{idProduct}=="ea60", MODE:="0666", GROUP:="dialout", SYMLINK+="rplidar"' | sudo tee /etc/udev/rules.d/rplidar.rules
sudo udevadm control --reload-rules
sudo udevadm trigger

# 起動
ros2 launch rplidar_ros rplidar_a2m8_launch.py serial_port:=/dev/rplidar
```

### Nav2 パラメータの LiDAR 設定

```yaml
# SDF (Gazebo) からの変更点
voxel_layer:
  observation_sources: scan
  scan:
    topic: /scan      # [変更] /lidar → /scan
    data_type: "LaserScan"
    # raytrace_max_range と obstacle_max_range は
    # LiDAR の実際の最大レンジ以下に設定
    raytrace_max_range: 8.0    # [調整] LiDAR スペックに合わせる
    obstacle_max_range: 7.5    # [調整]

# AMCL の scan_topic も変更
amcl:
  ros__parameters:
    scan_topic: scan   # [変更] lidar → scan
```

## ステップ4: オドメトリとモーターコントローラ

### ros2_control の概要

実機では `ros2_control` フレームワークを使ってモーターを制御し、オドメトリを計算します。

```
cmd_vel → diff_drive_controller → モータ → エンコーダ → odom
```

### ros2_control の設定例

```yaml
# controller_manager.yaml
controller_manager:
  ros__parameters:
    update_rate: 50  # Hz

    diff_drive_controller:
      type: diff_drive_controller/DiffDriveController

    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster

diff_drive_controller:
  ros__parameters:
    left_wheel_names: ["left_wheel_joint"]
    right_wheel_names: ["right_wheel_joint"]
    wheel_separation: 0.35       # [調整] ホイール間距離
    wheel_radius: 0.1            # [調整] ホイール半径
    publish_rate: 50.0
    odom_frame_id: odom
    base_frame_id: base_link
    pose_covariance_diagonal: [0.001, 0.001, 0.001, 0.001, 0.001, 0.01]
    twist_covariance_diagonal: [0.001, 0.001, 0.001, 0.001, 0.001, 0.01]
```

### Arduino / マイコン直接制御の場合

ros2_control を使わず、シリアル通信でモーターを制御する場合:

1. カスタム ROS2 ノードで `/cmd_vel` を subscribe
2. モーター制御コマンドをシリアル送信
3. エンコーダ値を読み取り、オドメトリを計算
4. `nav_msgs/msg/Odometry` を `/odom` トピックに publish
5. `odom` → `base_link` の TF を broadcast

> **重要**: オドメトリの TF ブロードキャストが不正確だと、AMCL の位置推定に大きく影響します。

## ステップ5: フレーム ID の統一

### シミュレーションのフレーム構成

```
map
 └── simple_robot/odom
      └── simple_robot/base_link
           └── simple_robot/base_link/lidar
```

### 実機のフレーム構成（推奨）

```
map
 └── odom
      └── base_link
           ├── laser
           ├── left_wheel
           └── right_wheel
```

### 変更箇所一覧

| パラメータ | シミュレーション | 実機 |
|-----------|----------------|------|
| `amcl.base_frame_id` | `simple_robot/base_link` | `base_link` |
| `amcl.odom_frame_id` | `simple_robot/odom` | `odom` |
| `bt_navigator.robot_base_frame` | `simple_robot/base_link` | `base_link` |
| `local_costmap.global_frame` | `simple_robot/odom` | `odom` |
| `local_costmap.robot_base_frame` | `simple_robot/base_link` | `base_link` |
| `global_costmap.robot_base_frame` | `simple_robot/base_link` | `base_link` |
| `behavior_server.local_frame` | `simple_robot/odom` | `odom` |
| `behavior_server.robot_base_frame` | `simple_robot/base_link` | `base_link` |
| `collision_monitor.base_frame_id` | `simple_robot/base_link` | `base_link` |
| `collision_monitor.odom_frame_id` | `simple_robot/odom` | `odom` |

### TF ツリーの確認方法

```bash
# TF ツリーを PDF として出力
ros2 run tf2_tools view_frames

# 特定のフレーム間の TF を確認
ros2 run tf2_ros tf2_echo map base_link

# TF が正しく公開されているか確認
ros2 topic echo /tf --field transforms
```

## ステップ6: マップの作成

### SLAM Toolbox で地図作成

```bash
# 1. LiDAR + オドメトリが正しく動作していることを確認

# 2. SLAM Toolbox を起動
ros2 launch slam_toolbox online_async_launch.py \
  slam_params_file:=/path/to/your/slam_params.yaml

# 3. teleop でロボットを操縦して環境を走査
ros2 run teleop_twist_keyboard teleop_twist_keyboard

# 4. 地図を保存
ros2 run nav2_map_server map_saver_cli -f ~/maps/my_building
```

### SLAM パラメータの実機用調整

```yaml
slam_toolbox:
  ros__parameters:
    odom_frame: odom              # [変更] simple_robot/odom → odom
    base_frame: base_link         # [変更] simple_robot/base_link → base_link
    map_frame: map
    use_sim_time: false           # [変更] true → false
    scan_topic: /scan             # [変更] /lidar → /scan

    # 実環境ではノイズが多いため調整
    minimum_travel_distance: 0.5  # [調整] 移動距離の閾値
    minimum_travel_heading: 0.5   # [調整] 回転角の閾値
    scan_buffer_size: 10
    scan_buffer_maximum_scan_distance: 10.0
    resolution: 0.05
```

## ステップ7: Nav2 パラメータのチューニング

### AMCL（自己位置推定）

```yaml
amcl:
  ros__parameters:
    # 実機では particle filter のリカバリを有効にする
    recovery_alpha_fast: 0.1     # [追加]
    recovery_alpha_slow: 0.001   # [追加]

    # TF のタイムアウトを緩和（実機は遅延が大きい）
    transform_tolerance: 0.5     # [変更] 1.0 → 0.5

    # パーティクル数を環境に合わせて調整
    max_particles: 5000          # 広い環境では増やす
    min_particles: 500
```

### コントローラ（速度制限）

```yaml
FollowPath:
  # 実機の物理的な速度制限に合わせる
  vx_max: 0.26        # [重要] 実機のモーター最大速度
  vx_min: -0.26       # [重要] 後退速度
  wz_max: 1.0         # [重要] 最大旋回速度
```

> **警告**: シミュレーションの速度制限のまま実機を動かすと、制御が不安定になったりハードウェアを損傷する可能性があります。必ずロボットの物理的な制限に合わせてください。

### Costmap

```yaml
voxel_layer:
  scan:
    # LiDAR の実スペックに合わせる
    raytrace_max_range: 8.0    # RPLiDAR A2: 12m, 余裕を見て 8m
    obstacle_max_range: 7.5
```

## ステップ8: ネットワーク設定

### ROS_DOMAIN_ID

複数のロボットやマシンが同じネットワークにある場合:

```bash
# .bashrc に追加
export ROS_DOMAIN_ID=42  # 0-232 の範囲で一意の値を設定
```

### DDS 設定（FastDDS / CycloneDDS）

大きなマップや多くのトピックを使用する場合、DDS の設定が必要になることがあります:

```bash
# CycloneDDS の使用（推奨）
sudo apt install ros-jazzy-rmw-cyclonedds-cpp
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

### マルチマシン構成

ロボット（compute）と操作 PC を分離する場合:

```
[ロボット側]                    [操作PC側]
├── LiDAR ドライバ              ├── RViz2
├── ros2_control                ├── Nav2 Goal 送信
├── robot_state_publisher
├── Nav2 (全サーバー)
└── AMCL + map_server
```

```bash
# 同じ ROS_DOMAIN_ID を設定し、同一ネットワークに接続
# ロボット側
export ROS_DOMAIN_ID=42

# 操作PC側
export ROS_DOMAIN_ID=42  # 同じ値
```

## トラブルシューティング

### TF 関連

| 症状 | 原因 | 対処法 |
|------|------|--------|
| `Could not transform...` | TF ツリーが不完全 | `ros2 run tf2_tools view_frames` でツリーを確認 |
| `Extrapolation into the future` | `use_sim_time: true` のまま | すべてのノードで `false` に変更 |
| `Lookup would require extrapolation into the past` | オドメトリの遅延 | `transform_tolerance` を増やす |

### Costmap 関連

| 症状 | 原因 | 対処法 |
|------|------|--------|
| コストマップが更新されない | LiDAR トピック名の不一致 | `ros2 topic list` で確認、params のトピック名を修正 |
| コストマップにノイズが多い | LiDAR のノイズ | `obstacle_min_range` を増やす、フィルタリングを追加 |
| 障害物がクリアされない | `raytrace_max_range` が短い | LiDAR の有効レンジに合わせて調整 |

### ナビゲーション関連

| 症状 | 原因 | 対処法 |
|------|------|--------|
| ロボットが振動する | コントローラの速度制限が不適切 | `vx_max`, `wz_max` を実機に合わせて下げる |
| ゴールに到達しない | `xy_goal_tolerance` が厳しすぎる | 0.25 → 0.5 に緩和 |
| リカバリ動作が頻発する | オドメトリのドリフト | AMCL のパーティクル数を増やす、オドメトリを改善 |
| 壁に近づきすぎる | `inflation_radius` が小さい | ロボットのサイズ + 余裕分に調整 |

### デバッグコマンド集

```bash
# TF ツリーを確認
ros2 run tf2_tools view_frames

# ノードの状態を確認
ros2 lifecycle list /amcl
ros2 lifecycle list /controller_server

# LiDAR データを確認
ros2 topic echo /scan --once

# オドメトリの確認
ros2 topic echo /odom --field pose.pose

# Nav2 のログレベルを変更
ros2 service call /amcl/change_state lifecycle_msgs/srv/ChangeState "{transition: {id: 3}}"

# コストマップの確認
ros2 topic echo /global_costmap/costmap_raw --once | head -20

# cmd_vel が正しく出力されているか
ros2 topic echo /cmd_vel
```

## 付属ファイル

| ファイル | 説明 |
|---------|------|
| `config/real_robot_nav2_params.yaml` | 実機用 Nav2 パラメータテンプレート（`# [ADJUST]` マーク付き） |
| `launch/real_robot_nav.launch.py` | 実機起動テンプレート（コメント付き） |

### テンプレートの使い方

1. `real_robot_nav2_params.yaml` をコピーして編集
2. `# [ADJUST]` が付いた行を実機に合わせて変更
3. `# [DIFF]` が付いた行はシミュレーションからの変更点

```bash
# テンプレートから起動（map と urdf は必須引数）
ros2 launch nav2_real_robot_guide real_robot_nav.launch.py \
  map:=/path/to/your/map.yaml \
  urdf:=/path/to/your/robot.urdf.xacro
```

## 参考リンク

- [Nav2 公式ドキュメント - Getting Started](https://docs.nav2.org/getting_started/index.html)
- [Nav2 First-Time Robot Setup Guide](https://docs.nav2.org/setup_guides/index.html)
- [ros2_control Documentation](https://control.ros.org/jazzy/index.html)
- [SLAM Toolbox](https://github.com/SteveMacenski/slam_toolbox)
- [REP 105 - Coordinate Frames for Mobile Platforms](https://www.ros.org/reps/rep-0105.html)
