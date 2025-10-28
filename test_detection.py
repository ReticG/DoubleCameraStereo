"""
检测测试脚本 - 查看原始YOLO检测结果
用于调试为什么没有检测到物体
"""

import cv2
import sys
from pathlib import Path

current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

from src.camera.rtsp_reader import RTSPCameraReader
from src.detection.yolov8_detector import YOLOv8Detector
import yaml


def test_detection():
    """测试检测功能"""
    # 加载配置
    with open("config/maritime_settings.yaml", 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # 初始化摄像头
    camera_config = config['camera']
    camera = RTSPCameraReader(
        camera_config['left']['rtsp_url'],
        camera_config['right']['rtsp_url'],
        buffer_size=1
    )

    if not camera.start():
        print("摄像头启动失败")
        return

    print("=" * 60)
    print("检测测试模式 - 显示所有YOLO检测结果")
    print("=" * 60)
    print()
    print("测试配置:")
    print(f"  模型: yolov8x.pt")
    print(f"  当前阈值: 0.12")
    print()
    print("测试步骤:")
    print("  1. 超低阈值 (0.05) - 检测所有可能的物体")
    print("  2. 不限制类别 - 检测所有80类物体")
    print("  3. 显示原始图像（不预处理）")
    print()
    print("按 'q' 退出, 按 's' 保存当前帧")
    print("=" * 60)
    print()

    # 创建检测器 - 使用超低阈值
    detector = YOLOv8Detector(
        model_path='yolov8x.pt',
        conf_threshold=0.05,  # 超低阈值
        iou_threshold=0.45,
        classes=None  # 检测所有类别，不限制
    )

    frame_count = 0

    while True:
        left_frame, right_frame = camera.get_frames()

        if left_frame is None:
            continue

        frame_count += 1

        # 调整到处理分辨率
        left_resized = cv2.resize(left_frame, (1280, 720))

        # 执行检测
        detections = detector.detect(left_resized)

        # 打印检测结果
        if len(detections) > 0:
            print(f"\n[帧 {frame_count}] 检测到 {len(detections)} 个物体:")
            for det in detections:
                print(f"  - {det['class_name']}: {det['confidence']:.3f} at {det['bbox']}")
        elif frame_count % 30 == 0:
            print(f"[帧 {frame_count}] 未检测到物体")

        # 绘制检测结果
        result_image = detector.draw_detections(left_resized, detections)

        # 显示信息
        info_text = f"Detections: {len(detections)} | Threshold: 0.05 | Frame: {frame_count}"
        cv2.putText(result_image, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # 如果有检测结果，显示类别统计
        if len(detections) > 0:
            class_counts = {}
            for det in detections:
                class_name = det['class_name']
                class_counts[class_name] = class_counts.get(class_name, 0) + 1

            y_offset = 60
            for class_name, count in class_counts.items():
                text = f"{class_name}: {count}"
                cv2.putText(result_image, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                y_offset += 30

        # 显示
        cv2.imshow("Detection Test - All Objects (Threshold 0.05)", result_image)

        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:
            break
        elif key == ord('s'):
            filename = f"test_frame_{frame_count}.jpg"
            cv2.imwrite(filename, result_image)
            print(f"\n保存帧到: {filename}")

    camera.stop()
    cv2.destroyAllWindows()

    print("\n测试结束")
    print("=" * 60)
    print("分析建议:")
    print("  - 如果检测到很多物体: 提高阈值到0.2-0.3")
    print("  - 如果检测到少量物体: 当前阈值0.12合适")
    print("  - 如果完全没检测到: 检查摄像头画面是否清晰")
    print("  - 如果只检测到person/boat: 说明类别过滤正常")
    print("=" * 60)


if __name__ == "__main__":
    test_detection()
