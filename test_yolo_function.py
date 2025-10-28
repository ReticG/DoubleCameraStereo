"""
测试YOLO检测器是否正常工作
"""

import cv2
import numpy as np
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_yolo_detector():
    """测试YOLO检测器"""
    print("=" * 60)
    print("测试YOLOv8检测器")
    print("=" * 60)

    try:
        from src.detection.yolov8_detector import YOLOv8Detector

        # 创建检测器
        detector = YOLOv8Detector(conf_threshold=0.3)

        # 创建测试图像 - 模拟真实场景
        test_image = np.zeros((360, 640, 3), dtype=np.uint8)

        # 在图像中添加一些物体
        cv2.rectangle(test_image, (100, 100), (200, 200), (255, 255, 255), -1)  # 白色矩形
        cv2.rectangle(test_image, (300, 150), (400, 250), (200, 200, 200), -1)  # 灰色矩形
        cv2.circle(test_image, (500, 100), 30, (150, 150, 150), -1)  # 灰色圆形

        # 进行检测
        detections = detector.detect(test_image)

        print(f"检测到 {len(detections)} 个物体")
        for i, det in enumerate(detections):
            print(f"  物体 {i+1}:")
            print(f"    类别: {det['class_name']}")
            print(f"    置信度: {det['confidence']:.2f}")
            print(f"    边界框: {det['bbox']}")
            print(f"    中心点: {det['center']}")

        # 绘制检测结果
        result_image = detector.draw_detections(test_image, detections)

        # 显示图像
        cv2.imshow("YOLOv8检测测试", result_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        return len(detections) > 0

    except Exception as e:
        print(f"测试失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 20 + "YOLOv8检测器功能测试")
    print("=" * 70)

    # 测试YOLO检测器
    success = test_yolo_detector()

    print("\n" + "=" * 70)
    print("测试结果:")
    print(f"  YOLOv8检测器测试: {'成功' if success else '失败'}")
    print("=" * 70)