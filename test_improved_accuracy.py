#!/usr/bin/env python3
"""
测距精度验证脚本
用于测试改进后的测距精度
"""

import cv2
import numpy as np
import yaml
import time
from pathlib import Path

class DistanceAccuracyTester:
    """测距精度测试器"""

    def __init__(self):
        self.config_path = "config/settings.yaml"
        self.calibration_path = "data/calibration/stereo_calibration.yaml"
        self.load_parameters()

    def load_parameters(self):
        """加载参数"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        with open(self.calibration_path, 'r', encoding='utf-8') as f:
            self.calibration = yaml.safe_load(f)

        self.focal_length = self.calibration['focal_length']
        self.baseline = self.calibration['baseline']

    def test_depth_calculation_accuracy(self):
        """测试深度计算精度"""
        print("=== 深度计算精度测试 ===")

        # 测试不同校准系数
        calibration_factors = [0.56, 0.8, 1.0, 1.2]
        test_disparities = [5, 10, 20, 50, 100]

        print("不同校准系数下的深度值:")
        print("视差 | " + " | ".join([f"系数{factor}" for factor in calibration_factors]))
        print("-" * 60)

        for disp in test_disparities:
            depth_raw = (self.focal_length * self.baseline) / disp
            depths = [depth_raw * factor for factor in calibration_factors]
            depth_str = " | ".join([f"{d:6.1f}m" for d in depths])
            print(f"{disp:4d} | {depth_str}")

    def analyze_stereo_parameters(self):
        """分析立体匹配参数"""
        print("\n=== 立体匹配参数分析 ===")

        stereo_config = self.config['stereo']
        print("当前立体匹配参数:")
        for key, value in stereo_config.items():
            print(f"  {key}: {value}")

        # 分析视差范围
        max_disparity = stereo_config['num_disparities']
        min_measurable_disparity = 1  # 最小可测量视差
        max_measurable_distance = (self.focal_length * self.baseline) / min_measurable_disparity

        print(f"\n视差范围分析:")
        print(f"  最大视差范围: {max_disparity} 像素")
        print(f"  最小可测量视差: {min_measurable_disparity} 像素")
        print(f"  理论最大可测距离: {max_measurable_distance:.1f} 米")

        # 分析不同距离的视差需求
        print(f"\n不同距离的视差需求:")
        distances = [1, 2, 5, 10, 20]
        for distance in distances:
            disparity_needed = (self.focal_length * self.baseline) / distance
            print(f"  {distance:2d}米 -> {disparity_needed:6.1f} 像素")

    def create_calibration_test_plan(self):
        """创建校准测试计划"""
        print("\n=== 校准测试计划 ===")
        print("建议进行以下实际测量来精确校准:")
        print("")
        print("1. 准备阶段:")
        print("   - 在已知距离放置标记物（如1米、2米、5米）")
        print("   - 确保标记物在双目视野内清晰可见")
        print("   - 记录实际距离和系统测量距离")
        print("")
        print("2. 测量表格:")
        print("实际距离 | 测量距离 | 误差 | 建议校准系数")
        print("-" * 50)

        # 示例数据
        example_data = [
            (1.0, "记录", "计算", "实际/测量"),
            (2.0, "记录", "计算", "实际/测量"),
            (5.0, "记录", "计算", "实际/测量")
        ]

        for actual, measured, error, factor in example_data:
            print(f"{actual:5.1f}m | {measured:>6} | {error:>4} | {factor:>10}")

        print("")
        print("3. 校准系数计算:")
        print("   校准系数 = 实际距离 / 测量距离")
        print("   取多个测量点的平均值作为最终校准系数")

    def run_complete_test(self):
        """运行完整测试"""
        print("=" * 60)
        print("测距精度改进测试报告")
        print("=" * 60)

        self.load_parameters()
        self.test_depth_calculation_accuracy()
        self.analyze_stereo_parameters()
        self.create_calibration_test_plan()

        print("\n" + "=" * 60)
        print("改进建议总结:")
        print("=" * 60)
        print("1. 深度校准系数: 建议从0.56调整为1.0进行测试")
        print("2. 立体匹配参数: 已优化为128像素视差范围")
        print("3. 标定参数: 已更新为实际标定值")
        print("4. 下一步: 进行实际距离测量来精确校准")

if __name__ == "__main__":
    tester = DistanceAccuracyTester()
    tester.run_complete_test()