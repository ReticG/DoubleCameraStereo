"""
测试检测器功能
验证简单检测器是否能正确检测物体
"""

import cv2
import numpy as np
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_simple_detector():
    """测试简单检测器"""
    print("=" * 60)
    print("测试简单检测器")
    print("=" * 60)

    try:
        from src.detection.simple_detector import SimpleDetector

        # 创建检测器
        detector = SimpleDetector(min_area=100, conf_threshold=0.3)

        # 创建测试图像 - 模拟移动物体
        test_image = np.zeros((360, 640, 3), dtype=np.uint8)

        # 在图像中添加一些矩形作为测试物体
        cv2.rectangle(test_image, (100, 100), (200, 200), (255, 255, 255), -1)
        cv2.rectangle(test_image, (300, 150), (400, 250), (200, 200, 200), -1)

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
        cv2.imshow("测试检测器", result_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        return len(detections) > 0

    except Exception as e:
        print(f"测试失败: {e}")
        return False

def test_with_real_camera():
    """使用真实摄像头测试检测器"""
    print("\n" + "=" * 60)
    print("使用真实摄像头测试检测器")
    print("=" * 60)

    try:
        from src.detection.simple_detector import SimpleDetector

        # 创建检测器
        detector = SimpleDetector(min_area=500, conf_threshold=0.5)

        # 打开摄像头
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("无法打开摄像头")
            return False

        print("摄像头已打开，按 'q' 退出")

        while True:
            ret, frame = cap.read()
            if not ret:
                print("无法读取摄像头帧")
                break

            # 调整分辨率以提高性能
            small_frame = cv2.resize(frame, (640, 360))

            # 进行检测
            detections = detector.detect(small_frame)

            # 绘制检测结果
            result_frame = detector.draw_detections(small_frame, detections)

            # 显示检测数量
            cv2.putText(result_frame, f"Detections: {len(detections)}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            # 显示图像
            cv2.imshow("摄像头检测测试", result_frame)

            # 按 'q' 退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()
        return True

    except Exception as e:
        print(f"摄像头测试失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 20 + "检测器功能测试")
    print("=" * 70)

    # 测试简单检测器
    success1 = test_simple_detector()

    # 测试真实摄像头（可选）
    success2 = test_with_real_camera()

    print("\n" + "=" * 70)
    print("测试结果:")
    print(f"  简单检测器测试: {'成功' if success1 else '失败'}")
    print(f"  摄像头测试: {'成功' if success2 else '失败'}")
    print("=" * 70)