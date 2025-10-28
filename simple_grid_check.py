#!/usr/bin/env python3
"""
简单网格检查 - 用密集网格线直观显示对齐情况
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
print("Simple Grid Alignment Check")
print("=" * 60)

# Create output directory
output_dir = Path('grid_alignment_check')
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

print("\n5. Creating visualizations...")

# === Visualization 1: Dense horizontal lines (every 10px) ===
left_dense = left_rect_color.copy()
right_dense = right_rect_color.copy()

# Rainbow colors for easy tracking
colors = [
    (255, 0, 0),     # Red
    (255, 127, 0),   # Orange
    (255, 255, 0),   # Yellow
    (0, 255, 0),     # Green
    (0, 255, 255),   # Cyan
    (0, 0, 255),     # Blue
    (127, 0, 255),   # Purple
]

for i, y in enumerate(range(0, h, 10)):
    color = colors[i % len(colors)]
    cv2.line(left_dense, (0, y), (w, y), color, 1)
    cv2.line(right_dense, (0, y), (w, y), color, 1)

    # Add Y coordinate labels every 50 pixels
    if y % 50 == 0:
        cv2.putText(left_dense, f"{y}", (5, y-3),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(right_dense, f"{y}", (5, y-3),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

dense_grid = np.hstack([left_dense, right_dense])
cv2.line(dense_grid, (w, 0), (w, h), (255, 255, 255), 2)
cv2.putText(dense_grid, "LEFT - Dense Grid (10px)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.putText(dense_grid, "RIGHT - Dense Grid (10px)", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.putText(dense_grid, "Same object should be on SAME COLOR line", (10, h-10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '1_dense_grid.jpg'), dense_grid)
print(f"  Saved: 1_dense_grid.jpg")

# === Visualization 2: Sparse numbered lines (every 30px) ===
left_sparse = left_rect_color.copy()
right_sparse = right_rect_color.copy()

line_colors = [(0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0)]

for i, y in enumerate(range(0, h, 30)):
    color = line_colors[(i // 2) % len(line_colors)]
    thickness = 2 if i % 2 == 0 else 1

    cv2.line(left_sparse, (0, y), (w, y), color, thickness)
    cv2.line(right_sparse, (0, y), (w, y), color, thickness)

    # Add line numbers
    label = f"Line {i}: Y={y}"
    cv2.putText(left_sparse, label, (10, y-5),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(right_sparse, label, (10, y-5),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

sparse_grid = np.hstack([left_sparse, right_sparse])
cv2.line(sparse_grid, (w, 0), (w, h), (255, 255, 255), 2)
cv2.putText(sparse_grid, "LEFT - Numbered Lines", (10, 20),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.putText(sparse_grid, "RIGHT - Numbered Lines", (w+10, 20),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

cv2.imwrite(str(output_dir / '2_numbered_lines.jpg'), sparse_grid)
print(f"  Saved: 2_numbered_lines.jpg")

# === Visualization 3: Blended overlay with grid ===
# Blend left and right to see ghosting
overlay = cv2.addWeighted(left_rect_color, 0.5, right_rect_color, 0.5, 0)

# Add grid on overlay
for i, y in enumerate(range(0, h, 20)):
    color = (255, 255, 255)
    cv2.line(overlay, (0, y), (w, y), color, 1)
    if y % 40 == 0:
        cv2.putText(overlay, f"{y}", (5, y-3),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)

cv2.putText(overlay, "Blended Overlay - Look for ghosting", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
cv2.putText(overlay, "Vertical offset = visible double edges", (10, h-10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

cv2.imwrite(str(output_dir / '3_overlay_with_grid.jpg'), overlay)
print(f"  Saved: 3_overlay_with_grid.jpg")

# === Visualization 4: Anaglyph (Red-Cyan 3D glasses effect) ===
# If alignment is perfect, anaglyph should look sharp
# If misaligned, will see red/cyan fringing on vertical edges
anaglyph = np.zeros_like(left_rect_color)
anaglyph[:, :, 0] = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY) if len(right_rect.shape) == 3 else right_rect  # Red from right
left_gray = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY) if len(left_rect.shape) == 3 else left_rect
anaglyph[:, :, 1] = left_gray  # Green from left
anaglyph[:, :, 2] = left_gray  # Blue from left

cv2.putText(anaglyph, "Anaglyph View", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
cv2.putText(anaglyph, "Vertical misalignment = Red/Cyan fringing on vertical edges", (10, h-10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

cv2.imwrite(str(output_dir / '4_anaglyph.jpg'), anaglyph)
print(f"  Saved: 4_anaglyph.jpg")

# === Generate instructions ===
instructions = np.zeros((600, 900, 3), dtype=np.uint8)
instructions[:] = (30, 30, 30)

texts = [
    ("How to Check Alignment:", 40, (0, 255, 255), 1.0, 2),
    ("", 70, (255, 255, 255), 0.6, 1),
    ("File 1: Dense Grid (10px spacing)", 110, (0, 255, 0), 0.7, 2),
    ("  - Rainbow colored lines every 10 pixels", 140, (200, 200, 200), 0.5, 1),
    ("  - Find a VERTICAL edge (door, wall corner, object edge)", 165, (200, 200, 200), 0.5, 1),
    ("  - Check if it's on the SAME COLOR line in left & right", 190, (200, 200, 200), 0.5, 1),
    ("  - If same color -> GOOD alignment!", 215, (0, 255, 0), 0.5, 1),
    ("  - If different color -> BAD alignment", 240, (0, 0, 255), 0.5, 1),
    ("", 270, (255, 255, 255), 0.6, 1),
    ("File 2: Numbered Lines (30px spacing)", 300, (0, 255, 0), 0.7, 2),
    ("  - Each line has a number and Y coordinate", 330, (200, 200, 200), 0.5, 1),
    ("  - Find same feature in left and right", 355, (200, 200, 200), 0.5, 1),
    ("  - Compare line numbers - should be SAME", 380, (200, 200, 200), 0.5, 1),
    ("", 410, (255, 255, 255), 0.6, 1),
    ("File 3: Overlay with Grid", 440, (0, 255, 0), 0.7, 2),
    ("  - Blended left+right images", 470, (200, 200, 200), 0.5, 1),
    ("  - VERTICAL offset shows as ghosting/double edges", 495, (200, 200, 200), 0.5, 1),
    ("  - HORIZONTAL offset is NORMAL (that's disparity!)", 520, (200, 200, 200), 0.5, 1),
    ("", 550, (255, 255, 255), 0.6, 1),
    ("REMEMBER: Horizontal offset is expected! Only check VERTICAL.", 580, (255, 255, 0), 0.6, 2),
]

for text, y, color, scale, thickness in texts:
    cv2.putText(instructions, text, (20, y), cv2.FONT_HERSHEY_SIMPLEX,
                scale, color, thickness)

cv2.imwrite(str(output_dir / '0_INSTRUCTIONS.jpg'), instructions)
print(f"  Saved: 0_INSTRUCTIONS.jpg")

print("\n" + "=" * 60)
print("Visualization Complete!")
print("=" * 60)
print(f"\nImages saved to: {output_dir.absolute()}")
print("\nPlease check:")
print("  0_INSTRUCTIONS.jpg - Read this first!")
print("  1_dense_grid.jpg - Rainbow grid for easy visual check")
print("  2_numbered_lines.jpg - Numbered lines for precise comparison")
print("  3_overlay_with_grid.jpg - Blended view to see ghosting")
print("  4_anaglyph.jpg - Red/cyan view (vertical fringing = misalignment)")
print("\nWhat to look for:")
print("  1. Pick a clear vertical edge (door frame, wall corner)")
print("  2. In file 1, is it on the SAME COLOR line in left & right?")
print("  3. In file 2, is it on the SAME LINE NUMBER in left & right?")
print("=" * 60)
