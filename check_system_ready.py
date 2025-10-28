#!/usr/bin/env python3
"""
系统准备状态检查
运行主系统前，检查所有依赖和配置
"""

import sys
import os
from pathlib import Path
import yaml

print("=" * 70)
print("双目立体视觉系统 - 准备状态检查")
print("=" * 70)

all_ok = True
warnings = []
errors = []

# 1. 检查Python版本
print("\n1. Python环境检查")
print(f"   Python版本: {sys.version}")
if sys.version_info < (3, 7):
    errors.append("Python版本过低，需要3.7+")
    all_ok = False
else:
    print("   [OK] Python version is compatible")

# 2. 检查必要的包
print("\n2. 依赖包检查")
required_packages = {
    'cv2': 'opencv-python',
    'numpy': 'numpy',
    'yaml': 'pyyaml',
    'ultralytics': 'ultralytics'
}

for module, package in required_packages.items():
    try:
        __import__(module)
        print(f"   ✓ {package} 已安装")
    except ImportError:
        errors.append(f"缺少包：{package}，请运行: pip install {package}")
        all_ok = False

# 检查opencv-contrib（可选，WLS滤波需要）
try:
    import cv2
    if hasattr(cv2, 'ximgproc'):
        print("   ✓ opencv-contrib-python 已安装（支持WLS滤波）")
    else:
        warnings.append("opencv-contrib-python 未安装，WLS滤波不可用（不影响基本功能）")
        print("   ⚠ opencv-contrib-python 未安装（可选）")
except:
    pass

# 3. 检查配置文件
print("\n3. 配置文件检查")
config_file = Path('config/settings.yaml')
if config_file.exists():
    print(f"   ✓ 配置文件存在: {config_file}")
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 检查关键配置项
        required_keys = ['camera', 'calibration', 'stereo', 'detection']
        for key in required_keys:
            if key in config:
                print(f"   ✓ 配置项 '{key}' 存在")
            else:
                errors.append(f"配置文件缺少 '{key}' 配置项")
                all_ok = False

        # 检查相机URL
        if 'camera' in config:
            left_url = config['camera'].get('left', {}).get('rtsp_url', '')
            right_url = config['camera'].get('right', {}).get('rtsp_url', '')
            if left_url and right_url:
                print(f"   ✓ 相机URL已配置")
                print(f"     左相机: {left_url}")
                print(f"     右相机: {right_url}")
            else:
                errors.append("相机URL未配置")
                all_ok = False
    except Exception as e:
        errors.append(f"配置文件格式错误: {e}")
        all_ok = False
else:
    errors.append(f"配置文件不存在: {config_file}")
    all_ok = False

# 4. 检查标定文件
print("\n4. 标定文件检查")
calib_file = Path('data/calibration/stereo_calibration.yaml')
if calib_file.exists():
    print(f"   ✓ 标定文件存在: {calib_file}")
    try:
        with open(calib_file, 'r', encoding='utf-8') as f:
            calib = yaml.safe_load(f)

        # 检查关键参数
        if 'left_camera' in calib and 'right_camera' in calib and 'stereo' in calib:
            print(f"   ✓ 标定参数完整")

            # 显示关键参数
            focal = calib.get('focal_length', 0)
            baseline = calib.get('baseline', 0)
            if focal > 0 and baseline > 0:
                print(f"     焦距: {focal:.2f} px")
                print(f"     基线: {baseline:.3f} m")

            # 检查重投影误差
            if 'calibration_quality' in calib:
                error = calib['calibration_quality'].get('mean_reprojection_error', 0)
                print(f"     重投影误差: {error:.4f} px")
                if error < 1.0:
                    print(f"     ✓ 标定质量优秀")
                elif error < 2.0:
                    print(f"     ⚠ 标定质量可接受")
                else:
                    warnings.append("标定质量较差，建议重新标定")
        else:
            errors.append("标定文件内容不完整")
            all_ok = False
    except Exception as e:
        errors.append(f"标定文件格式错误: {e}")
        all_ok = False
else:
    errors.append(f"标定文件不存在: {calib_file}")
    print(f"   ✗ 标定文件不存在")
    print(f"     请运行标定流程：python calibration_capture.py")
    all_ok = False

# 5. 检查YOLO模型
print("\n5. YOLO模型检查")
model_file = Path('yolov8n.pt')
if model_file.exists():
    size_mb = model_file.stat().st_size / (1024 * 1024)
    print(f"   ✓ YOLOv8模型存在: {model_file} ({size_mb:.1f} MB)")
else:
    warnings.append("YOLOv8模型不存在，首次运行时会自动下载")
    print(f"   ⚠ YOLOv8模型不存在（首次运行时会自动下载）")

# 6. 检查目录结构
print("\n6. 目录结构检查")
required_dirs = [
    'src',
    'src/camera',
    'src/stereo',
    'src/detection',
    'src/analysis',
    'config',
    'data/calibration'
]

for dir_path in required_dirs:
    if Path(dir_path).exists():
        print(f"   ✓ {dir_path}/")
    else:
        errors.append(f"目录不存在: {dir_path}")
        all_ok = False

# 7. 检查关键源文件
print("\n7. 源文件检查")
required_files = [
    'src/main.py',
    'src/camera/rtsp_reader.py',
    'src/camera/calibration.py',
    'src/stereo/stereo_matcher.py',
    'src/detection/yolov8_detector.py',
    'src/analysis/speed_calculator.py',
    'src/analysis/direction_detector.py'
]

for file_path in required_files:
    if Path(file_path).exists():
        print(f"   ✓ {file_path}")
    else:
        errors.append(f"源文件缺失: {file_path}")
        all_ok = False

# 总结
print("\n" + "=" * 70)
print("检查总结")
print("=" * 70)

if errors:
    print("\n❌ 发现错误：")
    for i, error in enumerate(errors, 1):
        print(f"   {i}. {error}")

if warnings:
    print("\n⚠️  警告：")
    for i, warning in enumerate(warnings, 1):
        print(f"   {i}. {warning}")

if all_ok and not errors:
    print("\n✓ 所有检查通过！系统已准备就绪")
    print("\n下一步：运行主程序")
    print("  python run_system.py")
    print("\n或使用原始入口：")
    print("  python src/main.py")
else:
    print("\n✗ 系统未准备就绪，请解决上述问题后再运行")

print("=" * 70)
