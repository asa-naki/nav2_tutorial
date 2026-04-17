# nav2_custom_bt_demo — カスタム Behavior Tree チュートリアル

Nav2 の Behavior Tree (BT) をカスタマイズして、ナビゲーションのリカバリー戦略や
リプランニング動作を独自に設定するチュートリアルです。

## 前提条件

- ROS2 Jazzy
- Gazebo Harmonic
- `simple_robot_bringup` パッケージがビルド済み

## 概要

Nav2 は Behavior Tree (BT) を使ってナビゲーション動作の制御フローを定義します。
このデモでは以下を学びます：

1. **BT の基本構造** — `RecoveryNode`, `PipelineSequence`, `RateController` の役割
2. **リカバリー戦略のカスタマイズ** — Spin → Wait → BackUp の順序変更
3. **リプランニング頻度の制御** — `RateController` の `hz` パラメータ
4. **巡回タスク用 BT** — `ComputePathThroughPoses` を使った複数地点経由ナビ

## ファイル構成

```
nav2_custom_bt_demo/
├── behavior_trees/
│   ├── nav_with_retry.xml          # シングルゴール用カスタムBT
│   └── patrol_bt.xml               # 巡回用カスタムBT
├── config/
│   └── nav2_custom_bt_params.yaml  # Nav2パラメータ
├── launch/
│   └── custom_bt_nav.launch.py     # 起動ファイル
├── CMakeLists.txt
├── package.xml
└── README.md
```

## 使い方

### 1. ビルド

```bash
cd ~/workspace/nav2_ws
colcon build --packages-select nav2_custom_bt_demo
source install/setup.bash
```

### 2. 起動

```bash
ros2 launch nav2_custom_bt_demo custom_bt_nav.launch.py
```

### 3. ゴールを送信

RViz2 の「2D Goal Pose」ボタンでゴールを指定すると、カスタム BT に基づいて
ナビゲーション・リカバリーが実行されます。

## BT ノードの解説

### nav_with_retry.xml（シングルゴール用）

```
NavigateRecovery (RecoveryNode, 4回リトライ)
├── NavigateWithReplanning (PipelineSequence)
│   ├── RateController (1.0 Hz)
│   │   └── ComputePathToPose → 経路計算
│   └── FollowPath → 経路追従
└── RecoveryActions (SequenceStar)
    ├── ClearCostmaps → コストマップクリア
    ├── Spin (90°) → 周囲をLiDARで再スキャン
    ├── Wait (3秒) → 動的障害物が通過するのを待つ
    ├── BackUp (0.3m) → 障害物から離脱
    └── Spin (180°) → 新しい位置で再スキャン
```

### patrol_bt.xml（巡回用）

```
NavigateRecovery (RecoveryNode, 6回リトライ)
├── NavigateWithReplanning (PipelineSequence)
│   ├── RateController (0.5 Hz) → リプランニング頻度を抑制
│   │   └── ComputePathThroughPoses → 複数地点経由の経路計算
│   └── FollowPath
└── RecoveryActions (SequenceStar)
    ├── ClearCostmaps
    ├── Spin (90°)
    ├── Wait (5秒) → 長時間巡回のため余裕を持って待機
    └── BackUp (0.3m)
```

## 主要な BT ノード

| ノード | 種類 | 説明 |
|--------|------|------|
| `RecoveryNode` | Control | 子が失敗したらリカバリー子を実行して再試行 |
| `PipelineSequence` | Control | 子を順番に実行し、RUNNINGの次のノードも開始 |
| `RateController` | Decorator | 子ノードの実行頻度を制限 |
| `SequenceStar` | Control | 順番に実行、成功した子はスキップ |
| `ComputePathToPose` | Action | 単一ゴールへの経路計算 |
| `ComputePathThroughPoses` | Action | 複数地点経由の経路計算 |
| `FollowPath` | Action | 計算された経路に追従 |
| `Spin` | Action | その場で回転 |
| `Wait` | Action | 指定時間待機 |
| `BackUp` | Action | 後退 |
| `ClearEntireCostmap` | Action | コストマップの全クリア |

## カスタマイズのヒント

### リプランニング頻度を変更

```xml
<!-- 2秒に1回リプランニング -->
<RateController hz="0.5">
  <ComputePathToPose .../>
</RateController>
```

### リカバリー動作を追加

```xml
<SequenceStar name="RecoveryActions">
  <ClearEntireCostmap .../>
  <Spin spin_dist="3.14"/>  <!-- 180度回転 -->
  <Wait wait_duration="5"/>
  <BackUp backup_dist="0.5" backup_speed="0.15"/>
</SequenceStar>
```

### BT XML ファイルの指定方法

`nav2_params.yaml` の `bt_navigator` セクション：

```yaml
bt_navigator:
  ros__parameters:
    default_nav_to_pose_bt_xml: "/path/to/custom_bt.xml"
    default_nav_through_poses_bt_xml: "/path/to/patrol_bt.xml"
```

## 関連リンク

- [Nav2 Behavior Tree ドキュメント](https://docs.nav2.org/behavior_trees/index.html)
- [BT ノード一覧](https://docs.nav2.org/plugins/index.html#behavior-tree-nodes)
- [BehaviorTree.CPP v4 ドキュメント](https://www.behaviortree.dev/)
