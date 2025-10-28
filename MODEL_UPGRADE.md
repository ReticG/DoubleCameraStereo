# YOLO模型升级指南

当前系统使用的是 **yolov8n.pt**（轻量级模型），适合快速运行。

如果需要更好的**远距离检测能力**，可以升级到更强大的模型。

## 模型对比

| 模型 | 大小 | 速度 | 精度 | 远距离检测 | 推荐场景 |
|------|------|------|------|------------|----------|
| **yolov8n.pt** | 6MB | 最快 | ★★★☆☆ | 一般 | 当前使用，实时性要求高 |
| **yolov8s.pt** | 22MB | 快 | ★★★★☆ | 较好 | 平衡性能和精度 |
| **yolov8m.pt** | 52MB | 中等 | ★★★★★ | 好 | 海上场景推荐 |
| **yolov8l.pt** | 88MB | 较慢 | ★★★★★ | 很好 | 精度优先 |
| **yolov8x.pt** | 136MB | 最慢 | ★★★★★ | 最好 | 最高精度需求 |

## 升级步骤

### 方法1：自动下载（推荐）

只需修改配置文件，首次运行时会自动下载：

**编辑 `config/maritime_settings.yaml`：**

```yaml
detection:
  model_path: "yolov8m.pt"  # 改为你想要的模型
```

首次运行时，ultralytics会自动下载模型文件。

### 方法2：手动下载

如果网络不稳定，可以手动下载：

1. **下载模型文件**

   访问 [Ultralytics GitHub Releases](https://github.com/ultralytics/assets/releases)

   或使用命令下载：
   ```bash
   # 下载 yolov8m.pt（推荐）
   curl -L https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8m.pt -o yolov8m.pt

   # 或者使用 wget
   wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8m.pt
   ```

2. **放置模型文件**

   将下载的 `.pt` 文件放到项目根目录：
   ```
   DoubleCameraStereo/
   ├── yolov8n.pt  (已有)
   ├── yolov8m.pt  (新下载)
   └── ...
   ```

3. **修改配置文件**

   编辑 `config/maritime_settings.yaml`：
   ```yaml
   detection:
     model_path: "yolov8m.pt"
   ```

### 方法3：Python代码下载

创建一个下载脚本：

**创建 `download_yolo_models.py`：**

```python
from ultralytics import YOLO

# 下载你需要的模型（会自动保存到当前目录）
print("下载 YOLOv8m 模型...")
model_m = YOLO('yolov8m.pt')
print("YOLOv8m 下载完成！")

# 可选：下载其他模型
# model_s = YOLO('yolov8s.pt')
# model_l = YOLO('yolov8l.pt')
# model_x = YOLO('yolov8x.pt')
```

运行：
```bash
python download_yolo_models.py
```

## 性能影响

升级到yolov8m.pt后：

**优点：**
- ✅ 远距离小物体检测能力提升 30-50%
- ✅ 减少漏检（特别是远处的船只和人物）
- ✅ 更稳定的检测框

**缺点：**
- ⚠️ FPS 降低约 20-40%（取决于硬件）
- ⚠️ 显存占用增加

**建议：**
- 如果有 **GPU**：推荐使用 yolov8m 或 yolov8l
- 如果只有 **CPU**：建议保持 yolov8n 或升级到 yolov8s

## 验证模型

运行系统后，查看启动日志：

```
[OK] YOLOv8检测器初始化完成（模型: yolov8m.pt）
```

确认使用的是正确的模型。

## 性能优化建议

如果升级模型后FPS太低，可以调整：

**编辑 `config/maritime_settings.yaml`：**

```yaml
performance:
  process_width: 960      # 降低处理分辨率
  process_height: 540
  detection_interval: 2   # 每2帧检测一次
```

## 常见问题

**Q: 下载速度很慢？**
A: 可以使用国内镜像或手动下载后放到项目目录。

**Q: 显存不足？**
A: 降低处理分辨率或使用更小的模型。

**Q: 想要最好的效果？**
A: 使用 yolov8x.pt + GPU + 全分辨率处理（需要强大硬件）。

---

**当前配置：** yolov8n.pt（轻量级模型）
**推荐升级：** yolov8m.pt（海上场景最佳平衡）
