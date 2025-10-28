# RVM Matting Integration for VideoMAE

Robust Video Matting (RVM) ResNet50を使用して、リアルタイムで人物を切り抜き、背景を指定した色に置き換えます。

## 機能

- **リアルタイムマッティング**: RVM ResNet50による高品質な人物切り抜き
- **カスタム背景色**: 背景色を自由に設定可能（デフォルト: #00C8C8）
- **VideoMAEとの統合**: マッティング後の映像をVideoMAEで分類可能
- **選択可能な入力**: 生映像とマッティング後の映像を選択可能

## 使用方法

### 1. 生映像で実行（デフォルト）

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh
```

VideoMAEは`/camera/image_raw`（生映像）を使用します。

### 2. マッティング後の映像で実行

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh --use-matted
```

VideoMAEは`/camera/image_matted`（マッティング後）を使用します。

### 3. モデルを指定してマッティングを使用

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh videomae_v2 --use-matted
```

### 4. 背景色をカスタマイズ

```bash
/home/ifl_admin/ros2_tao_ws/run_videomae_select_model.sh --use-matted --background-color "#118AB2"
```

## トピック構成

マッティング有効時の構成：

```
usb_cam_node
  └─> /image_raw (元の映像)
       └─> /camera/image_raw (リマップ)

rvm_matting_node
  ├─ Subscribe: /image_raw
  └─ Publish: /camera/image_matted (マッティング済み映像)

videomae_inference_node
  ├─ Subscribe: /camera/image_matted (または /camera/image_raw)
  └─ Publish: /videomae/classification
```

## 推奨背景色

| 色コード | 名前 | 特徴 |
|---------|------|------|
| `#00C8C8` | シアン (デフォルト) | 肌色と対照的、クロマキー合成向き |
| `#00B4D8` | 青寄りシアン | より青く、服とかぶりにくい |
| `#118AB2` | 深い青 | 暗めで人物が目立つ、ノイズ少ない |

### 背景色の選び方

1. **肌色と対照的な色**: シアン系、青系がベスト
2. **服装を考慮**: 一般的な服装（白、黒、ベージュ、ネイビー）と被らない色
3. **VideoMAEへの影響**: 極端に明るい色や暗い色は避ける

## パラメータ調整

launchファイルに直接パラメータを渡すこともできます：

```bash
ros2 launch videomae_inference videomae_with_camera.launch.py \
    model_path:=/home/ifl_admin/ros2_tao_ws/models/videomae_v2 \
    use_matting:=true \
    background_color:="#00C8C8" \
    downsample_ratio:=0.25 \
    rvm_model_type:=resnet50
```

### 利用可能なパラメータ

| パラメータ | デフォルト | 説明 |
|-----------|-----------|------|
| `use_matting` | false | マッティングを有効化 |
| `background_color` | #00C8C8 | 背景色（16進数） |
| `publish_mask` | false | アルファマスクも配信するか |
| `downsample_ratio` | 0.25 | ダウンサンプル比率（高速化） |
| `rvm_model_type` | resnet50 | RVMモデル（mobilenetv3/resnet50） |

## GPU メモリ使用量

RTX 4070 Ti (12GB) での実測値：

- VideoMAE V2 単体: 約700 MB
- RVM ResNet50: 約800 MB
- **合計**: 約1.5 GB
- **空きメモリ**: 約10.5 GB

同時実行に十分な余裕があります。

## トラブルシューティング

### RVMモデルのダウンロードエラー

初回起動時、RVMモデルが自動的にダウンロードされます。
エラーが出る場合：

```bash
source /home/ifl_admin/ros2_tao_ws/.venv/bin/activate
python -c "import torch; torch.hub.load('PeterL1n/RobustVideoMatting', 'resnet50', trust_repo=True)"
```

### マッティング結果が表示されない

1. トピックを確認：
   ```bash
   rostao
   ros2 topic list | grep matted
   ```

2. トピックの内容を確認：
   ```bash
   rostao
   ros2 topic hz /camera/image_matted
   ```

3. RVMノードが起動しているか確認：
   ```bash
   rostao
   ros2 node list | grep rvm
   ```

### 背景色が反映されない

背景色は16進数形式で指定してください：
- 正しい: `#00C8C8` または `00C8C8`
- 間違い: `cyan`, `rgb(0,200,200)`

## 参考リンク

- [Robust Video Matting (GitHub)](https://github.com/PeterL1n/RobustVideoMatting)
- [VideoMAE (GitHub)](https://github.com/MCG-NJU/VideoMAE)
