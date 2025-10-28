"""
双目摄像头立体视觉系统 - 启动脚本
快速启动主程序
"""

import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 导入主程序
from src.main import main

if __name__ == "__main__":
    print("=" * 70)
    print(" " * 15 + "双目摄像头立体视觉系统")
    print("=" * 70)
    print()
    print("功能:")
    print("  ✓ 实时物体检测 (YOLOv8)")
    print("  ✓ 深度测距 (双目立体视觉)")
    print("  ✓ 速度计算")
    print("  ✓ 运动方向检测")
    print()
    print("控制键:")
    print("  q 或 ESC - 退出程序")
    print()
    print("=" * 70)
    print()

    # 启动主程序
    main()
