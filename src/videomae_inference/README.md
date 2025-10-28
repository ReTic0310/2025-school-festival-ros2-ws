# VideoMAE Inference

VideoMAEV2モデルを使用したリアルタイム動画分類のためのROS2パッケージです。

## 概要

このパッケージは、ファインチューニング済みのVideoMAEV2モデルを使用して、ROS2環境でリアルタイムに動画分類を行います。Webカメラなどから配信される映像ストリーム（sensor_msgs/Image型）をサブスクライブし、推論結果をパブリッシュします。

## 主な機能

- **リアルタイム推論**: 連続的な映像ストリームから動画分類を実行
- **フレームバッファリング**: VideoMAEに必要な複数フレーム（デフォルト16フレーム）を自動的にバッファリング
- **安定性チェック**: 70%以上の確率で0.2秒間連続して同じ結果が得られた場合のみ出力
- **GPU対応**: 利用可能な場合は自動的にGPUを使用
- **パラメータ設定**: launchファイルで簡単にパラメータ調整可能

## 環境要件

- ROS2 Jazzy
- Python 3.10+
- CUDA（GPU使用時）
- ファインチューニング済みVideoMAEV2モデル

## セットアップ

### 1. 仮想環境の有効化

```bash
rostao
```

**重要**: `rostao`コマンドを実行することで、自動的に仮想環境が有効化され、ROS_DOMAIN_IDも設定されます。

### 2. 依存パッケージのインストール

#### オプション1: 統合セットアップ（推奨）

このスクリプトが自動的にcv_bridgeのセットアップとPythonパッケージのインストールを行います：

```bash
cd ~/ros2_tao_ws/src/videomae_inference
./scripts/setup_venv.sh
```

**スクリプトの動作：**
1. cv_bridgeの存在をチェック（ワークスペース内とシステム）
2. 存在しない場合、インタラクティブに選択肢を提示：
   - **1) Git からクローン（推奨）**: rolling/iron/humbleブランチを自動的に試行
   - **2) apt からインストール**: システムパッケージとしてインストール
   - **3) スキップ**: 後でインストール
3. 必要なPythonパッケージをvenv内にインストール
4. 次のステップを表示（cv_bridgeのステータスに応じて適切なビルドコマンドを提示）

**重要**: スクリプトは複数のブランチ（rolling → iron → humble）を自動的に試行するため、Jazzyで確実に動作します。

#### オプション2: 手動セットアップ

##### cv_bridgeのセットアップ

**方法A: Gitからクローン（venv環境で完結）**

```bash
cd ~/ros2_tao_ws/src/videomae_inference
./scripts/setup_cv_bridge.sh
```

このスクリプトは複数のブランチ（rolling → iron → humble）を自動的に試行します。
- Jazzy用の専用ブランチがないため、最新のrollingブランチから試行
- 失敗した場合は、次のブランチ（iron、humble）を自動的に試行
- すべて失敗した場合は、aptからのインストール方法を提示

**方法B: aptからインストール（シンプル）**

```bash
sudo apt update
sudo apt install ros-jazzy-cv-bridge
```

##### Pythonパッケージのインストール

```bash
cd ~/ros2_tao_ws/src/videomae_inference
pip install -r requirements.txt
```

#### システム依存パッケージ

OpenCVの開発パッケージをインストール：

```bash
sudo apt update
sudo apt install libopencv-dev python3-opencv
```

### 3. パッケージのビルド

cv_bridgeをGitからクローンした場合：

```bash
cd ~/ros2_tao_ws
colcon build --packages-select cv_bridge videomae_inference
```

cv_bridgeをaptでインストールした場合：

```bash
cd ~/ros2_tao_ws
colcon build --packages-select videomae_inference
```

### 4. ワークスペースのソース

```bash
rostao
```

## 使用方法

### 基本的な起動方法

```bash
ros2 launch videomae_inference videomae_inference.launch.py \
  model_path:=/path/to/your/videomae/model
```

### パラメータ付き起動

```bash
ros2 launch videomae_inference videomae_inference.launch.py \
  model_path:=/path/to/your/videomae/model \
  input_topic:=/camera/image_raw \
  output_topic:=/videomae/classification \
  confidence_threshold:=0.75 \
  stable_duration:=0.3
```

### 直接ノードを起動

```bash
ros2 run videomae_inference videomae_inference_node \
  --ros-args \
  -p model_path:=/path/to/your/videomae/model \
  -p input_topic:=/camera/image_raw \
  -p output_topic:=/videomae/classification
```

## パラメータ

| パラメータ名 | デフォルト値 | 説明 |
|------------|------------|------|
| `model_path` | (必須) | ファインチューニング済みVideoMAEモデルのパス |
| `input_topic` | `/camera/image_raw` | 入力映像トピック（sensor_msgs/Image） |
| `output_topic` | `/videomae/classification` | 出力分類トピック（std_msgs/String） |
| `num_frames` | `16` | 推論に使用するフレーム数 |
| `confidence_threshold` | `0.7` | 結果を出力する最小信頼度（0.0-1.0） |
| `stable_duration` | `0.2` | 安定した予測と判断するまでの時間（秒） |
| `frame_skip` | `1` | フレームスキップ数（1=全フレーム処理） |

## トピック

### サブスクライブ

- `input_topic` (sensor_msgs/Image): 入力映像ストリーム

### パブリッシュ

- `output_topic` (std_msgs/String): 分類結果のクラス名

## 動作の仕組み

1. **フレームバッファリング**: 入力映像から連続するフレームをバッファに蓄積
2. **推論実行**: バッファが満たされたら（デフォルト16フレーム）、VideoMAEモデルで推論
3. **安定性チェック**:
   - 信頼度が70%以上
   - 0.2秒間（デフォルト）連続して同じクラスを予測
4. **結果出力**: 条件を満たした場合のみ、クラス名をパブリッシュ（同じ結果の重複出力は避ける）

## 動作確認

### 推論結果のモニタリング

```bash
ros2 topic echo /videomae/classification
```

### ログの確認

```bash
ros2 run videomae_inference videomae_inference_node \
  --ros-args --log-level debug
```

## トラブルシューティング

### モデルが読み込めない

- モデルパスが正しいか確認
- モデルディレクトリに `config.json` と `pytorch_model.bin` が存在するか確認

### GPU が認識されない

```bash
python3 -c "import torch; print(torch.cuda.is_available())"
```

### cv_bridge のエラー

**エラー例1**: `ModuleNotFoundError: No module named 'cv_bridge'`

**解決方法1: Gitからクローン（推奨）**

```bash
cd ~/ros2_tao_ws/src/videomae_inference
./scripts/setup_cv_bridge.sh
cd ~/ros2_tao_ws
colcon build --packages-select cv_bridge
rostao
```

**解決方法2: aptでインストール**

```bash
sudo apt update
sudo apt install ros-jazzy-cv-bridge
```

---

**エラー例2**: `fatal: Remote branch jazzy not found in upstream origin`

このエラーは、vision_opencvリポジトリにjazzy専用のブランチが存在しないために発生します。

**解決方法**: 改善されたスクリプトを使用

更新された `setup_cv_bridge.sh` スクリプトは、複数のブランチ（rolling → iron → humble）を自動的に試行します：

```bash
cd ~/ros2_tao_ws/src/videomae_inference
./scripts/setup_cv_bridge.sh
```

スクリプトが自動的に：
1. rollingブランチを試行（最新開発版、Jazzyと互換性あり）
2. 失敗した場合はironブランチを試行
3. それも失敗した場合はhumbleブランチを試行
4. すべて失敗した場合は代替手段を提示

**手動での対処**:

```bash
cd ~/ros2_tao_ws/src
# rollingブランチを使用
git clone https://github.com/ros-perception/vision_opencv.git -b rolling
```

### 仮想環境の問題

```bash
# 仮想環境を再度有効化
rostao

# パッケージの再インストール
cd ~/ros2_tao_ws/src/videomae_inference
./scripts/setup_venv.sh
```

## パッケージ構造

```
videomae_inference/
├── launch/
│   └── videomae_inference.launch.py    # Launchファイル
├── resource/
│   └── videomae_inference               # リソースマーカー
├── scripts/
│   ├── setup_venv.sh                    # 統合セットアップスクリプト
│   └── setup_cv_bridge.sh               # cv_bridgeセットアップスクリプト
├── videomae_inference/
│   ├── __init__.py
│   └── videomae_inference_node.py       # メインノード
├── package.xml                          # パッケージ定義
├── setup.py                             # Pythonセットアップ
├── setup.cfg                            # セットアップ設定
├── requirements.txt                     # Python依存パッケージ
└── README.md                            # このファイル
```

## cv_bridgeについて

このパッケージはcv_bridgeに依存しています。cv_bridgeはROS ImageメッセージをOpenCV形式に変換するために必要です。

### インストール方法の選択

**方法1: Gitからクローン（推奨、venv環境で完結）**
- ワークスペース内にcv_bridgeのソースコードをクローン
- venv環境内でビルドされるため、環境が完全に分離される
- `./scripts/setup_cv_bridge.sh`を実行するだけでセットアップ可能

**方法2: aptからインストール（シンプル）**
- システムパッケージとしてインストール
- より簡単だが、システム全体に影響する
- `sudo apt install ros-jazzy-cv-bridge`でインストール

どちらの方法でも正常に動作しますが、venv環境で完結させたい場合は方法1を推奨します。

## ライセンス

MIT

## 作成者

ifl_admin

## 参考

- [VideoMAE](https://github.com/MCG-NJU/VideoMAE)
- [Hugging Face Transformers](https://huggingface.co/docs/transformers/)
- [ROS2 Documentation](https://docs.ros.org/en/jazzy/)
