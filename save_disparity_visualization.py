#!/usr/bin/env python3
"""
保存视差深度图可视化结果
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
from src.stereo.stereo_matcher import StereoMatcher

print("=" * 60)
print("保存视差深度图可视化")
print("=" * 60)

# 创建输出目录
output_dir = Path('disparity_visualization')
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

print(f"✓ 标定参数:")
print(f"  焦距: {calibration.focal_length:.2f} px")
print(f"  基线: {calibration.baseline:.3f} m")

# 初始化SGBM
print("\n3. 初始化SGBM...")
stereo_config = config['stereo']
matcher = StereoMatcher(
    method=stereo_config['method'],
    num_disp=stereo_config['num_disparities'],
    block_size=stereo_config['block_size'],
    speckle_window_size=stereo_config.get('speckle_window_size', 100),
    speckle_range=stereo_config.get('speckle_range', 16)
)
print(f"✓ SGBM参数:")
print(f"  num_disparities: {stereo_config['num_disparities']}")
print(f"  block_size: {stereo_config['block_size']}")
print(f"  speckle_window: {stereo_config.get('speckle_window_size', 100)}")
print(f"  speckle_range: {stereo_config.get('speckle_range', 16)}")

# 处理分辨率
process_resolution = (640, 360)
original_width = 1920
scale_factor = process_resolution[0] / original_width
scaled_focal = calibration.focal_length * scale_factor

print(f"\n4. 处理分辨率: {process_resolution}")
print(f"  缩放因子: {scale_factor:.3f}")
print(f"  缩放后焦距: {scaled_focal:.2f} px")

# 等待相机稳定
print("\n5. 等待相机稳定...")
time.sleep(2)

# 采集一帧
print("\n6. 采集图像...")
for _ in range(10):  # 丢弃前几帧
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

if left is None or right is None:
    print("❌ 无法获取图像！")
    camera_reader.stop()
    exit(1)

print(f"✓ 图像获取成功: {left.shape}")

# 缩放到处理分辨率
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

# 保存原始图像
cv2.imwrite(str(output_dir / '1_left_original.jpg'), left_small)
cv2.imwrite(str(output_dir / '2_right_original.jpg'), right_small)
print(f"\n✓ 已保存原始图像")

# 立体校正（内部已包含去畸变）
print("\n7. 应用立体校正（包含去畸变）...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)
cv2.imwrite(str(output_dir / '3_left_rectified.jpg'), left_rect)
cv2.imwrite(str(output_dir / '4_right_rectified.jpg'), right_rect)
print(f"✓ 已保存立体校正图像")

# 计算视差
print("\n8. 计算视差图...")
try:
    disparity, disparity_norm = matcher.compute_disparity(left_rect, right_rect)

    # 分析视差
    total_pixels = disparity.size
    valid_pixels = np.sum(disparity > 0)
    valid_percent = (valid_pixels / total_pixels) * 100

    print(f"\n=== 视差图分析 ===")
    print(f"总像素: {total_pixels}")
    print(f"有效像素: {valid_pixels} ({valid_percent:.2f}%)")

    if valid_pixels > 0:
        disparity_values = disparity[disparity > 0] / 16.0
        mean_disp = np.mean(disparity_values)
        median_disp = np.median(disparity_values)
        min_disp = np.min(disparity_values)
        max_disp = np.max(disparity_values)

        print(f"视差范围: {min_disp:.1f} - {max_disp:.1f} px")
        print(f"平均视差: {mean_disp:.1f} px")
        print(f"中位数视差: {median_disp:.1f} px")

        # 转换为深度
        mean_depth = (scaled_focal * calibration.baseline) / mean_disp
        max_depth = (scaled_focal * calibration.baseline) / min_disp
        min_depth = (scaled_focal * calibration.baseline) / max_disp

        print(f"\n=== 对应深度范围 ===")
        print(f"最近: {min_depth:.2f} m (视差={max_disp:.1f}px)")
        print(f"平均: {mean_depth:.2f} m (视差={mean_disp:.1f}px)")
        print(f"最远: {max_depth:.2f} m (视差={min_disp:.1f}px)")

    # 保存原始视差图（归一化）
    cv2.imwrite(str(output_dir / '5_disparity_normalized.jpg'), disparity_norm)

    # 创建彩色视差图（更直观）
    disparity_color = cv2.applyColorMap(disparity_norm, cv2.COLORMAP_JET)
    cv2.imwrite(str(output_dir / '6_disparity_color.jpg'), disparity_color)

    # 创建深度图
    depth_map = np.zeros_like(disparity, dtype=np.float32)
    mask = disparity > 0
    depth_map[mask] = (scaled_focal * calibration.baseline) / (disparity[mask] / 16.0)

    # 限制深度范围用于可视化（0-10米）
    depth_vis = np.clip(depth_map, 0, 10)
    depth_vis_normalized = ((10 - depth_vis) / 10 * 255).astype(np.uint8)  # 近的亮，远的暗
    depth_vis_color = cv2.applyColorMap(depth_vis_normalized, cv2.COLORMAP_JET)

    # 将无效区域标记为黑色
    depth_vis_color[~mask] = [0, 0, 0]

    cv2.imwrite(str(output_dir / '7_depth_map_color.jpg'), depth_vis_color)

    # 创建对比图（左图 + 视差图）
    h, w = left_rect.shape[:2]
    comparison = np.zeros((h, w*2, 3), dtype=np.uint8)
    comparison[:, :w] = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR) if len(left_rect.shape) == 2 else left_rect
    comparison[:, w:] = disparity_color

    # 添加文字标注
    cv2.putText(comparison, "Left Rectified", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(comparison, "Disparity Map", (w+10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(comparison, f"Valid: {valid_percent:.1f}%", (w+10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

    cv2.imwrite(str(output_dir / '8_comparison.jpg'), comparison)

    print(f"\n✓ 视差图已保存")

except Exception as e:
    print(f"❌ 视差计算失败: {e}")
    import traceback
    traceback.print_exc()

camera_reader.stop()

print("\n" + "=" * 60)
print("完成！图像已保存到:")
print(f"  {output_dir.absolute()}")
print("=" * 60)
print("\n文件说明:")
print("  1-2: 原始左右图像")
print("  3-4: 立体校正后的图像（已包含去畸变，用于视差计算）")
print("  5: 视差图（灰度）")
print("  6: 视差图（彩色 - 红色=近，蓝色=远）")
print("  7: 深度图（彩色 - 红色=近，蓝色=远）")
print("  8: 对比图（左图 + 视差图）")
print("\n查看 6_disparity_color.jpg 可以直观看到视差质量！")
print("=" * 60)
