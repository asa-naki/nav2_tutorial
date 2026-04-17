# nav2_dynamic_obstacle_demo — 動的障害物対応チュートリアル

移動する障害物がある環境でのナビゲーションを学ぶチュートリアルです。
Collision Monitor の段階的な回避戦略と、コストマップの高速更新設定を実践します。

## 前提条件

- ROS2 Jazzy
- Gazebo Harmonic
- `simple_robot_bringup` パッケージがビルド済み

## 概要

このデモでは以下を学びます：

1. **SDF `<actor>` による動的障害物** — Gazebo でスクリプトで動く障害物を作成
2. **Collision Monitor の段階的回避** — 停止ゾーン・減速ゾーン・衝突予測の3段階
3. **コストマップの高速更新** — 動的環境に対応した更新頻度の設定
4. **観測範囲の拡大** — レイトレース・障害物検出範囲の調整

## ファイル構成

```
nav2_dynamic_obstacle_demo/
├── config/
│   └── nav2_dynamic_params.yaml    # 動的障害物対応パラメータ
├── launch/
│   └── dynamic_obstacle_nav.launch.py
├── worlds/
│   └── dynamic_obstacles.sdf       # 動的障害物ワールド
├── CMakeLists.txt
├── package.xml
└── README.md
```

## 使い方

### 1. ビルド

```bash
cd ~/workspace/nav2_ws
colcon build --packages-select nav2_dynamic_obstacle_demo
source install/setup.bash
```

### 2. 起動

```bash
ros2 launch nav2_dynamic_obstacle_demo dynamic_obstacle_nav.launch.py
```

### 3. 動作確認

Gazebo 上で2つの動的障害物が自動的に動き始めます：

- **オレンジのボックス** — Y=1.5 の位置を左右に往復（周期 20秒）
- **紫の円柱** — X=1.0 の位置を上下に往復（周期 16秒）

RViz2 の「2D Goal Pose」で動的障害物の移動経路を横切る位置にゴールを設定し、
ロボットが障害物を回避しながら到達する様子を観察します。

## 動的障害物ワールドの構成

```
10x10m フィールド
├── 静的障害物
│   ├── 赤い箱 (2, 2)
│   └── 緑の円柱 (-2, -2)
└── 動的障害物
    ├── オレンジのボックス — Y=1.5 を X=-3～3 で往復
    └── 紫の円柱 — X=1.0 を Y=-3～3 で往復
```

## パラメータの変更点（既存設定との差分）

### Local Costmap

| パラメータ | 既存値 | 変更後 | 理由 |
|-----------|--------|--------|------|
| `update_frequency` | 5.0 Hz | **10.0 Hz** | 動的障害物の速い検出 |
| `publish_frequency` | 2.0 Hz | **5.0 Hz** | RViz2での可視化更新 |
| `width` / `height` | 3m | **4m** | より広い監視範囲 |
| `raytrace_max_range` | 3.0m | **4.0m** | 広い範囲でのクリアリング |
| `obstacle_max_range` | 2.5m | **3.5m** | 遠方障害物の早期検出 |

### Global Costmap

| パラメータ | 既存値 | 変更後 | 理由 |
|-----------|--------|--------|------|
| `update_frequency` | 1.0 Hz | **2.0 Hz** | 動的環境への追従 |

### Collision Monitor

3段階の回避戦略を導入：

| ゾーン | 範囲 | 動作 | 説明 |
|-------|------|------|------|
| **StopZone** | 0.3m | 停止 | 即座に停止して衝突を防止 |
| **SlowdownZone** | 0.7m | 減速50% | 接近時に速度を半分に制限 |
| **FootprintApproach** | 2.0秒先の予測 | 停止 | 衝突予測に基づく事前停止 |

## チューニングのヒント

### 障害物の速度が速い場合

```yaml
local_costmap:
  local_costmap:
    ros__parameters:
      update_frequency: 20.0   # さらに高頻度に
      width: 5                 # 監視範囲を拡大
      height: 5
```

### より早く回避開始したい場合

```yaml
collision_monitor:
  ros__parameters:
    FootprintApproach:
      time_before_collision: 3.0  # 3秒先まで予測
```

### 減速率の調整

```yaml
SlowdownZone:
  slowdown_ratio: 0.3   # 30% まで減速（より慎重に）
```

## 関連リンク

- [Nav2 Collision Monitor ドキュメント](https://docs.nav2.org/configuration/packages/configuring-collision-monitor.html)
- [Gazebo Actor チュートリアル](https://gazebosim.org/docs/latest/actors)
