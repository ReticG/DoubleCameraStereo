#!/usr/bin/env python3
"""
诊断立体校正质量 - 可视化极线对齐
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
print("立体校正质量诊断")
print("=" * 60)

# 创建输出目录
output_dir = Path('rectification_diagnosis')
output_dir.mkdir(exist_ok=True)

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
print("\n2. 加载标定参数...")
calibration = CameraCalibration()
if not calibration.load_from_matlab('data/calibration/stereo_calibration.yaml'):
    print("❌ 标定加载失败！")
    exit(1)

print(f"✓ 旋转矩阵R:")
print(calibration.R)

# 计算倾斜角度
import math
tilt_y = math.atan2(calibration.R[1, 2], calibration.R[1, 1])
tilt_x = math.atan2(calibration.R[0, 2], calibration.R[0, 0])
print(f"\n相机倾斜:")
print(f"  X轴倾斜: {math.degrees(tilt_x):.2f}度")
print(f"  Y轴倾斜: {math.degrees(tilt_y):.2f}度")

# 等待相机稳定
print("\n3. 等待相机稳定...")
time.sleep(2)

# 采集一帧
for _ in range(10):
    left, right = camera_reader.get_frames()
    time.sleep(0.1)

left, right = camera_reader.get_frames()

# 缩放
process_resolution = (640, 360)
left_small = cv2.resize(left, process_resolution)
right_small = cv2.resize(right, process_resolution)

# 保存原始图像
cv2.imwrite(str(output_dir / '1_left_original.jpg'), left_small)
cv2.imwrite(str(output_dir / '2_right_original.jpg'), right_small)

# 立体校正
print("\n4. 应用立体校正...")
left_rect, right_rect = calibration.rectify_stereo(left_small, right_small)

cv2.imwrite(str(output_dir / '3_left_rectified.jpg'), left_rect)
cv2.imwrite(str(output_dir / '4_right_rectified.jpg'), right_rect)

# 创建极线对齐可视化
print("\n5. 生成极线对齐可视化...")
h, w = left_rect.shape[:2]

# 转换为彩色（如果是灰度）
if len(left_rect.shape) == 2:
    left_color = cv2.cvtColor(left_rect, cv2.COLOR_GRAY2BGR)
    right_color = cv2.cvtColor(right_rect, cv2.COLOR_GRAY2BGR)
else:
    left_color = left_rect.copy()
    right_color = right_rect.copy()

# 绘制水平极线
line_interval = 30
for y in range(0, h, line_interval):
    # 交替颜色便于观察
    color = (0, 255, 0) if (y // line_interval) % 2 == 0 else (255, 0, 0)
    cv2.line(left_color, (0, y), (w, y), color, 1)
    cv2.line(right_color, (0, y), (w, y), color, 1)

# 并排显示左右图像+极线
epipolar_comparison = np.hstack([left_color, right_color])
cv2.imwrite(str(output_dir / '5_epipolar_lines.jpg'), epipolar_comparison)

# 添加标注
cv2.putText(epipolar_comparison, "Left Rectified", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
cv2.putText(epipolar_comparison, "Right Rectified", (w+10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
cv2.putText(epipolar_comparison, "Epipolar lines should be HORIZONTAL", (10, h-10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

cv2.imwrite(str(output_dir / '6_epipolar_with_labels.jpg'), epipolar_comparison)

# 创建原始图像对比
print("\n6. 创建原始vs校正对比...")
if len(left_small.shape) == 2:
    left_orig_color = cv2.cvtColor(left_small, cv2.COLOR_GRAY2BGR)
else:
    left_orig_color = left_small.copy()

# 上：原始，下：校正
comparison = np.vstack([left_orig_color, left_color])
cv2.putText(comparison, "Original (may look tilted)", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
cv2.putText(comparison, "Rectified (corrected for stereo)", (10, h+30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

cv2.imwrite(str(output_dir / '7_original_vs_rectified.jpg'), comparison)

camera_reader.stop()

# 分析校正质量
print("\n" + "=" * 60)
print("诊断结果")
print("=" * 60)

print(f"\n1. 相机对齐情况:")
if abs(math.degrees(tilt_y)) < 1.0:
    print(f"   ✓ Y轴倾斜很小 ({math.degrees(tilt_y):.2f}度) - 相机对齐良好")
elif abs(math.degrees(tilt_y)) < 3.0:
    print(f"   ⚠️ Y轴倾斜中等 ({math.degrees(tilt_y):.2f}度) - 会有一些变形")
else:
    print(f"   ✗ Y轴倾斜较大 ({math.degrees(tilt_y):.2f}度) - 会有明显变形")

print(f"\n2. 查看生成的图像:")
print(f"   - 5_epipolar_lines.jpg: 极线对齐检查")
print(f"     如果极线在左右图像中对应点上水平对齐，说明校正成功")
print(f"   - 7_original_vs_rectified.jpg: 原始vs校正对比")
print(f"     校正后的图像可能看起来\"斜\"，但这是为了极线对齐")

print(f"\n3. 如何判断校正是否成功?")
print(f"   ✓ 在5_epipolar_lines.jpg中:")
print(f"     - 找到一个明显特征（如门、窗、物体边缘）")
print(f"     - 该特征在左右图像中应该在**同一条水平绿/红线**上")
print(f"     - 如果对齐，说明校正成功！")

print(f"\n4. 如果视差图质量差:")
print(f"   可能原因:")
print(f"   - 场景纹理不足（白墙、单色区域）")
print(f"   - SGBM参数不适合当前场景")
print(f"   - 光照不足")
print(f"\n   建议:")
print(f"   - 在场景中增加纹理物体（海报、书籍、杂物）")
print(f"   - 换到有更多物体的房间测试（办公室、书房）")
print(f"   - 增加光照")

print("\n" + "=" * 60)
print(f"图像已保存到: {output_dir.absolute()}")
print("=" * 60)
