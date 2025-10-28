# 双目摄像头项目工作流程

## 项目概述
基于双目摄像头的物体检测、测距、测速和位移方向检测系统

## 技术栈
- **摄像头访问**: RTSP协议通过IP访问
- **摄像头标定**: MATLAB内置标定算法
- **物体检测**: YOLOv8
- **测距算法**: 双目视觉立体匹配
- **测速算法**: 基于时间序列的位置变化
- **位移方向**: 物体运动轨迹分析
- **开发语言**: Python + OpenCV

## 项目阶段

### 阶段一：项目准备和环境搭建
- [ ] 创建项目目录结构
- [ ] 安装必要的Python依赖包
- [ ] 配置开发环境

### 阶段二：摄像头硬件配置
- [ ] 配置双目摄像头网络连接
- [ ] 测试RTSP流访问
- [ ] 验证左右摄像头同步性

### 阶段三：摄像头标定
- [ ] 采集标定板图像（左右摄像头）
- [ ] 使用MATLAB进行单目标定
- [ ] 使用MATLAB进行立体标定
- [ ] 导出标定参数到Python
- [ ] 验证标定结果

### 阶段四：物体检测模块
- [ ] 下载并配置YOLOv8模型
- [ ] 实现实时物体检测
- [ ] 优化检测性能
- [ ] 添加物体跟踪功能

### 阶段五：双目测距模块
- [ ] 实现立体匹配算法
- [ ] 计算视差图
- [ ] 实现深度计算
- [ ] 验证测距精度

### 阶段六：测速模块
- [ ] 实现物体位置跟踪
- [ ] 计算帧间位移
- [ ] 实现速度计算
- [ ] 添加速度滤波

### 阶段七：位移方向检测
- [ ] 实现运动轨迹记录
- [ ] 计算运动方向向量
- [ ] 实现方向分类（上下左右）
- [ ] 可视化运动轨迹

### 阶段八：系统集成
- [ ] 集成所有模块到主程序
- [ ] 实现实时处理流水线
- [ ] 添加用户界面
- [ ] 实现参数配置

### 阶段九：测试和优化
- [ ] 功能测试
- [ ] 性能测试
- [ ] 精度验证
- [ ] 系统优化

## 详细任务清单

### 1. 项目结构创建
```
DoubleCameraStereo/
├── src/
│   ├── camera/
│   │   ├── rtsp_reader.py
│   │   └── calibration.py
│   ├── detection/
│   │   ├── yolov8_detector.py
│   │   └── object_tracker.py
│   ├── stereo/
│   │   ├── depth_calculator.py
│   │   └── stereo_matcher.py
│   ├── analysis/
│   │   ├── speed_calculator.py
│   │   └── direction_detector.py
│   └── main.py
├── data/
│   ├── calibration/
│   ├── models/
│   └── test_videos/
├── config/
│   └── settings.yaml
├── matlab/
│   └── calibration_scripts/
└── docs/
```

### 2. 依赖包安装
```bash
pip install opencv-python
pip install ultralytics  # YOLOv8
pip install numpy
pip install scipy
pip install matplotlib
pip install pyyaml
```

### 3. 摄像头标定流程
1. **采集标定图像**: 使用棋盘格标定板，在不同角度和距离拍摄20-30张图像
2. **MATLAB标定**:
   - 使用`cameraCalibrator`进行单目标定
   - 使用`stereoCameraCalibrator`进行立体标定
3. **参数导出**: 将内参、外参、畸变系数导出为.mat或.txt文件
4. **Python导入**: 在Python中加载标定参数

### 4. 核心算法实现
- **YOLOv8检测**: 使用预训练模型进行实时检测
- **立体匹配**: 使用SGBM或BM算法计算视差
- **深度计算**: $Z = \frac{f \times B}{d}$ (焦距×基线距离/视差)
- **速度计算**: $v = \frac{\Delta d}{\Delta t}$
- **方向检测**: 基于连续帧的位置变化计算运动向量

### 5. 性能指标
- 检测精度: mAP@0.5
- 测距误差: < 5%
- 测速误差: < 10%
- 处理速度: > 15 FPS

## 注意事项
1. 确保双目摄像头同步采集
2. 标定过程需要精确的棋盘格图像
3. 测距精度受基线距离和分辨率影响
4. 实时处理需要考虑性能优化
5. 测试时需要准备不同距离和速度的测试场景

## 预期输出
- 实时显示检测结果
- 显示物体距离和速度
- 显示运动方向
- 保存检测日志
- 支持参数调整