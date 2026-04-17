# nav2_planner_comparison — 複数プランナー比較チュートリアル

Nav2 で利用できる複数のグローバルプランナーを同じ環境で比較するチュートリアルです。
LaunchArgument でプランナーを切り替え、経路の違いを視覚的に確認できます。

## 前提条件

- ROS2 Jazzy
- Gazebo Harmonic
- `simple_robot_bringup` パッケージがビルド済み

```bash
sudo apt install ros-jazzy-nav2-smac-planner ros-jazzy-nav2-theta-star-planner
```

## 概要

このデモでは以下の4つのプランナーを比較できます：

| プランナー | プラグイン | 特徴 |
|-----------|----------|------|
| **NavfnPlanner** | `nav2_navfn_planner::NavfnPlanner` | Dijkstra/A* ベース。シンプルで安定。差動二輪向け |
| **SmacPlanner2D** | `nav2_smac_planner::SmacPlanner2D` | 改良型 2D A*。NavFn より効率的な探索 |
| **SmacPlannerHybrid** | `nav2_smac_planner::SmacPlannerHybrid` | Hybrid-A*。旋回半径制約を考慮。車両型向け |
| **Theta\*Planner** | `nav2_theta_star_planner::ThetaStarPlanner` | Any-angle 経路。グリッドに拘束されない直線的な経路 |

## ファイル構成

```
nav2_planner_comparison/
├── config/
│   ├── navfn_params.yaml           # NavfnPlanner パラメータ
│   ├── smac2d_params.yaml          # SmacPlanner2D パラメータ
│   ├── smac_hybrid_params.yaml     # SmacPlannerHybrid パラメータ
│   └── theta_star_params.yaml      # ThetaStarPlanner パラメータ
├── launch/
│   └── planner_comparison.launch.py  # プランナー切替起動ファイル
├── worlds/
│   └── complex_maze.sdf           # 複雑な迷路ワールド
├── CMakeLists.txt
├── package.xml
└── README.md
```

## 使い方

### 1. ビルド

```bash
cd ~/workspace/nav2_ws
colcon build --packages-select nav2_planner_comparison
source install/setup.bash
```

### 2. プランナーを指定して起動

```bash
# NavfnPlanner（デフォルト）
ros2 launch nav2_planner_comparison planner_comparison.launch.py

# SmacPlanner2D
ros2 launch nav2_planner_comparison planner_comparison.launch.py planner:=smac2d

# SmacPlannerHybrid
ros2 launch nav2_planner_comparison planner_comparison.launch.py planner:=smac_hybrid

# Theta*Planner
ros2 launch nav2_planner_comparison planner_comparison.launch.py planner:=theta_star
```

### 3. RViz2 でゴールを指定

「2D Goal Pose」で迷路の奥にゴールを設定し、各プランナーの経路の違いを観察します。

## プランナー比較ポイント

### 比較しやすいゴール設定

迷路ワールドでの推奨テストケース：

| テスト | 始点 | 終点 | 観察ポイント |
|--------|------|------|-------------|
| 狭路通過 | (0, 0) | (3, -4) | 狭い通路を通れるか |
| 迂回路 | (0, 0) | (-3, 3) | どちらの経路を選ぶか |
| 行き止まり回避 | (0, 0) | (-3, -4) | 行き止まりを避けるか |

### 各プランナーの特性

**NavfnPlanner (Dijkstra)**
- ✅ 最短距離を保証
- ✅ 計算が高速
- ❌ グリッドに沿ったジグザグ経路
- ❌ ロボットの運動学的制約は未考慮

**SmacPlanner2D**
- ✅ NavfnPlanner より効率的な探索
- ✅ コスト勾配による障害物回避
- ✅ 内蔵のスムーザー
- ❌ 運動学的制約は未考慮

**SmacPlannerHybrid**
- ✅ 旋回半径制約を考慮した実現可能な経路
- ✅ Dubin / Reeds-Shepp 曲線で滑らかな経路
- ⚠️ 計算コストが高い
- ⚠️ 差動二輪ではオーバースペックの場合あり

**Theta\*Planner**
- ✅ グリッドに拘束されない直線的な経路
- ✅ 後処理なしで滑らかな経路
- ✅ A* と同等の計算コスト
- ❌ 運動学的制約は未考慮

## 関連リンク

- [NavfnPlanner ドキュメント](https://docs.nav2.org/configuration/packages/configuring-navfn.html)
- [SmacPlanner ドキュメント](https://docs.nav2.org/configuration/packages/configuring-smac-planner.html)
- [Theta\*Planner ドキュメント](https://docs.nav2.org/configuration/packages/configuring-thetastar.html)
