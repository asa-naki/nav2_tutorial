# Nav2 Keepout Zone / Speed Limit デモ

Nav2 の **Costmap Filters** 機能を使って、**侵入禁止区域（Keepout Zone）** と **速度制限区域（Speed Limit Zone）** を設定するチュートリアルです。

## 概要

Costmap Filters は、コストマップ上に事前定義した「フィルタマスク」画像を重ね合わせることで、特定のエリアに対して特殊なナビゲーション制約を適用します。

| フィルタ | 説明 | 適用先 |
|---------|------|--------|
| **KeepoutFilter** | マスク上の黒い領域を致命的コストとして扱い、プランナーが経路を迂回する | Global Costmap |
| **SpeedFilter** | マスク上のグレー値に応じてロボットの速度を制限する | Local Costmap |

## アーキテクチャ

```
┌──────────────────────┐    ┌───────────────────────────┐
│  keepout_mask.yaml   │───▶│ map_server                │
│  (keepout_mask.pgm)  │    │ (keepout_filter_mask_server)│──▶ /keepout_filter_mask
└──────────────────────┘    └───────────────────────────┘
                                       │
                            ┌──────────▼────────────────┐
                            │ costmap_filter_info_server │──▶ /keepout_filter_info
                            │ (type=0, keepout)          │        │
                            └───────────────────────────┘        ▼
                                                        ┌────────────────┐
                                                        │ KeepoutFilter  │
                                                        │ (global_costmap)│
                                                        └────────────────┘

┌────────────────────────┐  ┌───────────────────────────┐
│ speed_limit_mask.yaml  │─▶│ map_server                │
│ (speed_limit_mask.pgm) │  │ (speed_filter_mask_server) │──▶ /speed_filter_mask
└────────────────────────┘  └───────────────────────────┘
                                       │
                            ┌──────────▼────────────────┐
                            │ costmap_filter_info_server │──▶ /speed_filter_info
                            │ (type=1, speed limit)      │        │
                            └───────────────────────────┘        ▼
                                                        ┌────────────────┐
                                                        │  SpeedFilter   │
                                                        │ (local_costmap) │
                                                        └────────────────┘
```

## ファイル構成

```
nav2_keepout_zone_demo/
├── config/
│   └── nav2_keepout_params.yaml   # Nav2パラメータ（フィルタプラグイン設定含む）
├── launch/
│   └── keepout_nav.launch.py      # 起動ファイル
├── maps/
│   ├── keepout_mask.pgm           # 侵入禁止区域マスク画像
│   ├── keepout_mask.yaml          # マスクメタデータ
│   ├── speed_limit_mask.pgm       # 速度制限区域マスク画像
│   └── speed_limit_mask.yaml      # マスクメタデータ
├── scripts/
│   └── generate_keepout_mask.py   # マスク画像生成スクリプト
└── README.md
```

## 使い方

### 1. ビルド

```bash
cd ~/nav2_ws
colcon build --packages-select nav2_keepout_zone_demo
source install/setup.bash
```

### 2. 起動

```bash
ros2 launch nav2_keepout_zone_demo keepout_nav.launch.py
```

### 3. 動作確認

1. RViz2 で `2D Pose Estimate` を使ってロボットの初期位置を設定します
2. Global Costmap を表示し、keepout zone が致命的コスト（黒色）として表示されていることを確認します
3. `2D Goal Pose` で keepout zone 内へのゴールを指定すると、プランナーがその領域を迂回する経路を生成します
4. 速度制限区域を通過するとき、ロボットの速度が低下することを確認します

### 速度制限の確認方法

速度制限が適用されているか確認するには:

```bash
# 速度制限トピックを監視
ros2 topic echo /speed_limit

# cmd_vel の速度を監視
ros2 topic echo /cmd_vel --field linear.x
```

## マスク画像の仕組み

### Keepout Mask (`keepout_mask.pgm`)

- 白（254）= 自由空間（通行可能）
- 黒（0）= 侵入禁止区域

本デモでのマスク定義:
- **Zone 1**: ワールド座標 (1.25, 1.25) 〜 (2.75, 2.75) — 赤い箱の周辺を侵入禁止に設定
- **Zone 2**: ワールド座標 (-4.0, -3.0) 〜 (-2.0, -1.0) — マップ左下エリアを侵入禁止に設定

### Speed Limit Mask (`speed_limit_mask.pgm`)

- 白（254）= 速度制限なし
- グレー値（0〜100）= 速度制限のパーセンテージ

本デモでのマスク定義:
- **30% 速度制限**: X=-1〜1, Y=-4〜4 の中央通路
- **70% 速度制限**: ワールド座標 (-3, -3) 〜 (-1, -1) — 緑のシリンダー周辺

## パラメータ詳細

### CostmapFilterInfo Server パラメータ

| パラメータ | Keepout | Speed Limit | 説明 |
|-----------|---------|-------------|------|
| `type` | 0 | 1 | フィルタ種別（0=Keepout, 1=Speed） |
| `filter_info_topic` | `/keepout_filter_info` | `/speed_filter_info` | フィルタ情報のトピック |
| `mask_topic` | `/keepout_filter_mask` | `/speed_filter_mask` | マスクマップのトピック |
| `base` | — | 100.0 | 基準速度（%） |
| `multiplier` | — | -1.0 | 負の値 = パーセント制限モード |

### Speed Filter の速度計算

`multiplier` が負の場合（パーセント制限モード）:

```
速度制限 = base + multiplier × OccupancyGrid値
         = 100 + (-1) × 30 = 70%  (30%制限時 → 最大速度の70%まで)
         = 100 + (-1) × 70 = 30%  (70%制限時 → 最大速度の30%まで)
```

### コストマップのフィルタ設定（nav2_keepout_params.yaml）

```yaml
# Global costmap に KeepoutFilter を追加
global_costmap:
  global_costmap:
    ros__parameters:
      plugins: ["static_layer", "obstacle_layer", "inflation_layer"]
      filters: ["keepout_filter"]     # ← 追加
      keepout_filter:                  # ← 追加
        plugin: "nav2_costmap_2d::KeepoutFilter"
        enabled: True
        filter_info_topic: "/keepout_filter_info"

# Local costmap に SpeedFilter を追加
local_costmap:
  local_costmap:
    ros__parameters:
      plugins: ["voxel_layer", "inflation_layer"]
      filters: ["speed_filter"]       # ← 追加
      speed_filter:                    # ← 追加
        plugin: "nav2_costmap_2d::SpeedFilter"
        enabled: True
        filter_info_topic: "/speed_filter_info"
        speed_limit_topic: "/speed_limit"
```

> **ポイント**: フィルタは `plugins` ではなく `filters` キーで設定します。`plugins` はレイヤー（static, obstacle, inflation）、`filters` はフィルタ（keepout, speed）用です。

## カスタマイズ

### 独自のマスク画像を作成する

1. `scripts/generate_keepout_mask.py` を編集してゾーンを変更
2. スクリプトを実行してマスク画像を再生成

```bash
cd ~/nav2_ws/src/nav2_tutorial/nav2_keepout_zone_demo
python3 scripts/generate_keepout_mask.py
```

### GIMP / Photoshop でマスクを作成する

1. 元のマップ画像と同じサイズ・解像度の PGM ファイルを作成
2. Keepout mask: 通行可能エリアを白(254)、禁止エリアを黒(0) で塗る
3. Speed mask: 制限強度をグレースケール値(0-100)で塗る
4. 対応する `.yaml` ファイルのメタデータを更新

### Preferred Lanes（推奨経路）を追加する

KeepoutFilter はマスク画像の OccGridValue に応じて以下の動作が可能です:
- 値 = 0（Occupied）→ 致命的コスト（侵入禁止）
- 値 = 1〜252 → OccGridValue をコストとして適用（推奨/非推奨レーン）
- 値 = 254（Free）→ フィルタなし

グレースケール値を使えば、「通りたくないエリア」の強度を段階的に設定できます。

## トラブルシューティング

| 問題 | 対処法 |
|------|--------|
| Keepout zone が表示されない | `/keepout_filter_info`、`/keepout_filter_mask` トピックが publish されているか確認 |
| 経路が keepout zone を通る | `filters` キーが正しく設定されているか確認（`plugins` ではない） |
| 速度制限が効かない | `speed_filter` が local_costmap の `filters` に追加されているか確認 |
| マスクが地図と重ならない | マスクの `resolution`、`origin`、画像サイズが元の地図と一致しているか確認 |
| filter mask server が起動しない | `lifecycle_manager_costmap_filters` のログを確認 |

## 参考リンク

- [Nav2 Costmap Filters](https://docs.nav2.org/configuration/packages/costmap-plugins/keepout_filter.html)
- [Nav2 Speed Filter](https://docs.nav2.org/configuration/packages/costmap-plugins/speed_filter.html)
- [Costmap Filter Info Server](https://docs.nav2.org/configuration/packages/configuring-map-server.html#costmap-filter-info-server)
