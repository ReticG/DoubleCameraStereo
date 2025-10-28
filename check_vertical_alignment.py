#!/usr/bin/env python3
"""
检查左右相机垂直对齐问题
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
import yaml
import time
from pathlib import Path

from src.camera.rtsp_reader import RTSPCameraReader
from src.camera.calibration import CameraCalibration

print("=" * 60)
print("检查相机垂直对齐")
print("=" * 60)

# 创建输出目录
output_dir = Path('vertical_alignment_check')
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

# 查看平移向量
print(f"\n平移向量T (单位:mm):")
print(f"  X (水平): {calibration.T[0]:.2f} mm")
print(f"  Y (垂直): {calibration.T[1]:.2f} mm ← 关键！")
print(f"  Z (深度): {calibration.T[2]:.2f} mm")

if abs(calibration.T[1]) > 10:
    print(f"\n⚠️ 警告: Y轴偏移 {calibration.T[1]:.2f}mm 较大！")
    print(f"   这意味着两个相机垂直位置不同（一个高一个低）")

# 等待相机稳定
print("\n3. 等待相机稳定...")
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

h, w = left_small.shape[:2]

# === 1. 原始图像对比 ===
print("\n4. 生成原始图像对比（应该能看到垂直偏移）...")

# 转换为彩色
if len(left_small.shape) == 2:
    left_color = cv2.cvtColor(left_small, cv2.COLOR_GRAY2BGR)
    right_color = cv2.cvtColor(right_small, cv2.COLOR_GRAY2BGR)
else:
    left_color = left_small.copy()
    right_color = right_small.copy()

# 绘制水平参考线
for y in range(0, h, 40):
    cv2.line(left_color, (0, y), (w, y), (0, 255, 0), 1)
    cv2.line(right_color, (0, y), (w, y), (0, 255, 0), 1)

# 并排显示
original_side_by_side = np.hstack([left_color, right_color])
cv2.putText(original_side_by_side, "Left Original", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
cv2.putText(original_side_by_side, "Right Original", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
cv2.putText(original_side_by_side, "Same object should be at DIFFERENT heights (before rectification)",
            (10, h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '1_original_side_by_side.jpg'), original_side_by_side)

# === 2. 校正后图像对比 ===
print("\n5. 应用立体校正...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

# 转换为彩色
if len(left_rect.shape) == 2:
    left_rect_color = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR)
    right_rect_color = cv2.cvtColor(right_rect, cv2.COLOR_GRAY2BGR)
else:
    left_rect_color = left_rect.copy()
    right_rect_color = right_rect.copy()

# 绘制水平参考线
for y in range(0, h, 40):
    cv2.line(left_rect_color, (0, y), (w, y), (255, 0, 0), 1)
    cv2.line(right_rect_color, (0, y), (w, y), (255, 0, 0), 1)

# 并排显示
rectified_side_by_side = np.hstack([left_rect_color, right_rect_color])
cv2.putText(rectified_side_by_side, "Left Rectified", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
cv2.putText(rectified_side_by_side, "Right Rectified", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
cv2.putText(rectified_side_by_side, "Same object should be at SAME height (after rectification)",
            (10, h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '2_rectified_side_by_side.jpg'), rectified_side_by_side)

# === 3. 对比图（上下对比）===
print("\n6. 生成对比图...")
comparison = np.vstack([original_side_by_side, rectified_side_by_side])
cv2.imwrite(str(output_dir / '3_before_after_comparison.jpg'), comparison)

# === 4. 半透明叠加对比 ===
print("\n7. 生成叠加对比（检测对齐精度）...")

# 原始图像叠加
left_orig_gray = cv2.cvtColor(left_small, cv2.COLOR_BGR2GRAY) if len(left_small.shape) == 3 else left_small
right_orig_gray = cv2.cvtColor(right_small, cv2.COLOR_BGR2GRAY) if len(right_small.shape) == 3 else right_small

overlay_original = cv2.addWeighted(
    cv2.cvtColor(left_orig_gray, cv2.COLOR_GRAY2BGR), 0.5,
    cv2.cvtColor(right_orig_gray, cv2.COLOR_GRAY2BGR), 0.5, 0
)
cv2.putText(overlay_original, "Original: Red tint = vertical misalignment", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '4_overlay_original.jpg'), overlay_original)

# 校正后图像叠加
left_rect_gray = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY) if len(left_rect.shape) == 3 else left_rect
right_rect_gray = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY) if len(right_rect.shape) == 3 else right_rect

overlay_rectified = cv2.addWeighted(
    cv2.cvtColor(left_rect_gray, cv2.COLOR_GRAY2BGR), 0.5,
    cv2.cvtColor(right_rect_gray, cv2.COLOR_GRAY2BGR), 0.5, 0
)
cv2.putText(overlay_rectified, "Rectified: Should have minimal tint = good alignment", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '5_overlay_rectified.jpg'), overlay_rectified)

camera_reader.stop()

# 诊断报告
print("\n" + "=" * 60)
print("诊断报告")
print("=" * 60)

print(f"\n1. 相机垂直偏移:")
print(f"   Y轴偏移: {calibration.T[1]:.2f} mm")

if abs(calibration.T[1]) < 5:
    print(f"   ✓ 很小 - 相机垂直对齐良好")
elif abs(calibration.T[1]) < 15:
    print(f"   ⚠️ 中等 - 有一定垂直偏移，立体校正会纠正")
else:
    print(f"   ✗ 较大 - 两个相机高度差异明显")

print(f"\n2. 查看生成的图像:")
print(f"   1_original_side_by_side.jpg:")
print(f"      - 绿色参考线")
print(f"      - 找一个明显物体（如桶）")
print(f"      - 在左右图像中应该在**不同高度**（因为硬件偏移）")

print(f"\n   2_rectified_side_by_side.jpg:")
print(f"      - 红色参考线")
print(f"      - 同一个物体在左右图像中应该在**相同高度**")
print(f"      - 如果对齐，说明立体校正成功！")

print(f"\n3. 判断标准:")
print(f"   ✓ 如果校正后物体在同一水平线 → 标定和校正都正确")
print(f"   ✗ 如果校正后物体仍在不同高度 → 标定可能有问题")

print(f"\n4. 您观察到的现象:")
print(f"   您说：\"右边相机拍的桶在更高的位置\"")
print(f"   这在**原始图像**中是正常的（硬件安装导致）")
print(f"   关键是看**校正后**的图像是否对齐！")

print("\n" + "=" * 60)
print(f"图像已保存到: {output_dir.absolute()}")
print("=" * 60)

print("\n请查看 2_rectified_side_by_side.jpg：")
print("找到桶的位置，看左右图像中是否在同一条红线上！")
print("=" * 60)
