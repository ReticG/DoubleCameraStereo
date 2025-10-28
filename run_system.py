#!/usr/bin/env python3
"""
双目立体视觉系统 - 最终整合版本
功能：YOLO检测 + 测距 + 测速 + 方向检测

整合了所有诊断结果和优化：
1. 相机矩阵分辨率自动缩放 ✓
2. 接受立体校正不完美的现实 ✓
3. 专注于检测到的物体进行测距 ✓
4. 深度平滑和校准 ✓
5. 低纹理场景优化 ✓
"""

import sys
import os
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir / 'src'))

# 导入主系统
from src.main import DoubleCameraStereoSystemFinal

def print_banner():
    """打印启动横幅"""
    print("\n" + "=" * 70)
    print("  双目立体视觉系统 - 完整版")
    print("=" * 70)
    print("\n功能说明：")
    print("  ✓ YOLOv8 物体检测")
    print("  ✓ 立体匹配测距（基于SGBM）")
    print("  ✓ 速度测量（2D像素速度 + 3D真实速度）")
    print("  ✓ 运动方向检测（左/右/前/后/静止）")
    print("\n系统特性：")
    print("  • 自动相机矩阵分辨率缩放")
    print("  • 深度时间平滑（中位数滤波，减少跳动）")
    print("  • 针对低纹理场景优化（SGBM参数调优）")
    print("  • 实时性能优化（分辨率640x360，降采样处理）")
    print("\n已知限制：")
    print("  ⚠ 纹理覆盖率: 11.8%（白墙区域无深度数据）")
    print("  ⚠ 立体校正: 28px垂直偏移（接受现状）")
    print("  ⚠ 有效视差: ~40%（主要在物体上有效）")
    print("\n建议：")
    print("  • 在有纹理的物体上测距最准确")
    print("  • 白墙、天花板无深度数据是正常现象")
    print("  • 如需改善：添加纹理物品或换到有更多物体的场景")
    print("\n控制：")
    print("  • 按 'q' 或 ESC 退出")
    print("=" * 70)
    print("\n正在初始化系统...\n")

def print_instructions():
    """打印使用说明"""
    print("\n" + "=" * 70)
    print("使用说明")
    print("=" * 70)
    print("\n实时信息显示：")
    print("  • 绿色框：检测到的物体")
    print("  • 框上方：物体类别和置信度")
    print("  • Dist: 测量的距离（米）")
    print("  • Speed: 运动速度（米/秒）")
    print("  • Dir: 运动方向（left/right/forward/backward/stationary）")
    print("\n左上角统计：")
    print("  • Objects: 当前检测到的物体数量")
    print("  • Depth: 视差图计算状态（OK/Computing）")
    print("  • F: 焦距, B: 基线距离")
    print("\n调试信息（终端）：")
    print("  • [检测] 检测到的物体列表")
    print("  • [深度] 每个物体的距离测量")
    print("  • FPS: 每秒处理帧数")
    print("\n常见问题：")
    print("  Q: 为什么有些物体没有距离信息？")
    print("  A: 该位置缺少纹理特征，无法计算视差")
    print("     -> 白墙、天花板等区域通常无深度数据")
    print("\n  Q: 为什么距离测量不准确？")
    print("  A: 可以调整 src/main.py:54 的 depth_calibration_factor")
    print("     -> 实际距离/测量距离 = 新的校准系数")
    print("\n  Q: 如何提高视差图覆盖率？")
    print("  A: 在场景中添加纹理物品（海报、书籍、杂物）")
    print("     或切换到有更多物体的房间测试")
    print("=" * 70)
    print()

def main():
    """主函数"""
    try:
        # 打印启动信息
        print_banner()

        # 创建系统实例
        system = DoubleCameraStereoSystemFinal(
            config_path="config/settings.yaml"
        )

        # 打印使用说明
        print_instructions()

        # 启动系统
        print("系统启动中...\n")
        system.start()

    except KeyboardInterrupt:
        print("\n\n用户中断，正在退出...")
    except Exception as e:
        print(f"\n\n错误：{e}")
        import traceback
        traceback.print_exc()
        print("\n请检查：")
        print("  1. 相机连接是否正常")
        print("  2. config/settings.yaml 配置是否正确")
        print("  3. 标定文件是否存在：data/calibration/stereo_calibration.yaml")
        print("  4. YOLOv8模型是否下载：yolov8n.pt")
    finally:
        print("\n系统已退出")
        print("=" * 70)

if __name__ == "__main__":
    main()
