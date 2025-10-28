# VideoMAE リアルタイム行動認識システム

VideoMAE V2を使用したリアルタイム行動認識システム with ROS2 (Jazzy)

## 目次

- [システム構成](#システム構成)
- [クイックスタート](#クイックスタート)
- [使用方法](#使用方法)
- [利用可能なモデル](#利用可能なモデル)
- [ビューアーノード](#ビューアーノード)
- [RVMマッティング](#rvmマッティング)
- [トピック情報](#トピック情報)
- [トラブルシューティング](#トラブルシューティング)

---

## システム構成

### コンポーネント

1. **usb_cam_node**: USBカメラからの映像取得
2. **rvm_matting_node** (オプション): Robust Video Mattingによる人物切り抜き
3. **videomae_inference_node**: VideoMAE V2による行動認識
4. **videomae_viewer_node** (オプション): 1920x1080 HD ビューアー

### システム要件

- ROS2 Jazzy
- CUDA対応GPU (推奨: RTX 4070 Ti 以上)
- Python 3.10+
- Ubuntu 24.04

### GPU メモリ使用量 (RTX 4070 Ti 12GB)

- VideoMAE V2: 約700 MB
- RVM ResNet50: 約800 MB
- **合計**: 約1.5 GB
- **空きメモリ**: 約10.5 GB

---

## クイックスタート

### 最も簡単な起動方法

```bash
# VideoMAE V3モデルで起動（信頼度45%以上）
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3
```

### ビューアーで確認

別のターミナルで：

```bash
rostao
ros2 run videomae_inference videomae_viewer_node
```

### 終了方法

- メインシステム: **Ctrl+C**
- ビューアー: **Q** または **ESC** キー

---

## 使用方法

### 基本コマンド

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh <モデル名> [オプション]
```

### 例

#### 1. デフォルト設定（生映像、信頼度45%）

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3
```

#### 2. 信頼度を60%に変更

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3 --confidence 0.60
```

#### 3. RVMマッティングを有効化

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3 --use-matted
```

#### 4. すべてのオプションを組み合わせ

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3 \
    --use-matted \
    --background-color "#118AB2" \
    --confidence 0.70
```

### 利用可能なオプション

| オプション | デフォルト | 説明 | 例 |
|-----------|-----------|------|-----|
| `--confidence <値>` | 0.45 | 信頼度閾値（0.0〜1.0）<br>この値以上の予測のみ配信 | `--confidence 0.60` |
| `--use-matted` | false | RVMマッティングを有効化 | `--use-matted` |
| `--background-color <色>` | #00C8C8 | マッティング背景色（16進数） | `--background-color "#118AB2"` |

---

## 利用可能なモデル

### モデル一覧

| モデル名 | クラス数 | 説明 |
|---------|---------|------|
| `videomae_v1` | 8クラス | 初期モデル |
| `videomae_v2` | 8クラス | 再学習モデル |
| `videomae_v3` | 9クラス | 最新モデル（**推奨**） |

### 認識可能なアクション（videomae_v3）

9クラス:
- `backward` - 後退
- `down` - 下
- `forward` - 前進
- `grab` - 掴む
- `left` - 左
- `none` - 何もしていない
- `release` - 離す
- `right` - 右
- `up` - 上

---

## ビューアーノード

### 特徴

- **1920x1080 HD解像度**
- **モダンなUI**: ダークテーマ、グラデーション、角丸パネル
- **リアルタイム情報表示**:
  - 検出されたアクション（大きく表示）
  - 信頼度パーセンテージ
  - FPSカウンター
  - アニメーション付き信頼度バー
  - アクション別カラーコーディング

### 起動方法

```bash
rostao
ros2 run videomae_inference videomae_viewer_node
```

### パラメータ

デフォルトパラメータを変更する場合：

```bash
ros2 run videomae_inference videomae_viewer_node \
    --ros-args \
    -p image_topic:=/camera/image_raw \
    -p classification_topic:=/videomae/classification \
    -p display_width:=1920 \
    -p display_height:=1080
```

### カラーコード

各アクションに対応した色：

- `backward` - オレンジ
- `down` - 紫
- `forward` - 緑
- `grab` - ライトオレンジ
- `left` - 青
- `none` - グレー
- `release` - シアン
- `right` - マゼンタ
- `up` - 黄色

---

## RVMマッティング

Robust Video Matting (RVM) ResNet50を使用して、リアルタイムで人物を切り抜き、背景を指定した色に置き換えます。

### マッティングを有効化

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3 --use-matted
```

### 推奨背景色

| 色コード | 名前 | 特徴 |
|---------|------|------|
| `#00C8C8` | シアン (デフォルト) | 肌色と対照的、クロマキー合成向き |
| `#00B4D8` | 青寄りシアン | より青く、服とかぶりにくい |
| `#118AB2` | 深い青 | 暗めで人物が目立つ、ノイズ少ない |

### 背景色の選び方

1. **肌色と対照的な色**: シアン系、青系がベスト
2. **服装を考慮**: 一般的な服装（白、黒、ベージュ、ネイビー）と被らない色
3. **VideoMAEへの影響**: 極端に明るい色や暗い色は避ける

---

## トピック情報

### 配信されるトピック

#### 分類結果

- **トピック名**: `/videomae/classification`
- **メッセージ型**: `std_msgs/String`
- **形式**: `"action (XX.X%)"`
- **例**: `"forward (67.3%)"`, `"grab (81.2%)"`

#### カメラ映像

- **生映像**: `/camera/image_raw` (sensor_msgs/Image)
- **マッティング後**: `/camera/image_matted` (sensor_msgs/Image)

### トピックの確認方法

#### 分類結果をリアルタイムで確認

```bash
rostao
ros2 topic echo /videomae/classification --field data
```

出力例：
```
forward (67.3%)
forward (71.2%)
left (55.8%)
grab (82.1%)
```

#### トピック一覧を表示

```bash
rostao
ros2 topic list
```

#### トピックの詳細情報

```bash
rostao
ros2 topic info /videomae/classification
```

### システム構成図

#### 生映像モード

```
usb_cam_node
  └─> /camera/image_raw

videomae_inference_node
  ├─ Subscribe: /camera/image_raw
  └─ Publish: /videomae/classification

videomae_viewer_node (オプション)
  ├─ Subscribe: /camera/image_raw
  └─ Subscribe: /videomae/classification
```

#### マッティングモード

```
usb_cam_node
  └─> /camera/image_raw

rvm_matting_node
  ├─ Subscribe: /camera/image_raw
  └─ Publish: /camera/image_matted

videomae_inference_node
  ├─ Subscribe: /camera/image_matted
  └─ Publish: /videomae/classification

videomae_viewer_node (オプション)
  ├─ Subscribe: /camera/image_matted (or /camera/image_raw)
  └─ Subscribe: /videomae/classification
```

---

## トラブルシューティング

### 1. usb_camがクラッシュする

**症状**: `[ERROR] process has died [exit code -6]`

**解決方法**:

```bash
# すべてのROSプロセスを終了
pkill -9 -f ros

# カメラデバイスを解放
fuser -k /dev/video0 2>/dev/null

# 再起動
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3
```

### 2. 分類結果が配信されない

**原因**: 信頼度が閾値以下

**解決方法**:

```bash
# 信頼度閾値を下げる
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v3 --confidence 0.30
```

### 3. マッティング映像が表示されない

**確認項目**:

1. RVMノードが起動しているか確認:
   ```bash
   rostao
   ros2 node list | grep rvm
   ```

2. マッティングトピックが配信されているか確認:
   ```bash
   rostao
   ros2 topic hz /camera/image_matted
   ```

3. `--use-matted`フラグを付けたか確認

### 4. ビューアーがフリーズする

**解決方法**: 新しいビューアーノードは安定しているはずですが、問題がある場合：

```bash
# ビューアーを再起動
pkill -9 -f videomae_viewer_node
rostao
ros2 run videomae_inference videomae_viewer_node
```

### 5. RVMモデルのダウンロードエラー

**解決方法**:

```bash
source /home/ifl_admin/ros2_tao_ws/.venv/bin/activate
python -c "import torch; torch.hub.load('PeterL1n/RobustVideoMatting', 'resnet50', trust_repo=True)"
```

### 6. NumPy互換性エラー

**症状**: `A module that was compiled using NumPy 1.x cannot be run in NumPy 2.x`

**解決方法**:

```bash
source /home/ifl_admin/ros2_tao_ws/.venv/bin/activate
pip install "numpy<2.0"
```

---

## 高度な使用方法

### Launch ファイルで直接起動

```bash
rostao
ros2 launch videomae_inference videomae_with_camera.launch.py \
    model_path:=/home/ifl_admin/ros2_tao_ws/models/videomae_v3 \
    use_matting:=true \
    background_color:="#00C8C8" \
    confidence_threshold:=0.60 \
    downsample_ratio:=0.25 \
    rvm_model_type:=resnet50
```

### 利用可能なLaunchパラメータ

| パラメータ | デフォルト | 説明 |
|-----------|-----------|------|
| `model_path` | videomae_v1 | モデルディレクトリのパス |
| `use_matting` | false | RVMマッティングを有効化 |
| `background_color` | #00C8C8 | マッティング背景色 |
| `confidence_threshold` | 0.45 | 信頼度閾値 |
| `num_frames` | 16 | 推論に使用するフレーム数 |
| `frame_skip` | 1 | フレームスキップ (1=全フレーム) |
| `downsample_ratio` | 0.25 | RVMダウンサンプル比率 |
| `rvm_model_type` | resnet50 | RVMモデルタイプ |

### ノードの個別起動

個別にノードを起動する場合：

```bash
# 1. カメラノード
rostao
ros2 run usb_cam usb_cam_node_exe --ros-args \
    -p video_device:=/dev/video0 \
    -r /image_raw:=/camera/image_raw

# 2. (オプション) RVMマッティングノード
rostao
ros2 run videomae_inference rvm_matting_node --ros-args \
    -p input_topic:=/camera/image_raw \
    -p output_topic:=/camera/image_matted

# 3. VideoMAE推論ノード
rostao
ros2 run videomae_inference videomae_inference_node --ros-args \
    -p model_path:=/home/ifl_admin/ros2_tao_ws/models/videomae_v3 \
    -p input_topic:=/camera/image_raw

# 4. (オプション) ビューアーノード
rostao
ros2 run videomae_inference videomae_viewer_node
```

---

## 開発情報

### パッケージ構成

```
ros2_tao_ws/
├── models/
│   ├── videomae_v1/         # 8クラスモデル
│   ├── videomae_v2/         # 8クラス再学習モデル
│   └── videomae_v3/         # 9クラスモデル (推奨)
├── src/
│   └── videomae_inference/
│       ├── videomae_inference/
│       │   ├── videomae_inference_node.py
│       │   ├── rvm_matting_node.py
│       │   └── videomae_viewer_node.py
│       ├── launch/
│       │   └── videomae_with_camera.launch.py
│       └── setup.py
├── run_videomae_select_model.sh
└── README.md
```

### パッケージのビルド

```bash
rostao
colcon build --packages-select videomae_inference
```

---

## 参考リンク

- [VideoMAE (GitHub)](https://github.com/MCG-NJU/VideoMAE)
- [Robust Video Matting (GitHub)](https://github.com/PeterL1n/RobustVideoMatting)
- [ROS2 Jazzy Documentation](https://docs.ros.org/en/jazzy/index.html)

---

## ライセンス

このプロジェクトは研究・開発目的で使用されます。

---

## 更新履歴

- **2025-10-28**: VideoMAE V3 (9クラス) 追加、ビューアーUI刷新 (1920x1080 HD)
- **2025-10-28**: `--confidence`オプション追加
- **2025-10-27**: RVM Matting統合
- **2025-10-26**: 初期リリース
