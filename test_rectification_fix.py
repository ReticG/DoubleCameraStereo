#!/usr/bin/env python3
"""
Test rectification fix - simple version without special characters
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
print("Testing Rectification Fix")
print("=" * 60)

# Create output directory
output_dir = Path('rectification_test')
output_dir.mkdir(exist_ok=True)

# Load config
with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

# Initialize camera
print("\n1. Initializing cameras...")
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

# Initialize calibration
print("\n2. Loading calibration parameters...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("ERROR: Calibration loading failed!")
    exit(1)

print(f"OK: Calibration loaded")
print(f"  Y-axis offset: {calibration.T[1]:.2f} mm")

# Wait for camera to stabilize
print("\n3. Waiting for camera to stabilize...")
time.sleep(2)

# Capture frames
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

# Resize to processing resolution
process_resolution = (640, 360)
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

h, w = left_small.shape[:2]

# === Test 1: Original images ===
print("\n4. Saving original images...")

if len(left_small.shape) == 2:
    left_color = cv2.cvtColor(left_small, cv2.COLOR_GRAY2BGR)
    right_color = cv2.cvtColor(right_small, cv2.COLOR_GRAY2BGR)
else:
    left_color = left_small.copy()
    right_color = right_small.copy()

# Draw horizontal reference lines (every 30 pixels)
for y in range(0, h, 30):
    cv2.line(left_color, (0, y), (w, y), (0, 255, 0), 1)
    cv2.line(right_color, (0, y), (w, y), (0, 255, 0), 1)

original_comparison = np.hstack([left_color, right_color])
cv2.putText(original_comparison, "Left Original", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
cv2.putText(original_comparison, "Right Original", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

cv2.imwrite(str(output_dir / '1_original_comparison.jpg'), original_comparison)

# === Test 2: Rectified images (with fix) ===
print("\n5. Applying stereo rectification (with resolution scaling fix)...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

if len(left_rect.shape) == 2:
    left_rect_color = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR)
    right_rect_color = cv2.cvtColor(right_rect, cv2.COLOR_GRAY2BGR)
else:
    left_rect_color = left_rect.copy()
    right_rect_color = right_rect.copy()

# Draw horizontal reference lines
for y in range(0, h, 30):
    cv2.line(left_rect_color, (0, y), (w, y), (255, 0, 0), 1)
    cv2.line(right_rect_color, (0, y), (w, y), (255, 0, 0), 1)

rectified_comparison = np.hstack([left_rect_color, right_rect_color])
cv2.putText(rectified_comparison, "Left Rectified (FIXED)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
cv2.putText(rectified_comparison, "Right Rectified (FIXED)", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '2_rectified_comparison_FIXED.jpg'), rectified_comparison)

# === Test 3: Overlay to check alignment ===
print("\n6. Creating overlay to check alignment...")

left_rect_gray = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY) if len(left_rect.shape) == 3 else left_rect
right_rect_gray = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY) if len(right_rect.shape) == 3 else right_rect

overlay = cv2.addWeighted(
    cv2.cvtColor(left_rect_gray, cv2.COLOR_GRAY2BGR), 0.5,
    cv2.cvtColor(right_rect_gray, cv2.COLOR_GRAY2BGR), 0.5, 0
)

cv2.putText(overlay, "Overlay (should have NO ghosting if aligned)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '3_overlay_FIXED.jpg'), overlay)

# === Test 4: Before/After comparison ===
print("\n7. Creating before/after comparison...")

comparison = np.vstack([original_comparison, rectified_comparison])
cv2.imwrite(str(output_dir / '4_before_after_FIXED.jpg'), comparison)

camera_reader.stop()

print("\n" + "=" * 60)
print("Test Complete!")
print("=" * 60)
print(f"\nImages saved to: {output_dir.absolute()}")
print("\nCheck these files:")
print("  1_original_comparison.jpg - Original images with green lines")
print("  2_rectified_comparison_FIXED.jpg - Rectified with resolution scaling fix")
print("  3_overlay_FIXED.jpg - Should have minimal ghosting if fix works")
print("  4_before_after_FIXED.jpg - Side-by-side comparison")
print("\nExpected result:")
print("  - Same object should be at SAME horizontal line in rectified images")
print("  - Overlay should have minimal/no ghosting")
print("=" * 60)
