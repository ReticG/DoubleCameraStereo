# DoubleCameraStereo - 双目摄像头立体视觉系统

基于双目摄像头的实时物体检测、测距、测速和运动方向检测系统

## 项目概述

本项目实现了一个完整的双目立体视觉系统，能够实时检测物体、计算距离、测量速度和分析运动方向。

### 主要功能

- ✅ **实时物体检测**: 使用YOLOv8进行高精度物体检测
- ✅ **立体测距**: 基于双目视觉计算物体距离
- ✅ **速度测量**: 实时计算物体移动速度
- ✅ **方向检测**: 分析物体运动轨迹和方向
- ✅ **多目标跟踪**: 同时跟踪多个物体
- ✅ **RTSP流支持**: 通过网络访问双目摄像头

### 技术栈

- **编程语言**: Python 3.8+
- **视觉处理**: OpenCV
- **物体检测**: YOLOv8 (Ultralytics)
- **摄像头协议**: RTSP
- **标定工具**: MATLAB Stereo Camera Calibrator
- **数值计算**: NumPy, SciPy

## 当前项目状态

### ✅ 已完成
- [x] 项目结构搭建
- [x] Python环境配置（所有依赖已安装）
- [x] YOLOv8模型下载（yolov8n.pt, 6.3MB）
- [x] 标定图像采集（30对图像）
- [x] MATLAB摄像头标定
- [x] RTSP摄像头地址配置
  - 左摄像头: 169.254.96.47
  - 右摄像头: 169.254.110.175
- [x] 所有核心模块代码完成
- [x] 配置文件和脚本创建

### 🔄 待完成
- [ ] 在MATLAB中导出标定参数（运行 export_stereo_params.m）
- [ ] 测试RTSP摄像头连接
- [ ] 运行完整系统测试
- [ ] 添加物体跟踪功能（DeepSORT/ByteTrack）
- [ ] 性能优化和精度验证

---

## 快速开始指南

### 步骤1: 验证环境

运行系统验证脚本：
```bash
python verify_system.py
```

这将检查所有依赖和组件是否正常。

### 步骤2: 导出MATLAB标定参数（重要！）

1. 打开MATLAB
2. 切换到项目目录：
   ```matlab
   cd('C:\Users\Retic\Project\DoubleCameraStereo')
   ```
3. 运行导出脚本：
   ```matlab
   run('matlab/calibration_scripts/export_stereo_params.m')
   ```

这将生成 `data/calibration/stereo_calibration.yaml` 文件。

### 步骤3: 测试摄像头连接

```bash
python test_rtsp_connection.py
```

这会测试：
- 左右摄像头连接状态
- 实时视频流显示
- 同步性验证

### 步骤4: 运行主程序

```bash
python src/main.py
```

**控制键：**
- `q` 或 `ESC` - 退出程序

---

## 摄像头配置信息

当前配置 (`config/settings.yaml`):
```yaml
camera:
  left:
    rtsp_url: "rtsp://169.254.96.47:554/stream1"
    width: 1920
    height: 1080
    fps: 30
  right:
    rtsp_url: "rtsp://169.254.110.175:554/stream1"
    width: 1920
    height: 1080
    fps: 30
```

**注意**: 如果需要修改摄像头地址，请编辑上述配置文件。

---

## 项目结构
```
DoubleCameraStereo/
├── src/                    # 源代码
│   ├── camera/            # 摄像头相关
│   ├── detection/         # 物体检测
│   ├── stereo/           # 立体视觉
│   ├── analysis/         # 分析模块
│   └── main.py           # 主程序
├── data/                  # 数据文件
│   ├── calibration/      # 标定参数
│   ├── models/           # 模型文件
│   └── test_videos/      # 测试视频
├── config/               # 配置文件
├── matlab/               # MATLAB脚本
└── docs/                 # 文档
```

## 核心模块

### 摄像头模块
- `rtsp_reader.py`: RTSP流读取器
- `calibration.py`: 标定参数管理

### 检测模块
- `yolov8_detector.py`: YOLOv8物体检测器

### 立体视觉模块
- `stereo_matcher.py`: 立体匹配和深度计算

### 分析模块
- `speed_calculator.py`: 速度计算
- `direction_detector.py`: 方向检测

## 配置说明

### 摄像头配置
- RTSP地址、分辨率、帧率

### 标定参数
- 焦距、基线距离、标定文件路径

### 检测参数
- YOLOv8模型路径、置信度阈值、检测类别

### 立体匹配参数
- 匹配方法、视差范围、块大小

### 显示参数
- 显示选项、窗口大小

## 使用说明

1. **启动系统**: 运行 `python src/main.py`
2. **实时显示**: 系统会显示检测结果，包括：
   - 物体边界框和类别
   - 物体距离（米）
   - 物体速度（米/秒）
   - 运动方向
3. **退出系统**: 按 'q' 或 ESC 键退出

## 性能优化建议

1. **摄像头同步**: 确保左右摄像头时间同步
2. **分辨率调整**: 根据需求调整图像分辨率
3. **检测频率**: 调整YOLOv8检测频率
4. **视差计算**: 根据场景调整立体匹配参数

## 故障排除

### 摄像头连接失败
- 检查网络连接
- 验证RTSP地址
- 确认摄像头权限

### 标定参数错误
- 检查标定文件路径
- 验证标定参数格式
- 重新进行摄像头标定

### 检测性能差
- 调整检测置信度阈值
- 使用更合适的YOLOv8模型
- 优化图像预处理

## 开发说明

### 添加新功能
1. 在相应模块目录下创建新类
2. 在主程序中集成新功能
3. 更新配置文件
4. 测试功能

### 自定义检测类别
编辑 `config/settings.yaml` 中的 `classes_to_detect` 列表

## 许可证

MIT License