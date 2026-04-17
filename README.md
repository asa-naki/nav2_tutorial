# Nav2 チュートリアル集

ROS2 Jazzy + Nav2 を使ったナビゲーションのチュートリアル集です。Gazebo Harmonic シミュレーション環境で、段階的に Nav2 の各機能を学習できます。

## 環境要件

- **ROS2**: Jazzy Jalisco
- **シミュレータ**: Gazebo Harmonic (gz sim)
- **Nav2**: jazzy リリース

## セットアップ

```bash
# 1. ワークスペース作成
mkdir -p ~/nav2_ws/src
cd ~/nav2_ws/src

# 2. リポジトリをクローン
git clone git@github.com:asa-naki/nav2_tutorial.git

# 3. 依存パッケージのインストール
cd ~/nav2_ws
rosdep install --from-paths src --ignore-src -r -y

# 4. ビルド
colcon build --symlink-install
source install/setup.bash
```

## パッケージ構成と学習パス

以下の順序で学習することを推奨します:

### 1. simple_robot_bringup（基礎）

基盤となるパッケージ。Gazebo 上のシンプルなロボットと Nav2 の基本構成を提供します。

```bash
# SLAM + Nav2 起動
ros2 launch simple_robot_bringup run_simple_robot_nav2.launch.py

# 別ターミナルで Nav2 起動
ros2 launch nav2_bringup navigation_launch.py \
  params_file:=$(ros2 pkg prefix simple_robot_bringup)/share/simple_robot_bringup/config/nav2_params.yaml
```

| 学べること | 内容 |
|-----------|------|
| Gazebo + ROS2 連携 | ros_gz_bridge によるトピック変換 |
| TF ツリー | odom → base_link → lidar の構成 |
| SLAM | slam_toolbox による地図生成 |
| Nav2 基本構成 | AMCL, コストマップ, プランナー, コントローラ |

---

### 2. nav2_waypoint_demo（ウェイポイント巡回）

Nav2 Simple Commander API を使ったウェイポイント巡回プログラム。

```bash
ros2 launch nav2_waypoint_demo waypoint_nav.launch.py
# 別ターミナルでウェイポイント送信
ros2 run nav2_waypoint_demo send_waypoints.py
```

| 学べること | 内容 |
|-----------|------|
| Simple Commander API | Python からのナビゲーション制御 |
| ウェイポイント巡回 | 複数地点の自動巡回 |
| WaitAtWaypoint | ウェイポイントでの待機動作 |

---

### 3. nav2_custom_bt_demo（カスタム Behavior Tree）

独自の Behavior Tree XML を作成してナビゲーション動作をカスタマイズ。

```bash
ros2 launch nav2_custom_bt_demo custom_bt_nav.launch.py
```

| 学べること | 内容 |
|-----------|------|
| BT XML 作成 | RecoveryNode, PipelineSequence, RateController |
| リトライ戦略 | 障害発生時の段階的リカバリ |
| BT パス設定 | RewrittenYaml による動的パラメータ書換え |

---

### 4. nav2_planner_comparison（プランナー比較）

NavfnPlanner, SmacPlanner2D, SmacPlannerHybrid, ThetaStarPlanner の4種を同一環境で比較。

```bash
# プランナーを選択して起動（navfn / smac2d / smac_hybrid / theta_star）
ros2 launch nav2_planner_comparison planner_comparison.launch.py planner:=smac2d

# 迷路ワールドで起動
ros2 launch nav2_planner_comparison planner_comparison.launch.py planner:=smac_hybrid world:=complex_maze
```

| 学べること | 内容 |
|-----------|------|
| プランナーの特性 | 各プランナーのアルゴリズムと得意分野 |
| パラメータチューニング | turning_radius, cost_travel_multiplier 等 |
| 環境による性能差 | 狭路・迷路での経路品質の違い |

---

### 5. nav2_dynamic_obstacle_demo（動的障害物回避）

移動する障害物がある環境でのナビゲーション。Collision Monitor の設定を学習。

```bash
ros2 launch nav2_dynamic_obstacle_demo dynamic_obstacle_nav.launch.py
```

| 学べること | 内容 |
|-----------|------|
| 動的障害物 | Gazebo Actor による移動物体 |
| Collision Monitor | StopZone, SlowdownZone, FootprintApproach |
| コストマップチューニング | 更新頻度・レンジの最適化 |

---

### 6. nav2_keepout_zone_demo（侵入禁止区域 / 速度制限）

Costmap Filters で特定エリアへの侵入禁止や速度制限を設定。

```bash
ros2 launch nav2_keepout_zone_demo keepout_nav.launch.py
```

| 学べること | 内容 |
|-----------|------|
| KeepoutFilter | 侵入禁止区域の設定 |
| SpeedFilter | 速度制限区域の設定 |
| マスク画像の作成 | PGM マスクと CostmapFilterInfo の仕組み |

---

### 7. nav2_real_robot_guide（実機移行ガイド）

シミュレーションから実機への移行手順を包括的にまとめたドキュメントパッケージ。

| 学べること | 内容 |
|-----------|------|
| use_sim_time | シミュレーション時刻 vs システム時刻 |
| フレーム ID 移行 | 名前空間付き → 標準フレーム名 |
| LiDAR / オドメトリ | 実機ドライバの設定 |
| パラメータテンプレート | `# [ADJUST]` マーク付きの設定ファイル |

---

## ロボット仕様

| 項目 | 値 |
|------|-----|
| 駆動方式 | 差動二輪 + キャスター |
| ボディサイズ | 0.5 × 0.3 × 0.1 m |
| ホイール半径 | 0.1 m |
| ホイール間距離 | 0.35 m |
| LiDAR | GPU LiDAR 360° (10Hz, 0.1-10m) |
| コントローラ | MPPI Controller (DiffDrive) |

## ライセンス

Apache-2.0
