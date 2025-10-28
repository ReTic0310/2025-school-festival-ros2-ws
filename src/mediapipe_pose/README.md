# MediaPipe Pose - ROS2 Body Pose Detection Package

MediaPipeを使用して体の姿勢を検出するROS2パッケージです。画像トピックから33個の体のランドマークを検出し、可視化画像と構造化されたランドマークデータを出力します。

## 機能

- **高精度検出**: MediaPipe Poseを使用した33個の体のランドマーク検出
- **リアルタイム処理**: 画像モードでの高速処理
- **カスタマイズ可能**: 各種パラメータを調整可能
- **可視化**: 骨格が描画された画像を出力
- **ROS2統合**: 標準的なROS2メッセージタイプを使用

## 検出されるランドマーク

MediaPipe Poseは以下の33個のランドマークを検出します:

- **顔部分** (0-10): 鼻、目(内側・外側)、耳、口
- **上半身** (11-16): 肩、肘、手首
- **手** (17-22): 親指、人差し指、小指、手の付け根
- **下半身** (23-28): 腰、膝、足首
- **足** (29-32): かかと、つま先

各ランドマークは以下の情報を持ちます:
- `x, y`: 正規化座標 (0.0-1.0)
- `z`: 深度情報
- `visibility`: 可視性スコア
- `presence`: 存在確率スコア

## 必要なパッケージ

### システム依存関係
```bash
# OpenCVのインストール
pip install opencv-python

# MediaPipeのインストール
pip install mediapipe

# その他の必要なパッケージ
pip install numpy
```

### ROS2依存関係
- `rclpy`
- `std_msgs`
- `sensor_msgs`
- `cv_bridge`

## ビルド

```bash
# ワークスペースのルートに移動
cd ~/ros2_tao_ws

# パッケージをビルド
colcon build --packages-select mediapipe_pose

# 環境設定
rostao
```

## 使い方

### 基本的な起動方法

```bash
# セットアップ
rostao

# ノードを起動
ros2 run mediapipe_pose pose_detector
```

### Launchファイルを使用した起動

```bash
# デフォルト設定で起動
ros2 launch mediapipe_pose pose_detector.launch.py

# カスタムトピック名で起動
ros2 launch mediapipe_pose pose_detector.launch.py \
  input_image_topic:=/my_camera/image_raw

# 全パラメータをカスタマイズ
ros2 launch mediapipe_pose pose_detector.launch.py \
  input_image_topic:=/camera/image_raw \
  model_complexity:=2 \
  min_detection_confidence:=0.8 \
  min_tracking_confidence:=0.8
```

## トピック

### Subscribe (入力)

- **`/camera/image_raw`** (`sensor_msgs/msg/Image`)
  - 入力画像ストリーム
  - カラー画像(BGR8形式)を想定

### Publish (出力)

- **`/mediapipe/pose_landmarks`** (`mediapipe_pose/msg/PoseLandmarks`)
  - 検出された体のランドマークデータ
  - 33個のランドマーク情報を含む配列

- **`/mediapipe/pose_image`** (`sensor_msgs/msg/Image`)
  - 骨格が描画された可視化画像
  - 入力画像に検出結果を重ねたもの

## パラメータ

### トピック設定

| パラメータ名 | 型 | デフォルト値 | 説明 |
|------------|-----|------------|------|
| `input_image_topic` | string | `/camera/image_raw` | 入力画像トピック名 |
| `output_landmarks_topic` | string | `/mediapipe/pose_landmarks` | 出力ランドマークトピック名 |
| `output_image_topic` | string | `/mediapipe/pose_image` | 出力画像トピック名 |

### 検出パラメータ

| パラメータ名 | 型 | デフォルト値 | 説明 |
|------------|-----|------------|------|
| `min_detection_confidence` | float | 0.7 | 検出の最小信頼度 (0.0-1.0) |
| `min_tracking_confidence` | float | 0.7 | トラッキングの最小信頼度 (0.0-1.0) |
| `min_presence_confidence` | float | 0.7 | ランドマーク存在の最小信頼度 (0.0-1.0) |
| `min_visibility_confidence` | float | 0.7 | ランドマーク可視性の最小信頼度 (0.0-1.0) |

### モデル設定

| パラメータ名 | 型 | デフォルト値 | 説明 |
|------------|-----|------------|------|
| `model_complexity` | int | 2 | モデルの複雑さ: 0(軽量), 1(標準), 2(高精度) |
| `enable_segmentation` | bool | false | セグメンテーションマスク生成の有効化 |
| `smooth_landmarks` | bool | true | ランドマークの平滑化を有効化 |

### その他

| パラメータ名 | 型 | デフォルト値 | 説明 |
|------------|-----|------------|------|
| `queue_size` | int | 10 | ROS2のキューサイズ |

## パラメータ調整のヒント

### 精度重視の設定
```bash
ros2 launch mediapipe_pose pose_detector.launch.py \
  model_complexity:=2 \
  min_detection_confidence:=0.8 \
  min_tracking_confidence:=0.8 \
  smooth_landmarks:=true
```

### 速度重視の設定
```bash
ros2 launch mediapipe_pose pose_detector.launch.py \
  model_complexity:=0 \
  min_detection_confidence:=0.5 \
  min_tracking_confidence:=0.5
```

### 厳格な検出設定(誤検出を減らす)
```bash
ros2 launch mediapipe_pose pose_detector.launch.py \
  model_complexity:=2 \
  min_detection_confidence:=0.9 \
  min_presence_confidence:=0.9 \
  min_visibility_confidence:=0.9
```

## トラブルシューティング

### 姿勢が検出されない場合

1. **信頼度の閾値を下げる**
   ```bash
   ros2 param set /pose_detector min_detection_confidence 0.5
   ```

2. **入力画像を確認する**
   ```bash
   ros2 topic echo /camera/image_raw
   ```

3. **モデルの複雑さを変更する**
   ```bash
   ros2 param set /pose_detector model_complexity 1
   ```

### パフォーマンスが低い場合

1. **モデルの複雑さを下げる**
   - `model_complexity` を 0 または 1 に設定

2. **平滑化を無効にする**
   - `smooth_landmarks` を false に設定

3. **キューサイズを調整**
   - `queue_size` を小さくする

## カスタムメッセージ

### PoseLandmark.msg
```
float32 x              # Normalized x coordinate (0.0-1.0)
float32 y              # Normalized y coordinate (0.0-1.0)
float32 z              # Depth coordinate
float32 visibility     # Visibility score (0.0-1.0)
float32 presence       # Presence score (0.0-1.0)
```

### PoseLandmarks.msg
```
std_msgs/Header header
PoseLandmark[] landmarks  # Array of 33 landmarks
```

## ライセンス

MIT License

## 参考リンク

- [MediaPipe Pose 公式ドキュメント](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)
- [MediaPipe GitHub](https://github.com/google-ai-edge/mediapipe)

## 著者

ifl_admin

## バージョン履歴

- **0.1.0** (2024-10-14): 初回リリース
  - MediaPipe Poseの基本的な統合
  - カスタムメッセージの実装
  - 高精度モード対応
