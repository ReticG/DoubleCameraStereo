"""
海上场景调试模式启动脚本
使用超低阈值和禁用图像预处理来排查检测问题
"""

import sys
from pathlib import Path

current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

from src.maritime_main import MaritimeStereoSystem


def main():
    """主函数"""
    print("=" * 60)
    print("   海上检测系统 - 调试模式")
    print("   Debug Mode: Low Threshold + No Preprocessing")
    print("=" * 60)
    print()
    print("调试配置:")
    print("  [调试] 置信度阈值: 0.05 (超低，检测所有可能物体)")
    print("  [调试] 检测类别: 全部80类 (不限制)")
    print("  [调试] 图像预处理: 禁用 (原始图像)")
    print()
    print("目的:")
    print("  - 查看YOLO能检测到什么物体")
    print("  - 排除图像预处理的影响")
    print("  - 找到合适的阈值设置")
    print()
    print("按 'q' 或 ESC 退出程序")
    print("=" * 60)
    print()

    try:
        # 使用调试配置启动
        system = MaritimeStereoSystem(config_path="config/maritime_settings_debug.yaml")
        system.start()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
