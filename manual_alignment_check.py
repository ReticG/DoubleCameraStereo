#!/usr/bin/env python3
"""
手动对齐检查工具 - 让用户点击对应点来测量垂直偏移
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
print("Manual Alignment Check Tool")
print("=" * 60)
print("\nInstructions:")
print("1. Click on a feature in the LEFT image")
print("2. Click on the SAME feature in the RIGHT image")
print("3. The tool will show vertical offset")
print("4. Press 'r' to reset, 'q' to quit, 's' to save")
print("=" * 60)

# Create output directory
output_dir = Path('manual_alignment_check')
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
print("\n2. Loading calibration...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("ERROR: Calibration loading failed!")
    exit(1)

# Wait for camera to stabilize
print("\n3. Waiting for camera to stabilize...")
time.sleep(2)

# Capture frames
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()
camera_reader.stop()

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

# Create side-by-side image for display
display_img = np.hstack([left_rect_color, right_rect_color])
original_display = display_img.copy()

# Draw vertical separator
cv2.line(display_img, (w, 0), (w, h), (0, 255, 255), 2)

# Add labels
cv2.putText(display_img, "LEFT (rectified)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
cv2.putText(display_img, "RIGHT (rectified)", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

# Mouse callback state
points = []  # List of (x, y, is_left) tuples
measurements = []  # List of vertical offset measurements

def mouse_callback(event, x, y, flags, param):
    global display_img, points, measurements

    if event == cv2.EVENT_LBUTTONDOWN:
        # Determine if click is in left or right image
        is_left = x < w
        actual_x = x if is_left else x - w

        points.append((actual_x, y, is_left))

        # Draw point
        color = (0, 255, 0) if is_left else (255, 0, 0)
        cv2.circle(display_img, (x, y), 5, color, -1)

        # Add point number
        point_num = len(points)
        cv2.putText(display_img, f"{point_num}", (x+10, y-10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        print(f"Point {point_num}: ({'LEFT' if is_left else 'RIGHT'}) at ({actual_x}, {y})")

        # If we have a pair (left and right points), measure vertical offset
        if len(points) >= 2 and points[-1][2] != points[-2][2]:
            left_pt = points[-2] if points[-2][2] else points[-1]
            right_pt = points[-1] if not points[-1][2] else points[-2]

            y_offset = abs(left_pt[1] - right_pt[1])
            measurements.append({
                'left': (left_pt[0], left_pt[1]),
                'right': (right_pt[0], right_pt[1]),
                'vertical_offset': y_offset
            })

            # Draw horizontal line across both images at left point Y
            y_left = left_pt[1]
            y_right = right_pt[1]

            # Draw reference line at left point's Y coordinate
            cv2.line(display_img, (0, y_left), (w*2, y_left), (255, 255, 0), 1)

            # Draw arrow showing offset
            start_x = w + right_pt[0]
            cv2.arrowedLine(display_img, (start_x, y_right), (start_x, y_left),
                          (0, 0, 255), 2, tipLength=0.3)

            # Display offset value
            mid_y = int((y_left + y_right) / 2)
            cv2.putText(display_img, f"{y_offset:.1f}px", (start_x + 10, mid_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            print(f"  -> Vertical offset: {y_offset:.1f} pixels")
            print(f"  -> Left Y: {y_left}, Right Y: {y_right}")

            if y_offset < 2:
                print(f"  -> EXCELLENT alignment!")
            elif y_offset < 5:
                print(f"  -> GOOD alignment")
            elif y_offset < 10:
                print(f"  -> ACCEPTABLE alignment")
            else:
                print(f"  -> POOR alignment - significant vertical offset!")

        cv2.imshow("Manual Alignment Check", display_img)

print("\n5. Opening interactive window...")
print("\nClick on corresponding features in left and right images")
print("Press 'r' to reset, 's' to save, 'q' to quit\n")

cv2.namedWindow("Manual Alignment Check")
cv2.setMouseCallback("Manual Alignment Check", mouse_callback)
cv2.imshow("Manual Alignment Check", display_img)

while True:
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break
    elif key == ord('r'):
        # Reset
        display_img = original_display.copy()
        cv2.line(display_img, (w, 0), (w, h), (0, 255, 255), 2)
        cv2.putText(display_img, "LEFT (rectified)", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(display_img, "RIGHT (rectified)", (w+10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        points = []
        measurements = []
        cv2.imshow("Manual Alignment Check", display_img)
        print("\nReset - click new points")
    elif key == ord('s'):
        # Save current image
        filename = output_dir / f"manual_check_{len(measurements)}_measurements.jpg"
        cv2.imwrite(str(filename), display_img)
        print(f"\nSaved: {filename}")

cv2.destroyAllWindows()

# Summary
print("\n" + "=" * 60)
print("Measurement Summary")
print("=" * 60)

if len(measurements) > 0:
    offsets = [m['vertical_offset'] for m in measurements]
    mean_offset = np.mean(offsets)
    max_offset = np.max(offsets)
    min_offset = np.min(offsets)

    print(f"\nTotal measurements: {len(measurements)}")
    print(f"Mean vertical offset: {mean_offset:.2f} pixels")
    print(f"Min vertical offset: {min_offset:.2f} pixels")
    print(f"Max vertical offset: {max_offset:.2f} pixels")

    print(f"\nDetailed measurements:")
    for i, m in enumerate(measurements, 1):
        print(f"  {i}. Left({m['left'][0]}, {m['left'][1]}) -> "
              f"Right({m['right'][0]}, {m['right'][1]}) = "
              f"{m['vertical_offset']:.1f}px offset")

    print(f"\n=== Assessment ===")
    if mean_offset < 2:
        print("EXCELLENT: Rectification is working very well!")
    elif mean_offset < 5:
        print("GOOD: Rectification is working adequately")
    elif mean_offset < 10:
        print("ACCEPTABLE: Rectification has some issues but may be usable")
    else:
        print("POOR: Rectification is not working properly")
        print("Recommendation: Re-calibrate or check camera setup")
else:
    print("\nNo measurements taken")

print("=" * 60)
