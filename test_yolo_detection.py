"""
专门测试YOLO检测器是否正常工作
"""

import cv2
import numpy as np
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_yolo_detection():
    """测试YOLO检测器功能"""
    print("=" * 60)
    print("测试YOLOv8检测器 - 详细诊断")
    print("=" * 60)

    try:
        from src.detection.yolov8_detector import YOLOv8Detector

        # 创建检测器
        print("初始化YOLOv8检测器...")
        detector = YOLOv8Detector(conf_threshold=0.3)
        print("[SUCCESS] YOLOv8检测器初始化成功")

        # 创建测试图像 - 模拟真实场景
        print("创建测试图像...")
        test_image = np.zeros((360, 640, 3), dtype=np.uint8)

        # 在图像中添加一些物体
        cv2.rectangle(test_image, (100, 100), (200, 200), (255, 255, 255), -1)  # 白色矩形
        cv2.rectangle(test_image, (300, 150), (400, 250), (200, 200, 200), -1)  # 灰色矩形
        cv2.circle(test_image, (500, 100), 30, (150, 150, 150), -1)  # 灰色圆形

        print(f"测试图像尺寸: {test_image.shape}")

        # 进行检测
        print("进行YOLO检测...")
        detections = detector.detect(test_image)

        print(f"检测到 {len(detections)} 个物体")

        if len(detections) > 0:
            for i, det in enumerate(detections):
                print(f"  物体 {i+1}:")
                print(f"    类别ID: {det['class_id']}")
                print(f"    类别名称: {det['class_name']}")
                print(f"    置信度: {det['confidence']:.4f}")
                print(f"    边界框: {det['bbox']}")
                print(f"    中心点: {det['center']}")
        else:
            print("[WARNING] 没有检测到任何物体")
            print("可能原因:")
            print("  - 测试图像中没有YOLO可识别的物体")
            print("  - 置信度阈值设置过高")
            print("  - YOLO模型加载有问题")

        # 绘制检测结果
        print("绘制检测结果...")
        result_image = detector.draw_detections(test_image, detections)

        # 显示图像
        cv2.imshow("YOLOv8检测测试", result_image)
        print("按任意键关闭窗口...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        return len(detections) > 0

    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_yolo_with_real_image():
    """使用真实图像测试YOLO"""
    print("\n" + "=" * 60)
    print("使用真实图像测试YOLOv8")
    print("=" * 60)

    try:
        from src.detection.yolov8_detector import YOLOv8Detector

        # 创建检测器
        detector = YOLOv8Detector(conf_threshold=0.25)  # 降低阈值

        # 创建一个更复杂的测试图像
        test_image = np.random.randint(50, 200, (360, 640, 3), dtype=np.uint8)

        # 添加一些明显的物体
        cv2.rectangle(test_image, (50, 50), (150, 150), (255, 0, 0), -1)  # 红色矩形
        cv2.rectangle(test_image, (250, 100), (350, 200), (0, 255, 0), -1)  # 绿色矩形
        cv2.rectangle(test_image, (450, 150), (550, 250), (0, 0, 255), -1)  # 蓝色矩形

        # 添加一些文字
        cv2.putText(test_image, "TEST", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # 进行检测
        detections = detector.detect(test_image)

        print(f"检测到 {len(detections)} 个物体")

        if len(detections) > 0:
            for i, det in enumerate(detections):
                print(f"  物体 {i+1}: {det['class_name']} ({det['confidence']:.4f})")
        else:
            print("[WARNING] 没有检测到任何物体")

        # 绘制检测结果
        result_image = detector.draw_detections(test_image, detections)

        # 显示图像
        cv2.imshow("YOLOv8真实图像测试", result_image)
        print("按任意键关闭窗口...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        return len(detections) > 0

    except Exception as e:
        print(f"[ERROR] 真实图像测试失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 20 + "YOLOv8检测器详细诊断")
    print("=" * 70)

    # 测试1: 基础检测
    print("\n1. 基础检测测试:")
    success1 = test_yolo_detection()

    # 测试2: 真实图像检测
    print("\n2. 真实图像检测测试:")
    success2 = test_yolo_with_real_image()

    print("\n" + "=" * 70)
    print("测试结果:")
    print(f"  基础检测测试: {'[SUCCESS] 成功' if success1 else '[FAILED] 失败'}")
    print(f"  真实图像测试: {'[SUCCESS] 成功' if success2 else '[FAILED] 失败'}")

    if not success1 and not success2:
        print("\n⚠️ 诊断建议:")
        print("  - 检查YOLO模型文件是否存在")
        print("  - 降低置信度阈值")
        print("  - 检查PyTorch兼容性问题")
        print("  - 尝试使用更复杂的测试图像")

    print("=" * 70)