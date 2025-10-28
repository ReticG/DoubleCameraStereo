#!/usr/bin/env python3
"""
测试实际测距功能
即使立体校正不完美，也测试SGBM是否能产生可用的视差图和深度测量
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
print("Distance Measurement Test")
print("=" * 60)
print("\nThis test will:")
print("1. Compute disparity map with current calibration")
print("2. Calculate depth/distance for objects")
print("3. Let you click on objects to measure distance")
print("4. Compare with actual measured distance")
print("=" * 60)

# Create output directory
output_dir = Path('distance_test')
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

print(f"OK: Calibration loaded")
print(f"  Focal length: {calibration.focal_length:.2f} px")
print(f"  Baseline: {calibration.baseline:.3f} m = {calibration.baseline*1000:.1f} mm")

# Initialize stereo matcher
print("\n3. Initializing SGBM stereo matcher...")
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

# Wait for camera to stabilize
print("\n4. Waiting for camera to stabilize...")
time.sleep(2)

# Capture frames
print("\n5. Capturing frames...")
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

if left is None or right is None:
    print("ERROR: Failed to capture frames!")
    camera_reader.stop()
    exit(1)

print(f"OK: Captured frames - {left.shape}")

# Resize to processing resolution
process_resolution = (640, 360)
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

# Save original
cv2.imwrite(str(output_dir / '1_left_original.jpg'), left_small)
cv2.imwrite(str(output_dir / '2_right_original.jpg'), right_small)

# Apply rectification
print("\n6. Applying stereo rectification...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

cv2.imwrite(str(output_dir / '3_left_rectified.jpg'), left_rect)
cv2.imwrite(str(output_dir / '4_right_rectified.jpg'), right_rect)

# Compute disparity
print("\n7. Computing disparity map...")
print("   (This may take a few seconds...)")
start_time = time.time()

disparity, disparity_norm = matcher.compute_disparity(left_rect, right_rect)

compute_time = time.time() - start_time
print(f"   Disparity computed in {compute_time:.2f} seconds")

# Analyze disparity quality
total_pixels = disparity.size
valid_pixels = np.sum(disparity > 0)
valid_percent = (valid_pixels / total_pixels) * 100

print(f"\n=== Disparity Map Quality ===")
print(f"Total pixels: {total_pixels}")
print(f"Valid pixels: {valid_pixels} ({valid_percent:.1f}%)")

if valid_percent < 10:
    print(f"WARNING: Very low valid pixel percentage!")
    print(f"  Disparity map quality is poor")
    print(f"  Distance measurements may be unreliable")
elif valid_percent < 30:
    print(f"CAUTION: Low valid pixel percentage")
    print(f"  Disparity map has limited coverage")
    print(f"  Some areas may not have distance data")
else:
    print(f"OK: Reasonable valid pixel percentage")

# Save disparity visualizations
cv2.imwrite(str(output_dir / '5_disparity_grayscale.jpg'), disparity_norm)

disparity_color = cv2.applyColorMap(disparity_norm, cv2.COLORMAP_JET)
cv2.imwrite(str(output_dir / '6_disparity_color.jpg'), disparity_color)

# Calculate depth map
print("\n8. Computing depth map...")

# Calculate scaled focal length
original_width = 1920  # Calibration resolution
scale_factor = process_resolution[0] / original_width
scaled_focal = calibration.focal_length * scale_factor

print(f"   Focal length scaling:")
print(f"     Original: {calibration.focal_length:.2f} px")
print(f"     Scale factor: {scale_factor:.3f}")
print(f"     Scaled: {scaled_focal:.2f} px")

# Create depth map
depth_map = np.zeros_like(disparity, dtype=np.float32)
mask = disparity > 0

# Convert disparity to depth: depth = (focal * baseline) / disparity
# disparity is in 16ths of a pixel, so divide by 16
depth_map[mask] = (scaled_focal * calibration.baseline) / (disparity[mask] / 16.0)

# Analyze depth distribution
if np.sum(mask) > 0:
    valid_depths = depth_map[mask]
    min_depth = np.min(valid_depths)
    max_depth = np.max(valid_depths)
    mean_depth = np.mean(valid_depths)
    median_depth = np.median(valid_depths)

    print(f"\n=== Depth Statistics ===")
    print(f"Min depth: {min_depth:.2f} m")
    print(f"Max depth: {max_depth:.2f} m")
    print(f"Mean depth: {mean_depth:.2f} m")
    print(f"Median depth: {median_depth:.2f} m")

    # Create depth visualization (clip to 0-10m for better visibility)
    depth_vis = np.clip(depth_map, 0, 10)
    depth_vis_normalized = ((10 - depth_vis) / 10 * 255).astype(np.uint8)
    depth_vis_normalized[~mask] = 0

    depth_color = cv2.applyColorMap(depth_vis_normalized, cv2.COLORMAP_JET)
    depth_color[~mask] = [0, 0, 0]

    cv2.imwrite(str(output_dir / '7_depth_map_color.jpg'), depth_color)

# Create interactive measurement tool
print("\n9. Creating interactive measurement display...")

# Create display image
h, w = left_rect.shape[:2]
display_img = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR) if len(left_rect.shape) == 2 else left_rect.copy()

# Overlay semi-transparent depth map
overlay = cv2.addWeighted(display_img, 0.6, depth_color, 0.4, 0)

# Store measurements
measurements = []

def mouse_callback(event, x, y, flags, param):
    global overlay, measurements

    if event == cv2.EVENT_LBUTTONDOWN:
        # Get disparity and depth at this point
        if 0 <= x < w and 0 <= y < h:
            disp_value = disparity[y, x]

            if disp_value > 0:
                # Calculate depth
                depth = (scaled_focal * calibration.baseline) / (disp_value / 16.0)

                measurements.append({
                    'x': x,
                    'y': y,
                    'disparity': disp_value / 16.0,
                    'depth': depth
                })

                # Draw marker
                cv2.circle(overlay, (x, y), 5, (0, 255, 0), -1)
                cv2.circle(overlay, (x, y), 7, (255, 255, 255), 2)

                # Draw text
                text = f"{depth:.2f}m"
                cv2.putText(overlay, text, (x + 10, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(overlay, text, (x + 10, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

                print(f"\nMeasurement {len(measurements)}:")
                print(f"  Position: ({x}, {y})")
                print(f"  Disparity: {disp_value / 16.0:.2f} pixels")
                print(f"  Distance: {depth:.2f} m")
                print(f"  (Enter actual measured distance if you have it)")

                cv2.imshow("Distance Measurement", overlay)
            else:
                print(f"\nNo valid disparity at ({x}, {y})")

print("\nOpening interactive window...")
print("Click on objects to measure their distance")
print("Press 's' to save, 'q' to quit\n")

cv2.namedWindow("Distance Measurement")
cv2.setMouseCallback("Distance Measurement", mouse_callback)

# Add instructions to overlay
instruction_overlay = overlay.copy()
cv2.putText(instruction_overlay, "Click on objects to measure distance", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.putText(instruction_overlay, "Press 's' to save, 'q' to quit", (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

cv2.imshow("Distance Measurement", instruction_overlay)

while True:
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break
    elif key == ord('s'):
        filename = output_dir / f"measurement_result_{len(measurements)}_points.jpg"
        cv2.imwrite(str(filename), overlay)
        print(f"\nSaved: {filename}")

camera_reader.stop()
cv2.destroyAllWindows()

# Summary
print("\n" + "=" * 60)
print("Measurement Summary")
print("=" * 60)

if len(measurements) > 0:
    print(f"\nTotal measurements: {len(measurements)}")
    print(f"\nDetailed measurements:")
    for i, m in enumerate(measurements, 1):
        print(f"\n{i}. Position: ({m['x']}, {m['y']})")
        print(f"   Disparity: {m['disparity']:.2f} px")
        print(f"   Measured distance: {m['depth']:.2f} m")
        print(f"   Enter actual distance (or press Enter to skip): ", end='')

        try:
            actual_str = input()
            if actual_str.strip():
                actual_distance = float(actual_str)
                error = abs(actual_distance - m['depth'])
                error_percent = (error / actual_distance) * 100
                m['actual'] = actual_distance
                m['error'] = error
                m['error_percent'] = error_percent

                print(f"   Actual distance: {actual_distance:.2f} m")
                print(f"   Error: {error:.2f} m ({error_percent:.1f}%)")
        except:
            pass

    # Calculate average error if we have actual measurements
    errors = [m['error'] for m in measurements if 'error' in m]
    if len(errors) > 0:
        avg_error = np.mean(errors)
        max_error = np.max(errors)
        avg_error_percent = np.mean([m['error_percent'] for m in measurements if 'error_percent' in m])

        print(f"\n=== Accuracy Assessment ===")
        print(f"Average error: {avg_error:.2f} m ({avg_error_percent:.1f}%)")
        print(f"Max error: {max_error:.2f} m")

        if avg_error_percent < 5:
            print("EXCELLENT: Very accurate measurements!")
        elif avg_error_percent < 10:
            print("GOOD: Acceptable accuracy")
        elif avg_error_percent < 20:
            print("FAIR: Usable but could be better")
        else:
            print("POOR: Significant measurement errors")
            print("Consider adjusting depth_calibration_factor in src/main.py")

print("\n" + "=" * 60)
print("Test Complete!")
print("=" * 60)
print(f"\nImages saved to: {output_dir.absolute()}")
print("\nFiles:")
print("  1-2: Original left/right images")
print("  3-4: Rectified images")
print("  5-6: Disparity maps (grayscale and color)")
print("  7: Depth map (color)")
print("  measurement_result_*.jpg: Saved measurements")
print("=" * 60)
