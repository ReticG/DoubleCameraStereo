"""
简单测试YOLO检测器是否能检测到物体
"""

import cv2
import numpy as np
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_yolo_simple():
    """简单测试YOLO检测器"""
    print("=" * 60)
    print("简单测试YOLOv8检测器")
    print("=" * 60)

    try:
        from src.detection.yolov8_detector import YOLOv8Detector

        # 创建检测器，降低置信度阈值
        print("初始化YOLOv8检测器...")
        detector = YOLOv8Detector(conf_threshold=0.1)  # 降低阈值
        print("[SUCCESS] YOLOv8检测器初始化成功")

        # 创建简单的测试图像
        print("创建测试图像...")
        test_image = np.random.randint(0, 255, (360, 640, 3), dtype=np.uint8)

        # 在图像中添加一些明显的物体
        cv2.rectangle(test_image, (50, 50), (150, 150), (255, 0, 0), -1)  # 红色矩形
        cv2.rectangle(test_image, (250, 100), (350, 200), (0, 255, 0), -1)  # 绿色矩形
        cv2.rectangle(test_image, (450, 150), (550, 250), (0, 0, 255), -1)  # 蓝色矩形

        print(f"测试图像尺寸: {test_image.shape}")

        # 进行检测
        print("进行YOLO检测...")
        detections = detector.detect(test_image)

        print(f"检测到 {len(detections)} 个物体")

        if len(detections) > 0:
            for i, det in enumerate(detections):
                print(f"  物体 {i+1}:")
                print(f"    类别: {det['class_name']}")
                print(f"    置信度: {det['confidence']:.4f}")
                print(f"    边界框: {det['bbox']}")
                print(f"    中心点: {det['center']}")
        else:
            print("[WARNING] 没有检测到任何物体")
            print("可能原因:")
            print("  - YOLO模型可能没有正确加载")
            print("  - 测试图像中没有可识别的物体")
            print("  - 置信度阈值仍然过高")

        return len(detections) > 0

    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 20 + "YOLOv8检测器简单测试")
    print("=" * 70)

    # 测试YOLO检测器
    success = test_yolo_simple()

    print("\n" + "=" * 70)
    print("测试结果:")
    print(f"  YOLOv8检测器测试: {'[SUCCESS] 成功' if success else '[FAILED] 失败'}")
    print("=" * 70)