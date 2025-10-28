#!/usr/bin/env python3
"""System readiness check - simple version without special characters"""

import sys
import os
from pathlib import Path
import yaml

print("=" * 70)
print("System Readiness Check")
print("=" * 70)

all_ok = True

# 1. Python version
print("\n1. Python Environment")
print(f"   Version: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
if sys.version_info >= (3, 7):
    print("   [OK] Compatible")
else:
    print("   [ERROR] Need Python 3.7+")
    all_ok = False

# 2. Required packages
print("\n2. Required Packages")
packages = ['cv2', 'numpy', 'yaml', 'ultralytics']
for pkg in packages:
    try:
        __import__(pkg)
        print(f"   [OK] {pkg}")
    except ImportError:
        print(f"   [ERROR] {pkg} not found")
        all_ok = False

# 3. Config file
print("\n3. Configuration File")
config_path = Path('config/settings.yaml')
if config_path.exists():
    print(f"   [OK] {config_path}")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
        print(f"   [OK] Config loaded successfully")
else:
    print(f"   [ERROR] {config_path} not found")
    all_ok = False

# 4. Calibration file
print("\n4. Calibration File")
calib_path = Path('data/calibration/stereo_calibration.yaml')
if calib_path.exists():
    print(f"   [OK] {calib_path}")
    with open(calib_path, 'r', encoding='utf-8') as f:
        calib = yaml.safe_load(f)
        focal = calib.get('focal_length', 0)
        baseline = calib.get('baseline', 0)
        print(f"   [INFO] Focal length: {focal:.2f} px")
        print(f"   [INFO] Baseline: {baseline:.3f} m")
else:
    print(f"   [ERROR] {calib_path} not found")
    all_ok = False

# 5. YOLO model
print("\n5. YOLO Model")
model_path = Path('yolov8n.pt')
if model_path.exists():
    size_mb = model_path.stat().st_size / (1024 * 1024)
    print(f"   [OK] {model_path} ({size_mb:.1f} MB)")
else:
    print(f"   [WARNING] Model will be downloaded on first run")

# 6. Key source files
print("\n6. Source Files")
key_files = [
    'src/main.py',
    'src/camera/calibration.py',
    'src/stereo/stereo_matcher.py',
    'src/detection/yolov8_detector.py'
]
for fpath in key_files:
    if Path(fpath).exists():
        print(f"   [OK] {fpath}")
    else:
        print(f"   [ERROR] {fpath} not found")
        all_ok = False

# Summary
print("\n" + "=" * 70)
if all_ok:
    print("SUCCESS: System is ready!")
    print("\nTo start the system:")
    print("  python run_system.py")
    print("\nOr:")
    print("  python src/main.py")
else:
    print("ERROR: System is not ready. Please fix the errors above.")
print("=" * 70)
