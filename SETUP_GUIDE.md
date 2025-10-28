# 双目摄像头系统 - 完整设置指南

## 项目状态

### ✅ 已完成
- [x] Python依赖包已安装
- [x] YOLOv8模型文件已下载 (yolov8n.pt)
- [x] 项目目录结构已创建
- [x] 标定图像已采集 (30张左右图像对)
- [x] MATLAB标定已完成
- [x] Python标定加载器已更新

### 🔄 进行中
- [ ] 导出MATLAB标定参数
- [ ] 配置RTSP摄像头地址
- [ ] 系统集成测试

---

## 下一步操作

### 步骤1: 在MATLAB中导出标定参数

1. 打开MATLAB
2. 切换到项目目录：
   ```matlab
   cd('C:\Users\Retic\Project\DoubleCameraStereo')
   ```

3. 运行标定脚本（如果还没运行）：
   ```matlab
   run('matlab/calibration_scripts/calibration_1.m')
   ```

4. **导出标定参数**（重要）：
   ```matlab
   run('matlab/calibration_scripts/export_stereo_params.m')
   ```

   这会生成文件: `data/calibration/stereo_calibration.yaml`

5. 验证输出：
   - 检查是否生成了 `data/calibration/stereo_calibration.yaml`
   - 查看MATLAB命令行输出的基线距离和焦距

---

### 步骤2: 配置RTSP摄像头地址

编辑 `config/settings.yaml` 文件：

```yaml
camera:
  left:
    rtsp_url: "rtsp://你的左摄像头IP:554/stream1"  # 修改这里
    width: 1920
    height: 1080
    fps: 30
  right:
    rtsp_url: "rtsp://你的右摄像头IP:554/stream1"  # 修改这里
    width: 1920
    height: 1080
    fps: 30
```

**注意事项：**
- 确保两个摄像头在同一网络
- 测试RTSP地址是否可访问（可使用VLC播放器测试）
- 如果使用USB摄像头，将RTSP URL改为数字（如 `0` 和 `1`）

---

### 步骤3: 测试RTSP摄像头连接

运行摄像头测试脚本：

```bash
python test_rtsp_connection.py
```

这会：
- 测试左右摄像头连接
- 显示实时视频流
- 验证同步性

---

### 步骤4: 运行完整系统

```bash
python src/main.py
```

**预期功能：**
1. 加载标定参数
2. 连接双目摄像头
3. 实时物体检测（YOLOv8）
4. 深度估计（立体视觉）
5. 速度计算
6. 运动方向检测

**控制键：**
- `q` 或 `ESC` - 退出程序
- 按住可查看实时检测结果

---

## 文件结构说明

```
DoubleCameraStereo/
├── src/                          # 源代码
│   ├── camera/                   # 摄像头模块
│   │   ├── rtsp_reader.py       # RTSP流读取
│   │   ├── calibration.py       # 标定参数加载
│   │   └── ...
│   ├── detection/                # 物体检测模块
│   │   └── yolov8_detector.py   # YOLOv8检测器
│   ├── stereo/                   # 立体视觉模块
│   │   └── stereo_matcher.py    # 视差计算
│   ├── analysis/                 # 分析模块
│   │   ├── speed_calculator.py  # 测速
│   │   └── direction_detector.py # 方向检测
│   └── main.py                   # 主程序入口
├── data/                         # 数据目录
│   └── calibration/              # 标定数据
│       └── stereo_calibration.yaml  # 标定参数（待生成）
├── calibration_images/           # 标定图像
│   ├── left/                     # 左摄像头图像（已有）
│   └── right/                    # 右摄像头图像（已有）
├── matlab/                       # MATLAB脚本
│   └── calibration_scripts/
│       ├── calibration_1.m      # 标定脚本（已有）
│       └── export_stereo_params.m # 导出脚本（新创建）
├── config/                       # 配置文件
│   └── settings.yaml            # 系统配置
├── logs/                        # 日志目录
├── yolov8n.pt                   # YOLOv8模型（已下载）
└── requirements.txt             # 依赖包列表
```

---

## 故障排查

### 问题1: 标定参数加载失败
**解决方案:**
- 确保已运行 `export_stereo_params.m`
- 检查 `data/calibration/stereo_calibration.yaml` 是否存在
- 查看文件内容是否完整

### 问题2: RTSP连接失败
**解决方案:**
- 使用VLC测试RTSP地址
- 检查网络连接
- 确认摄像头IP和端口正确
- 尝试增加连接超时时间

### 问题3: YOLOv8检测速度慢
**解决方案:**
- 降低输入分辨率
- 使用GPU加速（需安装CUDA）
- 调整 `confidence_threshold` 提高速度

### 问题4: 深度估计不准确
**解决方案:**
- 重新标定摄像头
- 确保基线距离测量准确
- 调整立体匹配参数（`num_disparities`, `block_size`）

---

## 性能调优

### 1. 显示设置 (config/settings.yaml)
```yaml
display:
  show_detection: true
  show_disparity: false    # 设为false提升性能
  show_depth: false        # 设为false提升性能
```

### 2. 检测设置
```yaml
detection:
  model_path: "yolov8n.pt"  # n=fastest, s=small, m=medium
  confidence_threshold: 0.5  # 提高阈值减少误检
```

### 3. 立体匹配设置
```yaml
stereo:
  method: "SGBM"             # SGBM更准确，BM更快
  num_disparities: 64        # 减小以提升速度
  block_size: 5              # 增大以提升速度
```

---

## 技术参数说明

### 标定参数
- **baseline**: 两个摄像头之间的距离（米）
- **focal_length**: 平均焦距（像素）
- **camera_matrix**: 相机内参矩阵 (3x3)
- **distortion_coefficients**: 畸变系数 (k1, k2, k3, p1, p2)

### 深度计算公式
```
深度 (Z) = (焦距 × 基线距离) / 视差
```

### 速度计算
```
速度 = 位置变化 / 时间间隔
```

---

## 进阶功能（待实现）

### 1. 物体跟踪
使用 DeepSORT 或 ByteTrack 实现持久跟踪：
```bash
pip install deep-sort-realtime
```

### 2. 数据记录
记录检测结果到CSV文件以供分析

### 3. 性能监控
添加FPS显示和性能分析

### 4. 多目标分析
统计多个目标的轨迹和速度

---

## 联系与支持

如有问题，请检查：
1. Python依赖是否完全安装
2. MATLAB标定是否成功
3. RTSP连接是否正常
4. 日志文件 `logs/app.log`

**重要文件检查清单：**
- [ ] `data/calibration/stereo_calibration.yaml` 存在
- [ ] `yolov8n.pt` 文件大小约6.3MB
- [ ] `config/settings.yaml` 中RTSP地址已更新
- [ ] Python所有依赖已安装
