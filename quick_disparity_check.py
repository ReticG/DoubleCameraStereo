#!/usr/bin/env python3
"""
快速视差图质量检查
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
import yaml

# 加载配置
with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

with open('data/calibration/stereo_calibration.yaml', 'r', encoding='utf-8') as f:
    calib = yaml.safe_load(f)

from src.camera.rtsp_reader import RTSPCameraReader
from src.camera.calibration import CameraCalibration
from src.stereo.stereo_matcher import StereoMatcher

print("=" * 60)
print("快速视差图质量检查")
print("=" * 60)

# 初始化相机
camera_config = config['camera']
camera_reader = RTSPCameraReader(
    left_camera_url=camera_config['left']['rtsp_url'],
    right_camera_url=camera_config['right']['rtsp_url'],
    buffer_size=1
)

if not camera_reader.start():
    print("❌ 相机启动失败！")
    exit(1)

# 初始化标定
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("❌ 标定加载失败！")
    exit(1)

# 初始化匹配器
stereo_config = config['stereo']
matcher = StereoMatcher(
    method=stereo_config['method'],
    num_disp=stereo_config['num_disparities'],
    block_size=stereo_config['block_size'],
    speckle_window_size=stereo_config.get('speckle_window_size', 200),
    speckle_range=stereo_config.get('speckle_range', 32)
)

print(f"\n当前配置:")
print(f"  算法: {stereo_config['method']}")
print(f"  视差范围: {stereo_config['num_disparities']}")
print(f"  块大小: {stereo_config['block_size']}")

print("\n等待稳定帧...")
import time
time.sleep(2)  # 等待相机稳定

# 采集10帧分析
print("\n采集10帧分析视差质量...")
valid_percentages = []
mean_disparities = []

for i in range(10):
    left, right = camera_reader.get_frames()
    if left is None or right is None:
        time.sleep(0.1)
        continue

    # 缩放
    left_small = cv2.resize(left, (640, 360))
    right_small = cv2.resize(right, (640, 360))

    # 校正
    left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

    # 计算视差
    disparity, disparity_norm = matcher.compute_disparity(left_rect, right_rect)

    # 分析
    total = disparity.size
    valid = np.sum(disparity > 0)
    valid_percent = (valid / total) * 100

    if valid > 0:
        disparity_values = disparity[disparity > 0] / 16.0
        mean_disp = np.mean(disparity_values)
    else:
        mean_disp = 0

    valid_percentages.append(valid_percent)
    mean_disparities.append(mean_disp)

    print(f"帧 {i+1}: 有效像素 {valid_percent:.1f}%, 平均视差 {mean_disp:.1f}px")

    time.sleep(0.1)  # 帧间隔

camera_reader.stop()

# 总结
print("\n" + "=" * 60)
print("诊断结果")
print("=" * 60)

avg_valid = np.mean(valid_percentages)
avg_disp = np.mean(mean_disparities)

print(f"\n平均有效像素: {avg_valid:.1f}%")
print(f"平均视差: {avg_disp:.1f}px")

# 质量评估
print("\n质量评估:")
if avg_valid > 40:
    print("  ✓ 优秀 (>40%有效像素)")
    print("  视差图质量良好，可以正常使用")
elif avg_valid > 25:
    print("  ⚠️ 一般 (25-40%有效像素)")
    print("  视差图质量中等，可能不太稳定")
elif avg_valid > 15:
    print("  ✗ 较差 (15-25%有效像素)")
    print("  视差图质量差，建议优化参数或改善环境")
else:
    print("  ✗✗ 很差 (<15%有效像素)")
    print("  视差图几乎不可用！严重的碎片化问题")

# 建议
print("\n改善建议:")
if avg_valid < 30:
    print("  1. 增加环境光照")
    print("  2. 在场景中增加纹理物体（海报、书籍等）")
    print("  3. 检查相机对焦是否清晰")
    print("  4. 尝试调整SGBM参数:")
    print("     - 减小block_size到7或9")
    print("     - 减小num_disparities到128或更小")
    print("     - 调整speckle参数")

if avg_disp < 10:
    print("  ⚠️ 平均视差很小，所有物体都很远")
    print("  或者视差计算失败")

print("\n" + "=" * 60)
