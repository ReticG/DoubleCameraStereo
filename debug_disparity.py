#!/usr/bin/env python3
"""
视差计算调试脚本
用于验证立体匹配和深度计算的正确性
"""

import numpy as np

class DisparityDebugger:
    """视差调试器"""

    def __init__(self):
        self.focal_length = 1173.74
        self.baseline = 0.853108
        self.current_calibration = 0.56

    def analyze_measurement_data(self):
        """分析测量数据"""
        print("=== 实际测量数据分析 ===")

        # 实际测量数据
        measurements = [
            ("椅子", 1.97, 2.4),  # (物体, 测量值, 实际值)
            ("桶", 2.39, 5.0)
        ]

        for obj, measured, actual in measurements:
            print(f"\n{obj}:")
            print(f"  测量值: {measured}m")
            print(f"  实际值: {actual}m")

            # 反推原始深度
            raw_depth = measured / self.current_calibration
            print(f"  原始深度: {raw_depth:.2f}m")

            # 计算理论视差
            theoretical_disparity = (self.focal_length * self.baseline) / actual
            print(f"  理论视差: {theoretical_disparity:.2f} 像素")

            # 反推实际视差
            actual_disparity = (self.focal_length * self.baseline) / raw_depth
            print(f"  反推视差: {actual_disparity:.2f} 像素")

            # 计算16位定点数表示
            disparity_16bit = actual_disparity * 16.0
            print(f"  16位定点数: {disparity_16bit:.1f}")

    def check_disparity_consistency(self):
        """检查视差一致性"""
        print("\n=== 视差一致性检查 ===")

        # 根据立体视觉原理，距离越远视差应该越小
        distances = [1, 2, 3, 5, 10]
        print("理论视差 vs 距离关系:")
        for distance in distances:
            disparity = (self.focal_length * self.baseline) / distance
            print(f"  {distance}m -> {disparity:.2f} 像素")

        # 检查当前测量数据的视差关系
        print("\n当前测量数据的视差关系:")
        chair_disparity = (self.focal_length * self.baseline) / (1.97 / self.current_calibration)
        bottle_disparity = (self.focal_length * self.baseline) / (2.39 / self.current_calibration)

        print(f"椅子视差: {chair_disparity:.2f} 像素")
        print(f"桶视差: {bottle_disparity:.2f} 像素")
        print(f"椅子/桶视差比: {chair_disparity/bottle_disparity:.2f}")
        print(f"椅子/桶距离比: {2.4/5.0:.2f}")

        # 检查是否符合物理规律
        if chair_disparity > bottle_disparity:
            print("✅ 符合物理规律: 距离近的物体视差更大")
        else:
            print("❌ 不符合物理规律: 距离远的物体视差更大")

    def suggest_calibration_fix(self):
        """建议校准修复"""
        print("\n=== 校准修复建议 ===")

        # 计算正确的校准系数
        chair_calib = 2.4 / 1.97
        bottle_calib = 5.0 / 2.39

        print(f"椅子校准系数: {chair_calib:.3f}")
        print(f"桶校准系数: {bottle_calib:.3f}")

        # 如果两个系数差异很大，说明有其他问题
        if abs(chair_calib - bottle_calib) > 0.5:
            print("⚠️ 警告: 两个物体的校准系数差异很大")
            print("   可能的原因:")
            print("   1. 立体匹配算法问题")
            print("   2. 视差图质量差")
            print("   3. 物体检测位置不准确")
            print("   4. 相机标定问题")

        # 建议的校准系数
        suggested_calib = (chair_calib + bottle_calib) / 2
        print(f"\n建议平均校准系数: {suggested_calib:.3f}")

        # 计算使用新系数的预期值
        print("\n使用新系数的预期测量值:")
        for actual in [1, 2, 3, 5, 10]:
            expected = actual / suggested_calib
            print(f"  实际{actual}m -> 预期{expected:.2f}m")

    def run_complete_analysis(self):
        """运行完整分析"""
        print("=" * 60)
        print("视差计算调试分析")
        print("=" * 60)

        self.analyze_measurement_data()
        self.check_disparity_consistency()
        self.suggest_calibration_fix()

if __name__ == "__main__":
    debugger = DisparityDebugger()
    debugger.run_complete_analysis()