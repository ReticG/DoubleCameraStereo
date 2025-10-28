# 双目立体视觉系统 - 快速启动指南

## 系统功能

✅ **完整集成的功能**：
- **YOLOv8 物体检测**：实时检测场景中的物体
- **立体测距**：基于SGBM算法计算物体距离
- **速度测量**：计算2D像素速度和3D真实速度
- **方向检测**：判断物体运动方向（左/右/前/后/静止）

## 快速启动

### 方法1：使用启动脚本（推荐）

```bash
python run_system.py
```

### 方法2：直接运行主程序

```bash
python src/main.py
```

## 系统要求

### 硬件
- 双目相机（RTSP流）
- CPU：建议多核处理器
- 内存：建议8GB+

### 软件
- Python 3.7+
- OpenCV
- NumPy
- PyYAML
- Ultralytics (YOLOv8)

## 配置说明

### 相机配置

编辑 `config/settings.yaml`：

```yaml
camera:
  left:
    rtsp_url: "rtsp://admin:password@192.168.1.100:554/stream1"
  right:
    rtsp_url: "rtsp://admin:password@192.168.1.101:554/stream1"
```

### 标定文件

确保标定文件存在：`data/calibration/stereo_calibration.yaml`

如果没有，运行标定流程：
```bash
python calibration_capture.py
```

然后在MATLAB中使用Stereo Camera Calibrator处理。

## 实时显示说明

### 检测框信息
- **绿色框**：检测到的物体
- **类别和置信度**：如 "person(0.85)"
- **Dist**：距离（米）
- **Speed**：速度（米/秒）
- **Dir**：方向（left/right/forward/backward/stationary）

### 左上角统计
- **Objects**: 检测到的物体数量
- **Depth**: 视差图计算状态
- **F/B**: 焦距和基线参数

### 控制
- **'q' 或 ESC**：退出系统

## 已知限制和优化建议

### 当前系统状态

根据诊断结果：

```
✓ 标定质量：重投影误差 0.25px（优秀）
✓ 相机矩阵缩放：已自动修复
⚠ 立体校正：28px垂直偏移（接受现状）
⚠ 纹理覆盖率：11.8%（低纹理场景）
⚠ 有效视差：38.9%（主要在物体上有效）
```

### 限制说明

1. **白墙/天花板无深度数据**
   - 原因：88.2%的场景是无纹理区域
   - 这是正常现象，SGBM算法无法在无纹理区域匹配
   - **解决方案**：专注于检测到的物体（通常有纹理）

2. **部分物体无距离信息**
   - 原因：物体所在位置缺少足够的纹理特征
   - **解决方案**：
     - 添加纹理物品到场景（海报、书籍等）
     - 切换到有更多物体的房间测试

3. **距离测量可能不准确**
   - 原因：立体校正不完美（28px偏移）
   - **解决方案**：调整校准系数

## 调整测距精度

### 测试实际精度

1. 放置已知距离的物体（用卷尺测量）
2. 运行系统，观察测量值
3. 计算误差：`实际距离 / 测量距离 = 校准系数`

### 修改校准系数

编辑 `src/main.py` 第54行：

```python
# 当前值
self.depth_calibration_factor = 1.0

# 如果测量值偏小（显示2m，实际3m）
self.depth_calibration_factor = 1.5  # 3 / 2 = 1.5

# 如果测量值偏大（显示4m，实际3m）
self.depth_calibration_factor = 0.75  # 3 / 4 = 0.75
```

## 改善视差图质量

### 方法1：添加纹理（最有效）

在场景中添加：
- 墙上贴海报、照片
- 放置带图案的物品
- 添加杂物、书籍

### 方法2：更换场景

测试场景选择：
- ✓ 客厅、办公室（杂物多）
- ✓ 户外（树木、建筑）
- ✗ 走廊、空房间（白墙多）

### 方法3：调整SGBM参数

编辑 `config/settings.yaml`：

```yaml
stereo:
  num_disparities: 128    # 视差搜索范围
  block_size: 5           # 匹配窗口大小
  speckle_window_size: 50 # 噪点过滤窗口
  speckle_range: 16       # 噪点过滤范围
```

## 诊断工具

### 检查系统准备状态
```bash
python system_check.py
```

### 测试测距功能
```bash
python test_distance_measurement.py
```
（交互式工具，点击物体测量距离）

### 诊断视差失败原因
```bash
python diagnose_disparity_failure.py
```
（可视化纹理分析和视差覆盖率）

### 检查立体校正对齐
```bash
python simple_grid_check.py
```
（生成网格对齐可视化图像）

## 性能优化

当前配置：
- 处理分辨率：640x360
- 显示分辨率：1280x720
- 检测间隔：每1帧
- 立体匹配间隔：每2帧

如需提高性能，可降低处理分辨率或增大间隔。

## 常见问题

### Q: 为什么很多地方无法计算视差？
**A**: 这是正常的！走廊场景中88.2%是无纹理区域（白墙、天花板）。SGBM算法无法在这些区域工作。专注于检测到的物体即可。

### Q: 如何提高测距精度？
**A**:
1. 测量几个已知距离的物体
2. 计算平均校准系数：实际距离/测量距离
3. 修改 `src/main.py:54` 的 `depth_calibration_factor`

### Q: 为什么有些物体检测不到？
**A**:
- YOLOv8置信度阈值设为0.25（已经很低）
- 可能物体太远或太小
- 可以降低阈值到0.2，但会增加误检

### Q: 相机连接失败怎么办？
**A**:
1. 检查RTSP URL是否正确
2. 确认网络连接
3. 测试RTSP流：`ffplay rtsp://your-camera-url`

## 系统架构

```
DoubleCameraStereo/
├── src/
│   ├── main.py                    # 主程序入口
│   ├── camera/
│   │   ├── rtsp_reader.py        # RTSP流读取
│   │   └── calibration.py        # 相机标定（含分辨率自动缩放）
│   ├── stereo/
│   │   └── stereo_matcher.py     # SGBM立体匹配
│   ├── detection/
│   │   └── yolov8_detector.py    # YOLOv8检测
│   └── analysis/
│       ├── speed_calculator.py    # 速度计算
│       └── direction_detector.py  # 方向检测
├── config/
│   └── settings.yaml              # 系统配置
├── data/
│   └── calibration/
│       └── stereo_calibration.yaml # 标定参数
└── run_system.py                  # 启动脚本（推荐使用）
```

## 技术亮点

1. **自动相机矩阵分辨率缩放**
   - 自动检测图像分辨率变化
   - 正确缩放内参矩阵的焦距和主点
   - 解决了分辨率不匹配导致的校正失败

2. **深度时间平滑**
   - 使用中位数滤波减少跳动
   - 保存最近5帧历史
   - 提高测量稳定性

3. **低纹理场景优化**
   - SGBM参数针对白墙场景调优
   - 接受纹理覆盖率限制
   - 专注于物体检测区域

4. **实时性能优化**
   - 降采样处理（640x360）
   - 检测和立体匹配间隔执行
   - 多线程RTSP读取

## 下一步改进

如需进一步提升：
1. ⭐ 添加物体跟踪（DeepSORT）
2. ⭐ 改善场景纹理
3. ⭐ 重新标定（如果相机移动了）
4. ⭐ 使用WLS滤波改善视差（需要opencv-contrib-python）
5. ⭐ 实现自适应SGBM参数

---

**版本**: 1.0
**最后更新**: 2025-10-27
**状态**: 完整功能整合，已优化，可投入使用
