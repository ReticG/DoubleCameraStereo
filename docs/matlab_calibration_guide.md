# MATLAB标定参数使用指南

## 已完成的工作

✅ 你已经使用MATLAB Stereo Camera Calibrator成功完成了双目摄像头标定，并生成了标定脚本 `calibration_1.m`。

## 下一步操作

### 1. 在MATLAB中运行标定脚本生成.mat文件

在MATLAB命令窗口中执行：
```matlab
cd('C:\Users\Retic\Project\DoubleCameraStereo\matlab\calibration_scripts')
run('calibration_1.m')
```

这将：
- 运行标定过程
- 显示重投影误差
- 显示外参可视化
- **自动生成 `stereoParams.mat` 文件**

### 2. 在Python中加载标定参数

运行Python脚本：
```bash
cd "C:\Users\Retic\Project\DoubleCameraStereo"
python src/camera/stereo_calibration_loader.py
```

这将：
- 加载MATLAB生成的标定参数
- 计算立体校正参数
- 保存为YAML格式供后续使用

### 3. 验证标定结果

检查以下文件是否生成：
- `matlab/calibration_scripts/stereoParams.mat` - MATLAB标定参数
- `config/stereo_calibration.yaml` - Python格式标定参数

## 标定参数说明

- **棋盘格规格**: 8×5内角点 (9×6方格), 30mm格长
- **图像数量**: 30对图像
- **标定精度**: 查看MATLAB中的重投影误差

## 后续使用

标定完成后，你可以：

1. **立体校正**: 使用校正映射对左右图像进行校正
2. **深度计算**: 基于视差计算物体距离
3. **物体检测**: 结合YOLOv8进行物体识别和测距

## 注意事项

- 确保MATLAB工作目录正确
- 检查重投影误差是否在可接受范围内（通常<0.5像素）
- 保存好标定参数文件，后续处理都需要用到