#!/usr/bin/env python3
"""
测试去畸变的必要性
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
import yaml
from pathlib import Path

from src.camera.rtsp_reader import RTSPCameraReader
from src.camera.calibration import CameraCalibration
from src.stereo.stereo_matcher import StereoMatcher

print("=" * 60)
print("测试去畸变的必要性")
print("=" * 60)

# 创建输出目录
output_dir = Path('undistort_test')
output_dir.mkdir(exist_ok=True)

# 加载配置
with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

# 初始化相机
print("\n1. 初始化相机...")
camera_config = config['camera']
camera_reader = RTSPCameraReader(
    left_camera_url=camera_config['left']['rtsp_url'],
    right_camera_url=camera_config['right']['rtsp_url'],
    buffer_size=1
)

if not camera_reader.start():
    print("❌ 相机启动失败！")
    exit(1)

print("✓ 相机启动成功")

# 初始化标定
print("\n2. 加载标定参数...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("❌ 标定加载失败！")
    exit(1)

print(f"✓ 畸变系数:")
print(f"  左: k1={calibration.left_dist_coeffs[0]:.3f}, k2={calibration.left_dist_coeffs[1]:.3f}")
print(f"  右: k1={calibration.right_dist_coeffs[0]:.3f}, k2={calibration.right_dist_coeffs[1]:.3f}")

# 初始化SGBM
print("\n3. 初始化SGBM...")
stereo_config = config['stereo']
matcher = StereoMatcher(
    method=stereo_config['method'],
    num_disp=stereo_config['num_disparities'],
    block_size=stereo_config['block_size'],
    use_wls_filter=False  # 禁用WLS以便对比
)

# 等待相机稳定
import time
print("\n4. 等待相机稳定...")
time.sleep(2)

# 采集一帧
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

# 缩放
process_resolution = (640, 360)
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

# 保存原始图像
cv2.imwrite(str(output_dir / '1_left_original.jpg'), left_small)
cv2.imwrite(str(output_dir / '2_right_original.jpg'), right_small)

print("\n5. 测试方案A：有去畸变（正常流程）")
print("   原始 → 去畸变 → 立体校正 → 视差计算")

# 正常流程
left_undist, right_undist = calibration.undistort_images(left_small, right_small)
left_rect_A, right_rect_A = calibration.rectify_stereo(left_undist, right_undist)

# 绘制极线用于对比
h, w = left_rect_A.shape[:2]
left_with_lines_A = cv2.cvtColor(left_rect_A, cv2.COLOR_GRAY2BGR) if len(left_rect_A.shape) == 2 else left_rect_A.copy()
right_with_lines_A = cv2.cvtColor(right_rect_A, cv2.COLOR_GRAY2BGR) if len(right_rect_A.shape) == 2 else right_rect_A.copy()

# 绘制水平极线
for y in range(0, h, 30):
    cv2.line(left_with_lines_A, (0, y), (w, y), (0, 255, 0), 1)
    cv2.line(right_with_lines_A, (0, y), (w, y), (0, 255, 0), 1)

cv2.imwrite(str(output_dir / '3A_left_rectified_with_undistort.jpg'), left_with_lines_A)
cv2.imwrite(str(output_dir / '4A_right_rectified_with_undistort.jpg'), right_with_lines_A)

# 计算视差
try:
    disparity_A, disparity_norm_A = matcher.compute_disparity(left_rect_A, right_rect_A)
    valid_A = np.sum(disparity_A > 0)
    total = disparity_A.size
    valid_percent_A = (valid_A / total) * 100

    # 保存视差图
    disparity_color_A = cv2.applyColorMap(disparity_norm_A, cv2.COLORMAP_JET)
    cv2.imwrite(str(output_dir / '5A_disparity_with_undistort.jpg'), disparity_color_A)

    print(f"✓ 有效像素: {valid_percent_A:.1f}%")
except Exception as e:
    print(f"❌ 视差计算失败: {e}")
    valid_percent_A = 0

print("\n6. 测试方案B：无去畸变（跳过去畸变）")
print("   原始 → 立体校正 → 视差计算")

# 跳过去畸变，直接立体校正
try:
    left_rect_B, right_rect_B = calibration.rectify_stereo(left_small, right_small)

    # 绘制极线
    left_with_lines_B = cv2.cvtColor(left_rect_B, cv2.COLOR_GRAY2BGR) if len(left_rect_B.shape) == 2 else left_rect_B.copy()
    right_with_lines_B = cv2.cvtColor(right_rect_B, cv2.COLOR_GRAY2BGR) if len(right_rect_B.shape) == 2 else right_rect_B.copy()

    for y in range(0, h, 30):
        cv2.line(left_with_lines_B, (0, y), (w, y), (0, 0, 255), 1)
        cv2.line(right_with_lines_B, (0, y), (w, y), (0, 0, 255), 1)

    cv2.imwrite(str(output_dir / '3B_left_rectified_without_undistort.jpg'), left_with_lines_B)
    cv2.imwrite(str(output_dir / '4B_right_rectified_without_undistort.jpg'), right_with_lines_B)

    # 计算视差
    disparity_B, disparity_norm_B = matcher.compute_disparity(left_rect_B, right_rect_B)
    valid_B = np.sum(disparity_B > 0)
    valid_percent_B = (valid_B / total) * 100

    disparity_color_B = cv2.applyColorMap(disparity_norm_B, cv2.COLORMAP_JET)
    cv2.imwrite(str(output_dir / '5B_disparity_without_undistort.jpg'), disparity_color_B)

    print(f"✓ 有效像素: {valid_percent_B:.1f}%")
except Exception as e:
    print(f"❌ 视差计算失败: {e}")
    valid_percent_B = 0

camera_reader.stop()

# 对比总结
print("\n" + "=" * 60)
print("对比结果")
print("=" * 60)
print(f"\n方案A（有去畸变）:")
print(f"  有效像素: {valid_percent_A:.1f}%")
print(f"\n方案B（无去畸变）:")
print(f"  有效像素: {valid_percent_B:.1f}%")

if valid_percent_A > valid_percent_B * 1.2:
    print(f"\n✓ 结论: 去畸变是必要的！")
    print(f"  有效像素提升: {valid_percent_A - valid_percent_B:.1f}%")
elif valid_percent_B > valid_percent_A * 1.2:
    print(f"\n⚠️ 结论: 跳过去畸变反而更好？")
    print(f"  这很少见，可能是标定参数问题")
else:
    print(f"\n≈ 结论: 差异不大（<20%）")
    print(f"  可以考虑跳过去畸变以提升性能")

print("\n查看图像对比:")
print(f"  3A vs 3B: 立体校正后的左图（绿线=有去畸变，红线=无去畸变）")
print(f"  5A vs 5B: 视差图对比")
print(f"  重点观察: 极线是否对齐，视差图质量")
print("=" * 60)
