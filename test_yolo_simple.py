"""
简单测试YOLO检测器是否能正常工作
"""

import torch
from ultralytics import YOLO
import cv2
import numpy as np

print("=" * 60)
print("测试YOLOv8检测器")
print("=" * 60)

# 方法1: 使用torch._load绕过weights_only限制
torch.load = lambda *args, **kwargs: torch._load(*args, **kwargs)

try:
    print("尝试加载YOLOv8模型...")
    model = YOLO('yolov8n.pt')
    print("✅ YOLOv8模型加载成功!")

    # 创建测试图像
    test_image = np.random.randint(0, 255, (360, 640, 3), dtype=np.uint8)
    print("进行推理测试...")

    results = model(test_image, verbose=False)
    print(f"✅ 推理成功! 检测到 {len(results[0].boxes) if results[0].boxes else 0} 个物体")

    print("\n✅ YOLOv8检测器测试通过!")

except Exception as e:
    print(f"❌ YOLOv8检测器测试失败: {e}")
    print("\n尝试方法2: 使用环境变量...")

    # 方法2: 设置环境变量
    import os
    os.environ['TORCH_LOAD_WEIGHTS_ONLY'] = 'False'

    try:
        model = YOLO('yolov8n.pt')
        print("✅ 方法2成功! YOLOv8模型加载成功!")
    except Exception as e2:
        print(f"❌ 方法2也失败: {e2}")