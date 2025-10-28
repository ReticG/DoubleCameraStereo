#!/usr/bin/env python3
"""
测试新标定参数的测距精度
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
import yaml
import time

from src.camera.rtsp_reader import RTSPCameraReader
from src.camera.calibration import CameraCalibration
from src.stereo.stereo_matcher import StereoMatcher
from src.detection.yolov8_detector import YOLOv8Detector

print("=" * 60)
print("测试新标定参数")
print("=" * 60)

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
print("\n2. 加载新标定参数...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("❌ 标定加载失败！")
    exit(1)

print(f"✓ 标定参数加载成功")
print(f"  焦距: {calibration.focal_length:.2f} pixels")
print(f"  基线: {calibration.baseline:.3f} m ({calibration.baseline*1000:.1f} mm)")

# 初始化SGBM匹配器
print("\n3. 初始化SGBM匹配器...")
stereo_config = config['stereo']
matcher = StereoMatcher(
    method=stereo_config['method'],
    num_disp=stereo_config['num_disparities'],
    block_size=stereo_config['block_size'],
    speckle_window_size=stereo_config.get('speckle_window_size', 100),
    speckle_range=stereo_config.get('speckle_range', 16)
)
print(f"✓ SGBM配置: num_disp={stereo_config['num_disparities']}, block_size={stereo_config['block_size']}")
print(f"  理论最小测距: {calibration.focal_length * calibration.baseline / stereo_config['num_disparities']:.2f}m")

# 初始化YOLO检测器
print("\n4. 初始化YOLOv8检测器...")
detector = YOLOv8Detector(
    model_path='yolov8n.pt',
    conf_threshold=0.25,
    iou_threshold=0.45
)
print("✓ 检测器初始化完成")

print("\n5. 开始测试...")
print("=" * 60)
print("操作说明：")
print("  - 将物体放在不同距离")
print("  - 按 [空格] 测量当前距离")
print("  - 按 [q] 退出")
print("=" * 60)

# 等待相机稳定
time.sleep(2)

# 处理分辨率
process_resolution = (640, 360)

# 主循环
frame_count = 0
while True:
    left, right = camera_reader.get_frames()
    if left is None or right is None:
        time.sleep(0.01)
        continue

    frame_count += 1

    # 缩放
    left_small = cv2.resize(left, process_resolution)
    right_small = cv2.resize(right, process_resolution)

    # 校正和立体校正
    left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

    # 计算视差
    try:
        disparity, disparity_norm = matcher.compute_disparity(left_rect, right_rect)

        # 分析视差质量
        if frame_count % 30 == 0:  # 每30帧打印一次
            valid_pixels = np.sum(disparity > 0)
            total_pixels = disparity.size
            valid_percent = (valid_pixels / total_pixels) * 100

            if valid_pixels > 0:
                disparity_values = disparity[disparity > 0] / 16.0
                mean_disp = np.mean(disparity_values)
                max_disp = np.max(disparity_values)
                print(f"[视差] 有效: {valid_percent:.1f}%, 平均: {mean_disp:.1f}px, 最大: {max_disp:.1f}px")
            else:
                print(f"[视差] 警告：没有有效视差！")

    except Exception as e:
        print(f"[视差] 计算失败: {e}")
        disparity = None

    # 物体检测
    detections = detector.detect(left_small)

    # 显示
    display = left_small.copy()

    # 计算焦距缩放
    original_width = 1920
    scale_factor = process_resolution[0] / original_width
    scaled_focal = calibration.focal_length * scale_factor

    for det in detections:
        x1, y1, x2, y2 = det['bbox']
        center_x, center_y = det['center']

        # 绘制框
        cv2.rectangle(display, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)

        # 计算深度
        if disparity is not None:
            try:
                disp_value = disparity[int(center_y), int(center_x)] / 16.0
                if disp_value > 0:
                    depth = (scaled_focal * calibration.baseline) / disp_value

                    # 显示信息
                    text = f"{det['class_name']}: {depth:.2f}m (disp={disp_value:.1f})"
                    cv2.putText(display, text, (int(x1), int(y1)-10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                    print(f"[测距] {det['class_name']}: {depth:.2f}m (视差={disp_value:.1f}px)")
            except:
                pass

    # 显示标定信息
    cv2.putText(display, f"F:{scaled_focal:.0f}px B:{calibration.baseline:.3f}m", (10, 30),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
    cv2.putText(display, f"NumDisp: {stereo_config['num_disparities']}", (10, 50),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)

    cv2.imshow("新标定测试", display)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

camera_reader.stop()
cv2.destroyAllWindows()

print("\n测试完成！")
