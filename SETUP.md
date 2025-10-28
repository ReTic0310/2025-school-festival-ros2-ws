# セットアップガイド

このドキュメントでは、リポジトリをクローンした後の初期セットアップ手順を説明します。

---

## 📋 前提条件

### システム要件

- **OS**: Ubuntu 24.04 LTS
- **ROS2**: Jazzy Jalisco
- **Python**: 3.10以上
- **GPU**: CUDA対応GPU (推奨: RTX 4070 Ti 以上、最低12GB VRAM)
- **ストレージ**: 10GB以上の空き容量

### 必要なシステムパッケージ

```bash
sudo apt update
sudo apt install -y \
    python3-pip \
    python3-venv \
    python3-colcon-common-extensions \
    ros-jazzy-cv-bridge \
    ros-jazzy-usb-cam \
    ros-jazzy-image-transport \
    v4l-utils \
    git
```

---

## 🚀 セットアップ手順

### 1. リポジトリのクローン

**重要**: このリポジトリはGitサブモジュールを使用しているため、`--recursive`オプションが必要です。

```bash
cd ~
git clone --recursive <your-repository-url> ros2_tao_ws
cd ros2_tao_ws
```

**既にクローン済みの場合**は、サブモジュールを初期化してください:

```bash
cd ~/ros2_tao_ws
git submodule update --init --recursive
```

**含まれるサブモジュール**:
- `src/crane_plus` - CRANE+ V2 ロボットアーム制御パッケージ
- `src/rtsp_camera` - RTSPカメラノード
- `src/vision_opencv` - OpenCV/cv_bridge パッケージ

### 2. Python仮想環境のセットアップ

```bash
# 仮想環境を作成
python3 -m venv .venv

# 仮想環境を有効化
source .venv/bin/activate

# pipをアップグレード
pip install --upgrade pip

# 必要なPythonパッケージをインストール
pip install \
    torch torchvision torchaudio \
    transformers \
    opencv-python \
    mediapipe \
    numpy
```

**注意**: NumPy 2.x との互換性問題がある場合は、以下を実行してください:

```bash
pip install "numpy<2.0"
```

### 3. ROS2パッケージのビルド

```bash
# ワークスペースのルートに移動
cd ~/ros2_tao_ws

# colconでビルド
colcon build --symlink-install

# エラーが出た場合は、個別にビルド
colcon build --packages-select videomae_inference
colcon build --packages-select mediapipe_pose
```

### 4. 環境設定スクリプトの作成

#### 4.1 envscriptディレクトリの作成

```bash
mkdir -p ~/envscript
```

#### 4.2 ros_tao_ws.sh の作成

`~/envscript/ros_tao_ws.sh` を以下の内容で作成:

```bash
#!/usr/bin/env bash

VENV="$HOME/ros2_tao_ws/.venv"

# 1. Python venv 有効化
if [ -d "$VENV" ]; then
    source "$VENV/bin/activate"
else
    echo "Error: Virtual environment not found at $VENV"
    return 1
fi

# 2. PYTHONPATH 設定
PY_SITE="$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
export PYTHONPATH="$PY_SITE:$PYTHONPATH"

# 3. ROS2 環境セットアップ
if [ -f "$HOME/ros2_tao_ws/install/local_setup.bash" ]; then
    source "$HOME/ros2_tao_ws/install/local_setup.bash"
else
    echo "Error: ROS2 workspace not built. Run 'colcon build' first."
    return 1
fi

# 4. ROS ドメイン ID 設定 (必要に応じて変更)
export ROS_DOMAIN_ID=3

echo "✓ Activated venv at $VENV"
echo "✓ ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
```

#### 4.3 実行権限の付与

```bash
chmod +x ~/envscript/ros_tao_ws.sh
```

#### 4.4 エイリアスの設定（オプション）

`~/.bashrc` に以下を追加:

```bash
alias rostao='source ~/envscript/ros_tao_ws.sh'
```

反映:

```bash
source ~/.bashrc
```

### 5. モデルファイルの配置

VideoMAEモデルは、Gitリポジトリには含まれていません（ファイルサイズが大きいため）。

#### 5.1 モデルディレクトリの作成

```bash
cd ~/ros2_tao_ws
mkdir -p models/videomae_v3
```

#### 5.2 モデルファイルの取得

以下のいずれかの方法でモデルを取得してください:

**方法A: 学習済みモデルをコピー**

別の場所に保存されている学習済みモデルをコピー:

```bash
cp -r /path/to/your/trained/videomae_v3/* ~/ros2_tao_ws/models/videomae_v3/
```

**方法B: Hugging Face からダウンロード**

Hugging Faceに公開されている場合:

```bash
# Hugging Face CLIをインストール
pip install huggingface_hub

# モデルをダウンロード（例）
huggingface-cli download <username>/<model-name> --local-dir ~/ros2_tao_ws/models/videomae_v3
```

**方法C: 手動でファイルを配置**

最低限必要なファイル:
- `config.json`
- `preprocessor_config.json`
- `model.safetensors` または `pytorch_model.bin`

詳細は `models/README.md` を参照してください。

#### 5.3 モデルファイルの確認

```bash
ls -la ~/ros2_tao_ws/models/videomae_v3/
```

以下のファイルが存在することを確認:
- config.json
- preprocessor_config.json
- model.safetensors (または pytorch_model.bin)

### 6. RVMモデルのダウンロード

Robust Video Matting (RVM) モデルは、初回起動時に自動的にダウンロードされます。
事前にダウンロードする場合:

```bash
source ~/ros2_tao_ws/.venv/bin/activate
python -c "import torch; torch.hub.load('PeterL1n/RobustVideoMatting', 'resnet50', trust_repo=True)"
```

### 7. USBカメラの確認

```bash
# カメラデバイスの確認
v4l2-ctl --list-devices

# カメラの動作確認
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0
```

別のターミナルで:

```bash
rostao
ros2 topic hz /image_raw
```

---

## ✅ セットアップの確認

### 1. 環境の有効化

```bash
rostao
```

以下のメッセージが表示されれば成功:
```
✓ Activated venv at /home/<user>/ros2_tao_ws/.venv
✓ ROS_DOMAIN_ID=3
```

### 2. ノードの起動テスト

```bash
rostao
ros2 run videomae_inference videomae_inference_node --ros-args -p model_path:=~/ros2_tao_ws/models/videomae_v3
```

エラーが出なければセットアップ完了です！

### 3. 完全システムの起動

```bash
~/ros2_tao_ws/run_videomae_select_model.sh videomae_v3
```

別のターミナルで:

```bash
rostao
ros2 run videomae_inference videomae_viewer_node
```

---

## 🔧 トラブルシューティング

### エラー: "No module named 'cv_bridge'"

**解決方法**:

```bash
# cv_bridgeのセットアップスクリプトを実行
cd ~/ros2_tao_ws/src/videomae_inference/scripts
chmod +x setup_cv_bridge.sh
./setup_cv_bridge.sh
```

### エラー: "RuntimeError: CUDA out of memory"

**解決方法**:

1. 他のGPUプロセスを終了
2. `downsample_ratio` を大きくする（例: 0.5）
3. RVMマッティングを無効化

### エラー: "usb_cam_node has died"

**解決方法**:

```bash
# カメラデバイスを解放
fuser -k /dev/video0 2>/dev/null

# すべてのROSプロセスを終了
pkill -9 -f ros

# 再起動
~/ros2_tao_ws/run_videomae_select_model.sh videomae_v3
```

### NumPy互換性エラー

**症状**: `A module that was compiled using NumPy 1.x cannot be run in NumPy 2.x`

**解決方法**:

```bash
source ~/ros2_tao_ws/.venv/bin/activate
pip install "numpy<2.0"
```

### サブモジュールが正しくクローンされない

**症状**: `src/crane_plus`、`src/rtsp_camera`、`src/vision_opencv` が空のディレクトリ

**解決方法**:

```bash
cd ~/ros2_tao_ws
git submodule update --init --recursive
```

---

## 🔄 サブモジュールの管理

### サブモジュールを最新版に更新

特定のサブモジュールを最新版に更新する場合:

```bash
cd ~/ros2_tao_ws/src/crane_plus
git checkout jazzy
git pull
cd ../..
git add src/crane_plus
git commit -m "Update crane_plus submodule"
```

### すべてのサブモジュールを最新版に更新

```bash
cd ~/ros2_tao_ws
git submodule update --remote --merge
```

### サブモジュールの状態確認

```bash
git submodule status
```

出力例:
```
 664747b9161d6aa40fceb5daf9620ef199467477 src/crane_plus (3.0.0)
 6b0680f1875cd0d00039a3b1b46e52800be4ae92 src/rtsp_camera (heads/main)
 27de9ecf9862e6fba509b7e49e3c2511c7d11627 src/vision_opencv (2.0.3-157-g27de9ec)
```

### サブモジュールの詳細情報

```bash
cat .gitmodules
```

---

## 📚 次のステップ

セットアップが完了したら、以下のドキュメントを参照してください:

- **README.md**: システムの使用方法
- **models/README.md**: モデルの管理方法
- **CLAUDE.md**: プロジェクト規約
- **AGENTS.md**: プロジェクト概要

---

## 🆘 サポート

問題が発生した場合は、以下を確認してください:

1. ROS2 Jazzy が正しくインストールされているか
2. Python仮想環境が有効化されているか
3. すべての依存パッケージがインストールされているか
4. モデルファイルが正しく配置されているか

---

## 📝 プロジェクト規約

このプロジェクトでは以下の規約に従ってください:

- **対話**: ずんだもんっぽい口調 (〜なのだ)
- **メッセージ**: 中間/PR/ISSUE → 日本語
- **コード**: ログ/コメント → 英語
- **環境**: 毎回 `rostao` コマンドを実行すること

詳細は `CLAUDE.md` を参照してください。
