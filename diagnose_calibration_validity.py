#!/usr/bin/env python3
"""
诊断标定参数有效性
检查标定是否适用于当前相机配置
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
print("Calibration Validity Diagnosis")
print("=" * 60)

# Load calibration
print("\n1. Loading calibration parameters...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("ERROR: Calibration loading failed!")
    exit(1)

print("\n=== Calibration Parameters ===")
print(f"\nLeft Camera Matrix:")
print(calibration.left_camera_matrix)
print(f"\nRight Camera Matrix:")
print(calibration.right_camera_matrix)

print(f"\nRotation Matrix (R):")
print(calibration.R)

print(f"\nTranslation Vector (T) [mm]:")
print(f"  X: {calibration.T[0]:.2f} mm")
print(f"  Y: {calibration.T[1]:.2f} mm")
print(f"  Z: {calibration.T[2]:.2f} mm")

# Check if R is close to identity
print(f"\n=== Rotation Matrix Analysis ===")
identity = np.eye(3)
rotation_diff = np.linalg.norm(calibration.R - identity)
print(f"Distance from identity: {rotation_diff:.6f}")

if rotation_diff < 0.1:
    print("-> Cameras are nearly parallel (good)")
else:
    print(f"-> Cameras have significant rotation")

# Compute rotation angles
import math

# Extract Euler angles from rotation matrix
sy = math.sqrt(calibration.R[0, 0]**2 + calibration.R[1, 0]**2)
singular = sy < 1e-6

if not singular:
    x_angle = math.atan2(calibration.R[2, 1], calibration.R[2, 2])
    y_angle = math.atan2(-calibration.R[2, 0], sy)
    z_angle = math.atan2(calibration.R[1, 0], calibration.R[0, 0])
else:
    x_angle = math.atan2(-calibration.R[1, 2], calibration.R[1, 1])
    y_angle = math.atan2(-calibration.R[2, 0], sy)
    z_angle = 0

print(f"\nRotation angles (degrees):")
print(f"  X-axis (pitch): {math.degrees(x_angle):.2f}°")
print(f"  Y-axis (yaw):   {math.degrees(y_angle):.2f}°")
print(f"  Z-axis (roll):  {math.degrees(z_angle):.2f}°")

# Critical check: Y-axis rotation should be small for stereo
if abs(math.degrees(y_angle)) > 5:
    print("\n*** WARNING: Y-axis rotation > 5 degrees ***")
    print("This indicates cameras are not horizontally aligned!")
    print("This will cause vertical misalignment even after rectification")

# Check translation vector
print(f"\n=== Translation Vector Analysis ===")
baseline = abs(calibration.T[0])  # X component is the baseline
y_offset = abs(calibration.T[1])  # Y component is vertical offset
z_offset = abs(calibration.T[2])  # Z component is depth offset

print(f"Baseline (X): {baseline:.2f} mm = {baseline/10:.2f} cm")
print(f"Vertical offset (Y): {y_offset:.2f} mm = {y_offset/10:.2f} cm")
print(f"Depth offset (Z): {z_offset:.2f} mm = {z_offset/10:.2f} cm")

if y_offset > 20:
    print(f"\n*** WARNING: Vertical offset > 20mm ***")
    print(f"Cameras have significant vertical misalignment!")
    print(f"This is unusual for a stereo rig")

# Initialize cameras to test current configuration
print(f"\n2. Testing current camera configuration...")

with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

camera_config = config['camera']
camera_reader = RTSPCameraReader(
    left_camera_url=camera_config['left']['rtsp_url'],
    right_camera_url=camera_config['right']['rtsp_url'],
    buffer_size=1
)

if not camera_reader.start():
    print("ERROR: Camera initialization failed!")
    exit(1)

print("OK: Cameras started")
time.sleep(2)

# Capture multiple frames to check consistency
print("\n3. Capturing frames to check consistency...")

num_tests = 5
vertical_offsets = []

for test_num in range(num_tests):
    print(f"\nTest {test_num + 1}/{num_tests}:")

    # Flush buffer
    for _ in range(5):
        camera_reader.get_frames()
        time.sleep(0.05)

    # Capture
    left, right = camera_reader.get_frames()

    if left is None or right is None:
        print("  ERROR: Failed to capture")
        continue

    # Resize
    left_small = cv2.resize(left, (640, 360))
    right_small = cv2.resize(right, (640, 360))

    # Rectify
    left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

    # Find features
    sift = cv2.SIFT_create()
    kp1, des1 = sift.detectAndCompute(left_rect, None)
    kp2, des2 = sift.detectAndCompute(right_rect, None)

    # Match
    bf = cv2.BFMatcher()
    matches = bf.knnMatch(des1, des2, k=2)

    good_matches = []
    for m, n in matches:
        if m.distance < 0.7 * n.distance:
            good_matches.append(m)

    # Calculate vertical offset
    if len(good_matches) > 0:
        offsets = []
        for match in good_matches:
            pt1 = kp1[match.queryIdx].pt
            pt2 = kp2[match.trainIdx].pt
            offsets.append(abs(pt1[1] - pt2[1]))

        mean_offset = np.mean(offsets)
        vertical_offsets.append(mean_offset)
        print(f"  Matched features: {len(good_matches)}")
        print(f"  Mean vertical offset: {mean_offset:.2f} pixels")
    else:
        print(f"  No matches found")

    time.sleep(0.5)

camera_reader.stop()

# Analysis
print(f"\n" + "=" * 60)
print("Diagnosis Results")
print("=" * 60)

if len(vertical_offsets) > 0:
    avg_offset = np.mean(vertical_offsets)
    std_offset = np.std(vertical_offsets)

    print(f"\nVertical offset across {len(vertical_offsets)} tests:")
    print(f"  Mean: {avg_offset:.2f} pixels")
    print(f"  Std Dev: {std_offset:.2f} pixels")

    print(f"\n=== Conclusion ===")

    if avg_offset < 2 and std_offset < 1:
        print("GOOD: Rectification is working, offset is acceptable")
    elif avg_offset < 5 and std_offset < 2:
        print("ACCEPTABLE: Rectification working but not optimal")
    else:
        print("POOR: Rectification is NOT working properly")
        print("\nPossible causes:")
        print("1. Calibration was done with different camera setup")
        print("2. Cameras have moved since calibration")
        print("3. Camera synchronization issue (left/right not same moment)")
        print("4. Calibration parameters are incorrect")
        print("\nRecommended action:")
        print("-> Re-calibrate with current camera setup")
        print("-> Ensure cameras don't move after calibration")
        print("-> Verify left/right cameras are synchronized")

print("\n" + "=" * 60)
