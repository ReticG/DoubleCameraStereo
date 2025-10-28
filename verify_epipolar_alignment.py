#!/usr/bin/env python3
"""
验证极线对齐 - 重点检查垂直方向是否对齐
水平方向的偏移是正常的（这就是视差）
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
print("Epipolar Line Alignment Verification")
print("=" * 60)

# Create output directory
output_dir = Path('epipolar_verification')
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

# Apply rectification
print("\n4. Applying stereo rectification...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

h, w = left_rect.shape[:2]

# Convert to color if needed
if len(left_rect.shape) == 2:
    left_rect_color = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR)
    right_rect_color = cv2.cvtColor(right_rect, cv2.COLOR_GRAY2BGR)
else:
    left_rect_color = left_rect.copy()
    right_rect_color = right_rect.copy()

# === Critical Visualization: Epipolar Lines ===
print("\n5. Creating epipolar line visualization...")

# Draw epipolar lines (horizontal, every 20 pixels)
epipolar_viz = np.hstack([left_rect_color, right_rect_color])

line_colors = [(0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0)]
for i, y in enumerate(range(0, h, 20)):
    color = line_colors[i % len(line_colors)]
    # Draw same color line on both left and right images at SAME Y coordinate
    cv2.line(epipolar_viz, (0, y), (w*2, y), color, 1)
    # Add line number
    cv2.putText(epipolar_viz, f"{y}", (5, y-5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(epipolar_viz, f"{y}", (w+5, y-5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

cv2.putText(epipolar_viz, "Left Rectified", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
cv2.putText(epipolar_viz, "Right Rectified", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

cv2.imwrite(str(output_dir / '1_epipolar_lines.jpg'), epipolar_viz)

# === Visual Guide ===
print("\n6. Creating visual guide...")

guide = np.zeros((500, 800, 3), dtype=np.uint8)
guide[:] = (40, 40, 40)

texts = [
    ("Epipolar Alignment Check", 30, (0, 255, 255), 0.9, 2),
    ("", 60, (255, 255, 255), 0.6, 1),
    ("What to check:", 90, (0, 255, 0), 0.7, 2),
    ("", 120, (255, 255, 255), 0.6, 1),
    ("1. Find a VERTICAL edge (door frame, wall corner)", 150, (255, 255, 255), 0.5, 1),
    ("2. Check if it's at SAME HEIGHT in left/right", 180, (255, 255, 255), 0.5, 1),
    ("   Example: Door top at Y=100 in left", 210, (200, 200, 200), 0.5, 1),
    ("            Door top at Y=100 in right too", 240, (200, 200, 200), 0.5, 1),
    ("", 270, (255, 255, 255), 0.6, 1),
    ("IMPORTANT:", 300, (0, 0, 255), 0.7, 2),
    ("- Horizontal offset is NORMAL (that's disparity!)", 330, (255, 255, 255), 0.5, 1),
    ("- Only VERTICAL alignment matters", 360, (255, 255, 255), 0.5, 1),
    ("", 390, (255, 255, 255), 0.6, 1),
    ("Success = Same object on same colored line", 420, (0, 255, 0), 0.6, 1),
    ("Failure = Same object on different lines", 450, (0, 0, 255), 0.6, 1),
]

for text, y, color, scale, thickness in texts:
    cv2.putText(guide, text, (20, y), cv2.FONT_HERSHEY_SIMPLEX,
                scale, color, thickness)

cv2.imwrite(str(output_dir / '0_guide.jpg'), guide)

# === Measure vertical offset ===
print("\n7. Measuring vertical alignment quality...")

# Use feature matching to find corresponding points
sift = cv2.SIFT_create()
kp1, des1 = sift.detectAndCompute(left_rect, None)
kp2, des2 = sift.detectAndCompute(right_rect, None)

# Match features
bf = cv2.BFMatcher()
matches = bf.knnMatch(des1, des2, k=2)

# Apply ratio test
good_matches = []
for m, n in matches:
    if m.distance < 0.7 * n.distance:
        good_matches.append(m)

# Calculate vertical offsets
vertical_offsets = []
for match in good_matches:
    pt1 = kp1[match.queryIdx].pt  # (x, y) in left image
    pt2 = kp2[match.trainIdx].pt  # (x, y) in right image

    vertical_offset = abs(pt1[1] - pt2[1])  # |y1 - y2|
    vertical_offsets.append(vertical_offset)

if len(vertical_offsets) > 0:
    mean_vertical_offset = np.mean(vertical_offsets)
    max_vertical_offset = np.max(vertical_offsets)
    median_vertical_offset = np.median(vertical_offsets)

    print(f"\n=== Vertical Alignment Analysis ===")
    print(f"Matched features: {len(good_matches)}")
    print(f"Mean vertical offset: {mean_vertical_offset:.2f} pixels")
    print(f"Median vertical offset: {median_vertical_offset:.2f} pixels")
    print(f"Max vertical offset: {max_vertical_offset:.2f} pixels")

    print(f"\n=== Quality Assessment ===")
    if mean_vertical_offset < 1.0:
        print(f"EXCELLENT: Mean offset < 1 pixel")
        print(f"Rectification is working perfectly!")
        quality = "EXCELLENT"
    elif mean_vertical_offset < 2.0:
        print(f"GOOD: Mean offset < 2 pixels")
        print(f"Rectification is working well")
        quality = "GOOD"
    elif mean_vertical_offset < 5.0:
        print(f"ACCEPTABLE: Mean offset < 5 pixels")
        print(f"Rectification is working but could be better")
        quality = "ACCEPTABLE"
    else:
        print(f"POOR: Mean offset >= 5 pixels")
        print(f"Rectification may still have issues")
        quality = "POOR"

    # Create quality report image
    report = np.zeros((400, 700, 3), dtype=np.uint8)
    report[:] = (40, 40, 40)

    cv2.putText(report, "Vertical Alignment Report", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)

    cv2.putText(report, f"Matched Features: {len(good_matches)}", (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
    cv2.putText(report, f"Mean Vertical Offset: {mean_vertical_offset:.2f} px", (20, 140),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
    cv2.putText(report, f"Median Vertical Offset: {median_vertical_offset:.2f} px", (20, 180),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
    cv2.putText(report, f"Max Vertical Offset: {max_vertical_offset:.2f} px", (20, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)

    quality_color = {
        "EXCELLENT": (0, 255, 0),
        "GOOD": (0, 255, 255),
        "ACCEPTABLE": (0, 165, 255),
        "POOR": (0, 0, 255)
    }

    cv2.putText(report, f"Quality: {quality}", (20, 280),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, quality_color[quality], 2)

    cv2.putText(report, "Note: Horizontal offset is expected (disparity)", (20, 340),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    cv2.putText(report, "Only vertical alignment matters for rectification", (20, 370),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    cv2.imwrite(str(output_dir / '2_quality_report.jpg'), report)

    # Draw matched features
    match_viz = cv2.drawMatches(left_rect, kp1, right_rect, kp2,
                                 good_matches[:50], None,  # Only show first 50
                                 flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS)
    cv2.imwrite(str(output_dir / '3_feature_matches.jpg'), match_viz)

else:
    print("WARNING: No feature matches found")

camera_reader.stop()

print("\n" + "=" * 60)
print("Verification Complete!")
print("=" * 60)
print(f"\nImages saved to: {output_dir.absolute()}")
print("\nFiles:")
print("  0_guide.jpg - How to check alignment")
print("  1_epipolar_lines.jpg - Visual check (same color line = same height)")
print("  2_quality_report.jpg - Numerical quality assessment")
print("  3_feature_matches.jpg - Feature correspondence visualization")
print("=" * 60)
