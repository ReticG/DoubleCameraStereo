"""
主程序初始化测试
验证所有模块能否正确加载和初始化（不启动GUI）
"""

import sys
import io
from pathlib import Path

# 设置UTF-8编码输出
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_imports():
    """测试所有模块导入"""
    print("\n1. 测试模块导入...")

    try:
        # 添加路径
        project_root = Path(__file__).parent
        src_dir = project_root / 'src'
        sys.path.insert(0, str(project_root))
        sys.path.insert(0, str(src_dir))

        # 导入核心库
        import cv2
        import numpy as np
        import yaml
        print("   [SUCCESS] 核心库导入成功")

        # 导入自定义模块
        from camera.rtsp_reader import RTSPCameraReader
        from camera.calibration import CameraCalibration
        from detection.yolov8_detector import YOLOv8Detector
        from stereo.stereo_matcher import StereoDepthSystem
        from analysis.speed_calculator import SpeedCalculator
        from analysis.direction_detector import DirectionDetector
        print("   [SUCCESS] 所有自定义模块导入成功")

        return True
    except Exception as e:
        print(f"   [ERROR] 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_system_initialization():
    """测试系统初始化"""
    print("\n2. 测试系统初始化...")

    try:
        # 添加路径
        project_root = Path(__file__).parent
        src_dir = project_root / 'src'
        sys.path.insert(0, str(project_root))
        sys.path.insert(0, str(src_dir))

        # 导入主程序
        from main import DoubleCameraStereoSystem

        # 创建系统实例（不启动）
        system = DoubleCameraStereoSystem()
        print("   [SUCCESS] 系统实例创建成功")

        # 检查配置加载
        if system.config:
            print("   [SUCCESS] 配置文件加载成功")
            print(f"      - 摄像头配置: {'camera' in system.config}")
            print(f"      - 检测配置: {'detection' in system.config}")
            print(f"      - 立体配置: {'stereo' in system.config}")
        else:
            print("   [WARNING]  配置文件未加载")

        return True
    except Exception as e:
        print(f"   [ERROR] 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_module_initialization():
    """测试各模块能否单独初始化"""
    print("\n3. 测试各模块初始化...")

    try:
        import yaml
        from pathlib import Path

        # 添加路径
        project_root = Path(__file__).parent
        src_dir = project_root / 'src'
        sys.path.insert(0, str(project_root))
        sys.path.insert(0, str(src_dir))

        # 加载配置
        config_path = project_root / 'config' / 'settings.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 测试标定加载
        from camera.calibration import CameraCalibration
        calib_file = config['calibration']['file_path']
        calibration = CameraCalibration()
        calibration.load_from_matlab(calib_file)
        print("   [SUCCESS] 标定模块初始化成功")
        if calibration.baseline and calibration.focal_length:
            print(f"      - 基线距离: {calibration.baseline:.4f} m")
            print(f"      - 焦距: {calibration.focal_length:.2f} pixels")

        # 测试YOLOv8检测器
        from detection.yolov8_detector import YOLOv8Detector
        detector = YOLOv8Detector(
            model_path=config['detection']['model_path'],
            confidence_threshold=config['detection']['confidence_threshold']
        )
        print("   [SUCCESS] YOLOv8检测器初始化成功")

        # 测试立体匹配系统
        from stereo.stereo_matcher import StereoDepthSystem
        stereo_system = StereoDepthSystem(
            calibration=calibration,
            stereo_config=config['stereo']
        )
        print("   [SUCCESS] 立体匹配系统初始化成功")

        # 测试速度计算器
        from analysis.speed_calculator import SpeedCalculator
        speed_calc = SpeedCalculator(
            fps=config['speed']['fps'],
            max_history=config['speed']['max_history']
        )
        print("   [SUCCESS] 速度计算器初始化成功")

        # 测试方向检测器
        from analysis.direction_detector import DirectionDetector
        direction_detector = DirectionDetector(
            min_points=config['direction']['min_points']
        )
        print("   [SUCCESS] 方向检测器初始化成功")

        return True
    except Exception as e:
        print(f"   [ERROR] 模块初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("=" * 70)
    print(" " * 20 + "主程序初始化测试")
    print("=" * 70)

    results = {}

    # 测试导入
    results['模块导入'] = test_imports()

    # 测试系统初始化
    results['系统初始化'] = test_system_initialization()

    # 测试模块初始化
    results['模块初始化'] = test_module_initialization()

    print("\n" + "=" * 70)
    print(" " * 25 + "测试结果")
    print("=" * 70)

    for name, status in results.items():
        symbol = "[SUCCESS]" if status else "[ERROR]"
        print(f"{symbol} {name}")

    all_passed = all(results.values())

    print("\n" + "=" * 70)
    if all_passed:
        print("[SUCCESS] 所有测试通过！主程序已就绪")
        print("\n运行主程序:")
        print("  python src/main.py")
        print("\n注意:")
        print("  - 主程序会打开GUI窗口显示实时视频")
        print("  - 按 'q' 或 'ESC' 退出程序")
        print("  - 检测结果会实时显示在视频上")
    else:
        print("[ERROR] 存在问题需要解决")
        print("\n请查看上述错误信息")

    print("=" * 70)

    return 0 if all_passed else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
