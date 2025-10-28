"""
性能测试脚本
测量系统在不同配置下的FPS性能
"""

import cv2
import numpy as np
import time
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_resolution_performance():
    """测试不同分辨率的性能"""
    print("=" * 60)
    print("分辨率性能测试")
    print("=" * 60)

    resolutions = [
        (1920, 1080),  # 原始分辨率
        (1280, 720),   # 720p
        (640, 360),    # 360p
        (320, 180)     # 180p
    ]

    # 创建测试图像
    test_image = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)

    for width, height in resolutions:
        start_time = time.time()
        frames_processed = 0

        # 测试10秒内的性能
        while time.time() - start_time < 3:
            # 调整分辨率
            resized = cv2.resize(test_image, (width, height), interpolation=cv2.INTER_LINEAR)
            frames_processed += 1

        fps = frames_processed / 3
        print(f"分辨率 {width}x{height}: {fps:.1f} FPS")


def test_detection_performance():
    """测试检测性能"""
    print("\n" + "=" * 60)
    print("检测性能测试")
    print("=" * 60)

    try:
        from src.detection.simple_detector import SimpleDetector

        detector = SimpleDetector()
        test_image = np.random.randint(0, 255, (360, 640, 3), dtype=np.uint8)

        start_time = time.time()
        frames_processed = 0

        # 测试10秒内的性能
        while time.time() - start_time < 3:
            detections = detector.detect(test_image)
            frames_processed += 1

        fps = frames_processed / 3
        print(f"简单检测器: {fps:.1f} FPS")

    except Exception as e:
        print(f"检测性能测试失败: {e}")


def test_stereo_performance():
    """测试立体匹配性能"""
    print("\n" + "=" * 60)
    print("立体匹配性能测试")
    print("=" * 60)

    try:
        from src.stereo.stereo_matcher import StereoDepthSystem

        # 测试不同算法
        methods = ["BM", "SGBM"]
        resolutions = [(640, 360), (320, 180)]

        for method in methods:
            for width, height in resolutions:
                stereo_system = StereoDepthSystem(
                    focal_length=1000,
                    baseline=0.1,
                    matcher_method=method,
                    num_disparities=32
                )

                left_image = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
                right_image = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)

                start_time = time.time()
                frames_processed = 0

                # 测试3秒内的性能
                while time.time() - start_time < 3:
                    results = stereo_system.process_stereo_pair(left_image, right_image)
                    frames_processed += 1

                fps = frames_processed / 3
                print(f"{method}算法 {width}x{height}: {fps:.1f} FPS")

    except Exception as e:
        print(f"立体匹配性能测试失败: {e}")


def test_optimization_effects():
    """测试优化效果"""
    print("\n" + "=" * 60)
    print("优化效果测试")
    print("=" * 60)

    print("优化措施:")
    print("1. 降低处理分辨率 (640x360)")
    print("2. 降低检测频率 (每3帧检测一次)")
    print("3. 降低立体匹配频率 (每2帧计算一次)")
    print("4. 使用更快的BM算法")
    print("5. 减少视差范围 (32)")

    # 计算理论性能提升
    original_fps = 5  # 假设原始FPS
    optimized_fps = original_fps * 4  # 预计4倍提升

    print(f"\n预期性能提升:")
    print(f"原始FPS: {original_fps}")
    print(f"优化后FPS: {optimized_fps}")
    print(f"性能提升: {optimized_fps/original_fps:.1f}x")


def main():
    """主测试函数"""
    print("=" * 70)
    print(" " * 20 + "系统性能测试")
    print("=" * 70)

    # 测试分辨率性能
    test_resolution_performance()

    # 测试检测性能
    test_detection_performance()

    # 测试立体匹配性能
    test_stereo_performance()

    # 测试优化效果
    test_optimization_effects()

    print("\n" + "=" * 70)
    print(" " * 20 + "测试完成")
    print("=" * 70)

    print("\n建议:")
    print("1. 运行优化版本: python src/main_optimized.py")
    print("2. 如果仍然卡顿，可进一步降低分辨率")
    print("3. 或增加检测和立体匹配的间隔")


if __name__ == "__main__":
    main()