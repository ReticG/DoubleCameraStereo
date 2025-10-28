#!/usr/bin/env python3
"""
诊断视差计算失败的原因
可视化哪些区域有纹理，哪些区域无纹理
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
print("Disparity Failure Diagnosis")
print("=" * 60)

# Create output directory
output_dir = Path('disparity_diagnosis')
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

# Wait and capture
print("\n3. Capturing frames...")
time.sleep(2)
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()
camera_reader.stop()

# Resize
process_resolution = (640, 360)
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

# Rectify
print("\n4. Rectifying images...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

h, w = left_rect.shape[:2]

# === Analysis 1: Texture Analysis ===
print("\n5. Analyzing texture (ability to match)...")

left_gray = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY) if len(left_rect.shape) == 3 else left_rect

# Calculate texture using gradient magnitude
sobelx = cv2.Sobel(left_gray, cv2.CV_64F, 1, 0, ksize=3)
sobely = cv2.Sobel(left_gray, cv2.CV_64F, 0, 1, ksize=3)
gradient_magnitude = np.sqrt(sobelx**2 + sobely**2)

# Normalize to 0-255
gradient_norm = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

# Create texture map
texture_color = cv2.applyColorMap(gradient_norm, cv2.COLORMAP_HOT)

# Threshold for "enough texture"
texture_threshold = 20
has_texture = gradient_norm > texture_threshold

texture_percent = (np.sum(has_texture) / has_texture.size) * 100

print(f"   Texture analysis:")
print(f"     {texture_percent:.1f}% of image has detectable texture")
print(f"     {100-texture_percent:.1f}% is low-texture (difficult to match)")

# Create texture visualization
texture_viz = left_rect.copy() if len(left_rect.shape) == 3 else cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR)

# Overlay red mask on low-texture areas
low_texture_mask = ~has_texture
texture_viz[low_texture_mask] = texture_viz[low_texture_mask] * 0.5 + np.array([0, 0, 128]) * 0.5

cv2.putText(texture_viz, f"Red = Low texture ({100-texture_percent:.1f}%)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
cv2.putText(texture_viz, "These areas will have NO disparity", (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

cv2.imwrite(str(output_dir / '1_texture_analysis.jpg'), texture_viz)
cv2.imwrite(str(output_dir / '1b_gradient_map.jpg'), texture_color)

# === Analysis 2: Compute Disparity ===
print("\n6. Computing disparity...")

stereo_config = config['stereo']
matcher = StereoMatcher(
    method=stereo_config['method'],
    use_wls_filter=stereo_config.get('use_wls_filter', False),
    num_disp=stereo_config['num_disparities'],
    block_size=stereo_config['block_size'],
    min_disp=stereo_config.get('min_disparity', 1),
    speckle_window_size=stereo_config.get('speckle_window_size', 100),
    speckle_range=stereo_config.get('speckle_range', 100),
    disp12_max_diff=stereo_config.get('disp12_max_diff', -1),
    uniqueness_ratio=stereo_config.get('uniqueness_ratio', 10),
    pre_filter_cap=stereo_config.get('pre_filter_cap', 1)
)

disparity, disparity_norm = matcher.compute_disparity(left_rect, right_rect)

# Analyze disparity quality
valid_disp = disparity > 0
valid_percent = (np.sum(valid_disp) / disparity.size) * 100

print(f"\n   Disparity quality:")
print(f"     {valid_percent:.1f}% pixels have valid disparity")
print(f"     {100-valid_percent:.1f}% pixels have NO disparity")

# === Analysis 3: Correlation between texture and disparity ===
print("\n7. Correlating texture with disparity success...")

# Areas with texture
has_texture_and_disp = has_texture & valid_disp
has_texture_no_disp = has_texture & ~valid_disp

# Areas without texture
no_texture_has_disp = ~has_texture & valid_disp
no_texture_no_disp = ~has_texture & ~valid_disp

pct_texture_with_disp = (np.sum(has_texture_and_disp) / np.sum(has_texture) * 100) if np.sum(has_texture) > 0 else 0
pct_no_texture_with_disp = (np.sum(no_texture_has_disp) / np.sum(~has_texture) * 100) if np.sum(~has_texture) > 0 else 0

print(f"\n   Correlation analysis:")
print(f"     Areas WITH texture:")
print(f"       {pct_texture_with_disp:.1f}% have valid disparity")
print(f"       {100-pct_texture_with_disp:.1f}% NO disparity (other issues)")
print(f"\n     Areas WITHOUT texture:")
print(f"       {pct_no_texture_with_disp:.1f}% have valid disparity (lucky)")
print(f"       {100-pct_no_texture_with_disp:.1f}% NO disparity (expected)")

# Create correlation visualization
correlation_viz = np.zeros((h, w, 3), dtype=np.uint8)

# Color coding:
# Green = Has texture AND has disparity (SUCCESS)
# Yellow = Has texture but NO disparity (Failed despite texture - other issues)
# Red = No texture and NO disparity (Expected failure)
# Blue = No texture but HAS disparity (Interpolated or lucky)

correlation_viz[has_texture_and_disp] = [0, 255, 0]      # Green
correlation_viz[has_texture_no_disp] = [0, 255, 255]     # Yellow
correlation_viz[no_texture_no_disp] = [0, 0, 255]        # Red
correlation_viz[no_texture_has_disp] = [255, 0, 0]       # Blue

# Add legend
legend_y = 30
cv2.rectangle(correlation_viz, (10, legend_y), (30, legend_y+20), (0, 255, 0), -1)
cv2.putText(correlation_viz, "Texture + Disparity (Good)", (35, legend_y+15),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

legend_y += 25
cv2.rectangle(correlation_viz, (10, legend_y), (30, legend_y+20), (0, 255, 255), -1)
cv2.putText(correlation_viz, "Texture but NO Disparity (Other issues)", (35, legend_y+15),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

legend_y += 25
cv2.rectangle(correlation_viz, (10, legend_y), (30, legend_y+20), (0, 0, 255), -1)
cv2.putText(correlation_viz, "No texture, No disparity (Expected)", (35, legend_y+15),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

cv2.imwrite(str(output_dir / '2_correlation_map.jpg'), correlation_viz)

# === Analysis 4: Create overlay comparison ===
print("\n8. Creating visual comparison...")

# Original with disparity overlay
disparity_color = cv2.applyColorMap(disparity_norm, cv2.COLORMAP_JET)
disparity_color[~valid_disp] = [0, 0, 0]  # Black for invalid

left_color = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR) if len(left_rect.shape) == 2 else left_rect
overlay = cv2.addWeighted(left_color, 0.5, disparity_color, 0.5, 0)

cv2.putText(overlay, f"Valid disparity: {valid_percent:.1f}% (colored)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.putText(overlay, f"No disparity: {100-valid_percent:.1f}% (black)", (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

cv2.imwrite(str(output_dir / '3_disparity_overlay.jpg'), overlay)

# === Create summary report ===
print("\n9. Generating summary report...")

report = np.zeros((700, 900, 3), dtype=np.uint8)
report[:] = (40, 40, 40)

y_pos = 40
cv2.putText(report, "Why Is Disparity Calculation Failing?", (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

y_pos += 60
cv2.putText(report, "Scene Analysis:", (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

y_pos += 40
cv2.putText(report, f"Texture coverage: {texture_percent:.1f}%", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

if texture_percent < 30:
    y_pos += 30
    cv2.putText(report, "CRITICAL: Very low texture (<30%)", (60, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    y_pos += 25
    cv2.putText(report, "-> White walls, uniform surfaces dominate", (60, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

y_pos += 50
cv2.putText(report, "Disparity Results:", (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

y_pos += 40
cv2.putText(report, f"Valid disparity: {valid_percent:.1f}%", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

if valid_percent < 30:
    y_pos += 30
    cv2.putText(report, "POOR: Most areas have no depth data", (60, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

y_pos += 50
cv2.putText(report, "Root Causes (in order of impact):", (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

causes = []
if texture_percent < 30:
    causes.append(("1. Low scene texture (white walls, ceiling)", (0, 0, 255)))

if pct_texture_with_disp < 70:
    causes.append(("2. Stereo rectification quality (28px offset)", (0, 165, 255)))

if valid_percent < texture_percent * 0.5:
    causes.append(("3. SGBM parameters may need tuning", (255, 165, 0)))

for i, (cause, color) in enumerate(causes):
    y_pos += 35
    cv2.putText(report, cause, (40, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

y_pos += 60
cv2.putText(report, "Solutions (in order of effectiveness):", (20, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

y_pos += 35
cv2.putText(report, "1. Add textured objects to scene", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
y_pos += 25
cv2.putText(report, "   - Posters, books, patterned items", (60, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

y_pos += 35
cv2.putText(report, "2. Test in different room (more objects)", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
y_pos += 25
cv2.putText(report, "   - Office, living room, outdoor scene", (60, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

y_pos += 35
cv2.putText(report, "3. Improve lighting (reduce shadows)", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

y_pos += 35
cv2.putText(report, "4. Accept limitation for plain walls", (40, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
y_pos += 25
cv2.putText(report, "   - Focus on detecting objects only", (60, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

cv2.imwrite(str(output_dir / '0_DIAGNOSIS_REPORT.jpg'), report)

print("\n" + "=" * 60)
print("Diagnosis Complete!")
print("=" * 60)
print(f"\nImages saved to: {output_dir.absolute()}")
print("\nKey findings:")
print(f"  - Texture coverage: {texture_percent:.1f}%")
print(f"  - Valid disparity: {valid_percent:.1f}%")
print(f"  - Textured areas with disparity: {pct_texture_with_disp:.1f}%")
print("\nFiles to check:")
print("  0_DIAGNOSIS_REPORT.jpg - Summary and recommendations")
print("  1_texture_analysis.jpg - Red areas = low texture (will fail)")
print("  1b_gradient_map.jpg - Texture strength heatmap")
print("  2_correlation_map.jpg - Texture vs Disparity correlation")
print("  3_disparity_overlay.jpg - Final disparity result")
print("=" * 60)
