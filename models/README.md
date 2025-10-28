# VideoMAE Models Directory

このディレクトリには、VideoMAE推論ノードで使用する学習済みモデルを配置します。

## ディレクトリ構造

```
models/
├── videomae_v1/          # 最初のモデル（元のvideomae_finetuned）
│   ├── config.json
│   ├── preprocessor_config.json
│   ├── model.safetensors
│   └── ...
├── videomae_v2/          # 新しいデータで再学習したモデル
│   ├── config.json
│   ├── preprocessor_config.json
│   ├── model.safetensors
│   └── ...
└── videomae_vX/          # その他のモデル
    └── ...
```

## 新しいモデルの追加方法

### 1. モデルディレクトリを作成

```bash
mkdir -p /home/ifl_admin/ros2_tao_ws/models/videomae_v2
```

### 2. 学習済みモデルファイルをコピー

以下のファイルが必要です：

- **必須ファイル**:
  - `config.json` - モデル設定
  - `preprocessor_config.json` - 画像前処理設定
  - `model.safetensors` または `pytorch_model.bin` - モデルの重み

- **オプション**:
  - `trainer_state.json` - トレーナーの状態
  - `training_args.bin` - 学習時の引数
  - その他の学習関連ファイル

例：
```bash
cp /path/to/your/trained/model/* /home/ifl_admin/ros2_tao_ws/models/videomae_v2/
```

### 3. `preprocessor_config.json`の確認

もし`preprocessor_config.json`が存在しない場合は、以下の内容で作成してください：

```json
{
  "do_center_crop": true,
  "do_normalize": true,
  "do_rescale": true,
  "do_resize": true,
  "image_mean": [0.5, 0.5, 0.5],
  "image_std": [0.5, 0.5, 0.5],
  "processor_class": "VideoMAEImageProcessor",
  "resample": 3,
  "rescale_factor": 0.00392156862745098,
  "size": {
    "height": 224,
    "width": 224
  }
}
```

## モデルの使用方法

### 方法1: 対話的にモデルを選択（推奨）

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh
```

スクリプトが利用可能なモデルをリスト表示し、選択できます。

### 方法2: コマンドライン引数でモデルを指定

モデル名を指定：
```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v2
```

または、絶対パスを指定：
```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh /home/ifl_admin/ros2_tao_ws/models/videomae_v2
```

### 方法3: launchファイルに直接指定

```bash
ros2 launch videomae_inference videomae_with_camera.launch.py model_path:=/home/ifl_admin/ros2_tao_ws/models/videomae_v2
```

## モデルのバージョン管理

モデルに意味のある名前を付けることを推奨します：

- `videomae_v1` - 初期モデル
- `videomae_v2_dataset2024` - 2024年のデータセットで学習
- `videomae_v3_augmented` - データ拡張ありで学習
- `videomae_gesture_v1` - 特定のジェスチャー用

## トラブルシューティング

### モデルが読み込めない

1. `config.json`と`preprocessor_config.json`が存在するか確認
2. `model.safetensors`または`pytorch_model.bin`が存在するか確認
3. ファイルの権限を確認（読み取り可能か）

### モデルの確認

```bash
ls -la /home/ifl_admin/ros2_tao_ws/models/videomae_vX/
```

必要なファイルがすべて揃っているか確認してください。
