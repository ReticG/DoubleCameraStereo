"""
海上场景检测系统启动脚本
"""

import sys
from pathlib import Path

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

from src.maritime_main import MaritimeStereoSystem


def main():
    """主函数"""
    print("==============================================")
    print("   海上远距离多目标检测与跟踪系统")
    print("   Maritime Long-Range Multi-Object Detection")
    print("==============================================")
    print()
    print("功能特性:")
    print("  [OK] 远距离船只检测")
    print("  [OK] 多人物同时跟踪")
    print("  [OK] 海上环境图像增强（去雾、对比度优化）")
    print("  [OK] 实时距离测量")
    print("  [OK] 碰撞预警")
    print("  [OK] 落水检测")
    print()
    print("当前模型: yolov8x.pt (超大模型-最高精度)")
    print("注意: X模型精度最高但速度较慢，如FPS过低可降低处理分辨率")
    print()
    print("按 'q' 或 ESC 退出程序")
    print("==============================================")
    print()

    try:
        # 创建并启动系统
        system = MaritimeStereoSystem(config_path="config/maritime_settings.yaml")
        system.start()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
