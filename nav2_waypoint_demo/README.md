# nav2_waypoint_demo — Waypoint Navigation チュートリアル

複数の目標地点（Waypoint）を順番に巡回するナビゲーションのチュートリアルです。
`nav2_simple_commander` の `BasicNavigator` API を使って、プログラムからロボットを制御します。

## 前提条件

- ROS2 Jazzy
- Gazebo Harmonic
- `simple_robot_bringup` パッケージがビルド済み
- `nav2_simple_commander` がインストール済み

```bash
sudo apt install ros-jazzy-nav2-simple-commander
```

## 概要

このデモでは以下を学びます：

1. **`BasicNavigator` API** — ROS2 Python からナビゲーションを制御する方法
2. **`followWaypoints` アクション** — 複数地点を順番に巡回させる方法
3. **`WaitAtWaypoint` プラグイン** — 各 Waypoint で停止して待機する動作

## ファイル構成

```
nav2_waypoint_demo/
├── config/
│   └── nav2_waypoint_params.yaml   # Nav2パラメータ（waypoint_follower調整済み）
├── launch/
│   └── waypoint_nav.launch.py      # シミュレーション＋Nav2＋RViz2起動
├── scripts/
│   └── send_waypoints.py           # Waypoint巡回スクリプト
├── CMakeLists.txt
├── package.xml
└── README.md
```

## 使い方

### 1. ビルド

```bash
cd ~/workspace/nav2_ws
colcon build --packages-select nav2_waypoint_demo
source install/setup.bash
```

### 2. シミュレーション＋Nav2の起動

```bash
ros2 launch nav2_waypoint_demo waypoint_nav.launch.py
```

Gazebo、RViz2、Nav2 のフルスタックが起動します。

### 3. Waypoint巡回の実行

別ターミナルで：

```bash
source ~/workspace/nav2_ws/install/setup.bash
ros2 run nav2_waypoint_demo send_waypoints.py
```

ロボットが以下の4地点を順番に巡回します：

| # | 座標 (x, y) | 説明 |
|---|-------------|------|
| 1 | (1.5, 1.5)  | 右上エリア |
| 2 | (-1.5, 1.5) | 左上エリア |
| 3 | (-1.5, -1.5)| 左下エリア |
| 4 | (1.5, -1.5) | 右下エリア |

## パラメータの説明

`nav2_waypoint_params.yaml` の `waypoint_follower` セクション：

| パラメータ | 値 | 説明 |
|-----------|-----|------|
| `loop_rate` | 20 | Waypoint Followerのループ周波数 (Hz) |
| `stop_on_failure` | false | 1つのWaypointに失敗しても次に進む |
| `waypoint_task_executor_plugin` | `wait_at_waypoint` | Waypoint到着時に実行するプラグイン |
| `waypoint_pause_duration` | 2000 | 各Waypointでの停止時間 (ms) |

### 利用可能な Waypoint Task Executor プラグイン

| プラグイン | 説明 |
|-----------|------|
| `nav2_waypoint_follower::WaitAtWaypoint` | 指定時間だけ停止して待機 |
| `nav2_waypoint_follower::PhotoAtWaypoint` | 到着時に写真撮影（カメラセンサー必要） |
| `nav2_waypoint_follower::InputAtWaypoint` | ユーザーの入力を待つ |

## カスタマイズ例

### Waypointの追加・変更

`send_waypoints.py` の `waypoints` リストを編集します：

```python
waypoints = [
    create_pose(navigator, 3.0, 3.0, 0.0),       # 新しい地点
    create_pose(navigator, -3.0, 3.0, math.pi),   # 新しい地点
]
```

### 巡回ループ

`send_waypoints.py` を `while` ループで囲むことで、繰り返し巡回できます：

```python
while True:
    navigator.followWaypoints(waypoints)
    while not navigator.isTaskComplete():
        pass
```

## 関連リンク

- [Nav2 Waypoint Follower ドキュメント](https://docs.nav2.org/configuration/packages/configuring-waypoint-follower.html)
- [nav2_simple_commander API](https://docs.nav2.org/commander_api/index.html)
