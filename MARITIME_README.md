# 海上远距离多目标检测与跟踪系统

专为海上场景优化的双目立体视觉系统，支持多船只、多人物的远距离检测、跟踪和测距。

## 主要功能

### 🚢 核心功能
- **远距离检测**：使用YOLOv8m模型，提高远距离小物体检测能力
- **多目标跟踪**：基于ByteTrack算法的稳定多目标跟踪
- **船只识别**：专门优化的船只检测
- **人物检测**：多人物同时检测和跟踪
- **距离测量**：双目立体视觉精确测距（支持1-500米）
- **速度计算**：实时计算目标移动速度
- **方向判断**：判断目标运动方向

### 🌊 海上环境适配
- **去雾处理**：基于暗通道先验的去雾算法
- **对比度增强**：CLAHE自适应直方图均衡化
- **眩光减少**：处理水面反射造成的眩光
- **自适应阈值**：根据光照条件动态调整检测阈值

### ⚠️ 安全告警
- **碰撞预警**：当物体距离过近时发出警告
- **落水检测**：检测远处的人物，可能的落水情况
- **实时告警**：声音和视觉双重告警

## 系统架构

```
DoubleCameraStereo/
├── config/
│   ├── maritime_settings.yaml      # 海上场景专用配置
│   └── settings.yaml                # 通用配置
├── src/
│   ├── maritime_main.py             # 海上场景主程序
│   ├── preprocessing/
│   │   └── maritime_image_processor.py  # 图像预处理
│   ├── tracking/
│   │   └── multi_object_tracker.py      # 多目标跟踪
│   ├── detection/
│   │   └── yolov8_detector.py           # YOLO检测器
│   ├── stereo/
│   │   └── stereo_matcher.py            # 立体匹配
│   ├── camera/
│   │   ├── rtsp_reader.py               # RTSP摄像头
│   │   └── calibration.py               # 相机标定
│   └── analysis/
│       ├── speed_calculator.py          # 速度计算
│       └── direction_detector.py        # 方向检测
└── start_maritime.py                # 启动脚本
```

## 快速开始

### 1. 系统要求
- Python 3.8+
- CUDA支持的GPU（推荐，用于加速YOLO推理）
- 双目RTSP摄像头

### 2. 安装依赖

```bash
pip install opencv-python opencv-contrib-python
pip install numpy pyyaml
pip install ultralytics  # YOLOv8
pip install torch torchvision  # PyTorch（根据CUDA版本选择）
```

### 3. 配置系统

编辑 `config/maritime_settings.yaml`：

```yaml
# 摄像头配置
camera:
  left:
    rtsp_url: "rtsp://your_left_camera_url"
  right:
    rtsp_url: "rtsp://your_right_camera_url"

# 标定文件路径
calibration:
  file_path: "data/calibration/stereo_calibration.yaml"

# 检测配置
detection:
  model_path: "yolov8m.pt"  # 或 yolov8x.pt 以获得更高精度
  confidence_threshold: 0.15
  classes_to_detect: [0, 8]  # 0=person, 8=boat

# 告警配置
alerts:
  enable_alerts: true
  collision_warning_distance: 30.0  # 米
```

### 4. 运行系统

```bash
# 启动海上检测系统
python start_maritime.py
```

## 配置说明

### 图像预处理参数

```yaml
image_preprocessing:
  enable_dehazing: true           # 启用去雾
  enable_contrast_enhancement: true  # 启用对比度增强
  enable_glare_reduction: true    # 启用眩光减少
  clahe_clip_limit: 3.0           # CLAHE对比度限制
  dehazing_omega: 0.85            # 去雾参数
```

### 检测参数

```yaml
detection:
  model_path: "yolov8m.pt"        # 模型选择
  # yolov8n.pt - 最快，准确度一般
  # yolov8s.pt - 较快，准确度较好
  # yolov8m.pt - 平衡，推荐海上使用
  # yolov8l.pt - 较慢，准确度高
  # yolov8x.pt - 最慢，准确度最高

  confidence_threshold: 0.15      # 置信度阈值（越低检测越多，误检也越多）
  classes_to_detect: [0, 8]       # person(0), boat(8)
```

### 跟踪参数

```yaml
tracking:
  enable_tracking: true
  tracker_type: "bytetrack"
  track_buffer: 30                # 跟踪缓冲帧数
  match_threshold: 0.8            # 匹配阈值
```

### 立体匹配参数（远距离优化）

```yaml
stereo:
  num_disparities: 256            # 视差范围（越大测距范围越广）
  block_size: 7                   # 块大小（适合远距离大物体）
  use_wls_filter: true            # WLS滤波提高质量
```

### 告警参数

```yaml
alerts:
  enable_alerts: true
  person_overboard_detection: true
  collision_warning_distance: 30.0  # 碰撞预警距离（米）
  min_alert_interval: 5.0          # 最小告警间隔（秒）
```

## 性能优化

### 1. 提高检测速度
- 使用更小的YOLO模型（yolov8n或yolov8s）
- 降低处理分辨率
- 增加检测间隔

```yaml
performance:
  process_width: 960              # 降低到960
  process_height: 540             # 降低到540
  detection_interval: 2           # 每2帧检测一次
```

### 2. 提高检测精度
- 使用更大的YOLO模型（yolov8l或yolov8x）
- 提高处理分辨率
- 降低置信度阈值

```yaml
detection:
  model_path: "yolov8x.pt"
  confidence_threshold: 0.1

performance:
  process_width: 1920
  process_height: 1080
```

### 3. GPU加速
确保安装了CUDA版本的PyTorch：

```bash
# CUDA 11.8
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# CUDA 12.1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

## 系统输出

### 显示信息
- **跟踪ID**：每个目标的唯一标识
- **类别**：person（人）或boat（船）
- **距离**：目标距离（米）
- **速度**：目标移动速度（米/秒）
- **方向**：运动方向

### 告警信息
- **碰撞预警**：红色文字显示距离过近的物体
- **落水检测**：检测到远处的人物

### 日志
日志文件位置：`logs/maritime_app.log`

## 常见问题

### Q: 检测不到远处的小物体
**A**:
1. 使用更大的YOLO模型（yolov8m → yolov8l → yolov8x）
2. 提高处理分辨率
3. 降低置信度阈值（但可能增加误检）

### Q: 系统运行很慢
**A**:
1. 降低处理分辨率
2. 使用更小的YOLO模型（yolov8m → yolov8s → yolov8n）
3. 增加检测间隔
4. 确保使用GPU加速

### Q: 距离测量不准确
**A**:
1. 检查相机标定是否正确
2. 调整立体匹配参数（num_disparities, block_size）
3. 确保两个摄像头同步

### Q: 雾天或强光下效果不好
**A**:
1. 启用图像预处理功能
2. 调整去雾参数（dehazing_omega）
3. 启用自适应阈值

## 技术细节

### YOLO COCO类别
```python
0: person (人)
8: boat (船)
```

如需检测其他类别，参考COCO数据集类别列表修改配置。

### 深度计算公式
```
depth = (focal_length × baseline) / disparity
```

### 视差范围与测距范围
- 256视差 → 最小约4米
- 192视差 → 最小约5米
- 128视差 → 最小约8米

## 系统对比

### 原系统 vs 海上优化系统

| 特性 | 原系统 | 海上优化系统 |
|------|--------|--------------|
| YOLO模型 | yolov8n | yolov8m |
| 处理分辨率 | 640×360 | 1280×720 |
| 目标类别 | 所有80类 | person + boat |
| 物体跟踪 | 简单索引 | ByteTrack |
| 图像预处理 | 无 | 去雾+增强+去眩光 |
| 自适应阈值 | 无 | 有 |
| 告警系统 | 无 | 碰撞+落水检测 |
| 测距范围 | ~8米起 | ~4米起 |

## 许可证

本项目基于原双目立体视觉系统开发，专门针对海上场景优化。

## 联系方式

如有问题或建议，请联系开发团队。

---

**注意**：首次运行时，系统会自动下载YOLOv8模型文件（约50MB），请确保网络连接正常。
