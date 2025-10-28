"""
极简YOLO测试
"""

import torch
from ultralytics import YOLO
import numpy as np

print("开始测试YOLO...")

# 方法：修补ultralytics的torch_safe_load函数
from ultralytics.nn import tasks

# 保存原始函数
original_torch_safe_load = tasks.torch_safe_load

def patched_torch_safe_load(file):
    """
    修补的torch_safe_load函数，使用weights_only=False
    """
    try:
        # 首先尝试使用weights_only=True
        return torch.load(file, map_location='cpu', weights_only=True), file
    except Exception:
        # 如果失败，使用weights_only=False
        print("[INFO] 使用weights_only=False加载YOLO模型")
        return torch.load(file, map_location='cpu', weights_only=False), file

# 应用补丁
tasks.torch_safe_load = patched_torch_safe_load

try:
    print("加载YOLO模型...")
    model = YOLO('yolov8n.pt')
    print("YOLO模型加载成功!")

    # 创建简单的测试图像
    test_image = np.random.randint(0, 255, (360, 640, 3), dtype=np.uint8)
    print("进行推理...")

    results = model(test_image, verbose=False)
    print(f"推理完成! 检测到 {len(results[0].boxes) if results[0].boxes else 0} 个物体")

    # 恢复原始函数
    tasks.torch_safe_load = original_torch_safe_load
    print("测试成功!")

except Exception as e:
    print(f"测试失败: {e}")
    # 恢复原始函数
    tasks.torch_safe_load = original_torch_safe_load