#!/usr/bin/env python3
"""
诊断标定参数问题 - 检查分辨率不匹配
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
print("诊断标定参数和分辨率匹配问题")
print("=" * 60)

# 加载配置
with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

# 加载标定
print("\n1. 加载标定参数...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("❌ 标定加载失败！")
    exit(1)

print(f"\n=== 标定参数分析 ===")
print(f"\n左相机内参矩阵 (K1):")
print(calibration.left_camera_matrix)
fx_left = calibration.left_camera_matrix[0, 0]
fy_left = calibration.left_camera_matrix[1, 1]
cx_left = calibration.left_camera_matrix[0, 2]
cy_left = calibration.left_camera_matrix[1, 2]
print(f"  fx = {fx_left:.2f} px")
print(f"  fy = {fy_left:.2f} px")
print(f"  cx = {cx_left:.2f} px (主点X)")
print(f"  cy = {cy_left:.2f} px (主点Y)")

print(f"\n右相机内参矩阵 (K2):")
print(calibration.right_camera_matrix)

print(f"\n旋转矩阵 (R):")
print(calibration.R)

print(f"\n平移向量 (T) [单位: mm]:")
print(f"  X = {calibration.T[0]:.2f} mm (水平)")
print(f"  Y = {calibration.T[1]:.2f} mm (垂直) ← 关键")
print(f"  Z = {calibration.T[2]:.2f} mm (深度)")

print(f"\n基线距离: {calibration.baseline*1000:.2f} mm")
print(f"焦距: {calibration.focal_length:.2f} px")

# 分析主点位置是否合理
print(f"\n=== 主点位置分析 ===")
print(f"如果标定时使用的是1920x1080分辨率:")
print(f"  理论主点应该接近: cx ≈ 960, cy ≈ 540")
print(f"  实际主点: cx = {cx_left:.1f}, cy = {cy_left:.1f}")

if abs(cx_left - 960) < 100 and abs(cy_left - 540) < 100:
    print(f"  ✓ 主点位置合理，标定分辨率应该是 1920x1080")
    calibration_resolution = (1920, 1080)
else:
    print(f"  ⚠️ 主点位置异常，请检查标定时使用的分辨率")
    calibration_resolution = None

# 初始化相机检查当前分辨率
print(f"\n2. 检查当前相机分辨率...")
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
time.sleep(1)

# 获取一帧检查分辨率
for _ in range(5):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

if left is not None:
    camera_resolution = (left.shape[1], left.shape[0])
    print(f"\n当前相机原始分辨率: {camera_resolution[0]}x{camera_resolution[1]}")
else:
    print("❌ 无法获取相机图像")
    camera_reader.stop()
    exit(1)

# 检查处理分辨率
process_resolution = (640, 360)
print(f"当前处理分辨率: {process_resolution[0]}x{process_resolution[1]}")

# 关键问题分析
print(f"\n" + "=" * 60)
print("问题分析")
print("=" * 60)

if calibration_resolution:
    print(f"\n✓ 标定分辨率: {calibration_resolution[0]}x{calibration_resolution[1]}")
    print(f"✓ 相机输出分辨率: {camera_resolution[0]}x{camera_resolution[1]}")
    print(f"✓ 实际处理分辨率: {process_resolution[0]}x{process_resolution[1]}")

    if camera_resolution == calibration_resolution:
        print(f"\n✓ 相机分辨率与标定分辨率匹配")
    else:
        print(f"\n⚠️ 相机分辨率与标定分辨率不匹配！")

    scale_factor = process_resolution[0] / calibration_resolution[0]
    print(f"\n处理分辨率缩放比例: {scale_factor:.3f}")
    print(f"  (640 / 1920 = {640/1920:.3f})")

    print(f"\n=== 关键问题 ===")
    print(f"❌ 当前calibration.py中的rectify_stereo():")
    print(f"   - 接收到的图像尺寸: {process_resolution[0]}x{process_resolution[1]}")
    print(f"   - 但使用的相机矩阵是为: {calibration_resolution[0]}x{calibration_resolution[1]} 设计的")
    print(f"   - 主点位置 cx={cx_left:.1f}, cy={cy_left:.1f} 是针对1920x1080的")
    print(f"   - 但实际图像只有640x360，主点已经超出图像范围！")
    print(f"\n这会导致:")
    print(f"   1. 立体校正计算错误")
    print(f"   2. 重映射变换不正确")
    print(f"   3. 极线无法对齐")
    print(f"\n解决方案:")
    print(f"   需要在rectify_stereo()之前，先将相机矩阵缩放到处理分辨率")
    print(f"   即: K_scaled = K_original * scale_factor")
    print(f"       cx_new = cx_old * {scale_factor:.3f}")
    print(f"       cy_new = cy_old * {scale_factor:.3f}")

camera_reader.stop()

print(f"\n" + "=" * 60)
print("结论")
print("=" * 60)
print(f"\n这就是立体校正失败的根本原因！")
print(f"相机矩阵的主点坐标(cx, cy)必须与图像分辨率匹配")
print(f"当前代码在缩放图像后，没有同步缩放相机矩阵")
print("=" * 60)
