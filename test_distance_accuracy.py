#!/usr/bin/env python3
"""
测距精度验证和改进脚本
用于分析和优化双目立体视觉系统的测距精度
"""

import numpy as np
import cv2
import yaml
from pathlib import Path

class DistanceAccuracyAnalyzer:
    """测距精度分析器"""

    def __init__(self):
        self.config_path = "config/settings.yaml"
        self.calibration_path = "data/calibration/stereo_calibration.yaml"
        self.load_parameters()

    def load_parameters(self):
        """加载配置和标定参数"""
        # 加载配置
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # 加载标定参数
        with open(self.calibration_path, 'r', encoding='utf-8') as f:
            self.calibration = yaml.safe_load(f)

        # 获取实际标定参数
        self.focal_length = self.calibration['focal_length']
        self.baseline = self.calibration['baseline']
        self.depth_calibration_factor = 0.56  # 当前使用的校准系数

        print("=== 当前系统参数 ===")
        print(f"焦距: {self.focal_length:.2f} 像素")
        print(f"基线距离: {self.baseline:.4f} 米")
        print(f"深度校准系数: {self.depth_calibration_factor}")

    def analyze_depth_calculation(self):
        """分析深度计算精度"""
        print("\n=== 深度计算精度分析 ===")

        # 不同距离的视差需求
        distances = [1, 2, 3, 5, 10, 15, 20]
        print("不同距离对应的理论视差:")
        for distance in distances:
            disparity = (self.focal_length * self.baseline) / distance
            print(f"  {distance:2d}米 -> {disparity:6.2f} 像素")

        # 视差分辨率分析
        print("\n视差分辨率分析:")
        for distance in [1, 5, 10]:
            disparity_needed = (self.focal_length * self.baseline) / distance
            depth_resolution = distance**2 / (self.focal_length * self.baseline)
            print(f"  {distance:2d}米: 需要视差 {disparity_needed:6.2f} 像素, 深度分辨率 {depth_resolution:.4f} 米/像素")

    def analyze_calibration_factor(self):
        """分析校准系数的影响"""
        print("\n=== 校准系数影响分析 ===")

        test_disparities = [5, 10, 20, 50, 100]
        print("不同校准系数下的深度值比较:")
        print("视差 | 无校准 | 当前校准(0.56) | 建议校准(1.0)")
        print("-" * 50)

        for disp in test_disparities:
            depth_raw = (self.focal_length * self.baseline) / disp
            depth_current = depth_raw * self.depth_calibration_factor
            depth_suggested = depth_raw * 1.0  # 建议不使用额外校准
            print(f"{disp:4d} | {depth_raw:6.1f}m | {depth_current:6.1f}m | {depth_suggested:6.1f}m")

    def optimize_stereo_parameters(self):
        """优化立体匹配参数"""
        print("\n=== 立体匹配参数优化建议 ===")

        current_params = self.config['stereo']
        print("当前参数:")
        for key, value in current_params.items():
            print(f"  {key}: {value}")

        # 建议参数
        suggested_params = {
            'method': 'SGBM',
            'min_disparity': 0,
            'num_disparities': 128,  # 增加视差范围
            'block_size': 7,         # 增加块大小
            'speckle_window_size': 200,
            'speckle_range': 32
        }

        print("\n建议参数:")
        for key, value in suggested_params.items():
            print(f"  {key}: {value}")

        # 分析视差范围影响
        max_distance_64 = (self.focal_length * self.baseline) / 1  # 最小视差1像素
        max_distance_128 = (self.focal_length * self.baseline) / 1
        print(f"\n视差范围影响:")
        print(f"  64像素视差范围: 最大可测距离约 {max_distance_64:.1f}米")
        print(f"  128像素视差范围: 最大可测距离约 {max_distance_128:.1f}米")

    def test_actual_measurements(self):
        """实际测量测试"""
        print("\n=== 实际测量测试建议 ===")

        print("建议进行以下实际测量来验证精度:")
        print("1. 在已知距离(如1米、2米、5米)放置物体")
        print("2. 记录系统测量的距离值")
        print("3. 计算实际误差并调整校准系数")

        print("\n测量表格:")
        print("实际距离 | 测量距离 | 误差 | 建议校准系数")
        print("-" * 50)

        # 模拟示例
        test_cases = [
            (1.0, 1.8, 0.8, 0.56),
            (2.0, 3.6, 1.6, 0.56),
            (5.0, 8.9, 3.9, 0.56)
        ]

        for actual, measured, error, factor in test_cases:
            print(f"{actual:5.1f}m | {measured:6.1f}m | {error:4.1f}m | {factor:6.2f}")

    def run_complete_analysis(self):
        """运行完整分析"""
        print("=" * 60)
        print("双目立体视觉测距精度分析报告")
        print("=" * 60)

        self.load_parameters()
        self.analyze_depth_calculation()
        self.analyze_calibration_factor()
        self.optimize_stereo_parameters()
        self.test_actual_measurements()

        print("\n" + "=" * 60)
        print("主要发现和建议:")
        print("=" * 60)
        print("1. 当前深度校准系数0.56可能过度校正")
        print("2. 建议先使用校准系数1.0进行测试")
        print("3. 增加视差范围到128像素以提高远距离测量能力")
        print("4. 进行实际距离测量来精确确定校准系数")
        print("5. 检查立体匹配算法是否正确处理16位定点数")

if __name__ == "__main__":
    analyzer = DistanceAccuracyAnalyzer()
    analyzer.run_complete_analysis()