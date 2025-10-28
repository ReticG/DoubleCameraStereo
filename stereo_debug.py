#!/usr/bin/env python3
"""
立体匹配深度调试脚本
用于深入调试立体匹配和深度计算问题
"""

import numpy as np

class StereoDebugger:
    """立体匹配调试器"""

    def __init__(self):
        self.focal_length = 1173.74
        self.baseline = 0.853108

    def analyze_fundamental_issue(self):
        """分析根本问题"""
        print("=== 根本问题分析 ===")

        # 根据你的测量数据
        chair_measured = 1.97  # 椅子测量值
        bottle_measured = 2.39  # 桶测量值

        chair_actual = 2.4  # 椅子实际距离
        bottle_actual = 5.0  # 桶实际距离

        print(f"椅子: 测量{chair_measured}m, 实际{chair_actual}m")
        print(f"桶: 测量{bottle_measured}m, 实际{bottle_actual}m")

        # 计算测量误差
        chair_error = abs(chair_measured - chair_actual)
        bottle_error = abs(bottle_measured - bottle_actual)

        print(f"\n测量误差:")
        print(f"椅子: {chair_error:.2f}m ({chair_error/chair_actual*100:.1f}%)")
        print(f"桶: {bottle_error:.2f}m ({bottle_error/bottle_actual*100:.1f}%)")

        # 分析问题模式
        print(f"\n问题模式分析:")
        if chair_measured < chair_actual and bottle_measured < bottle_actual:
            print("✅ 两个物体都测量偏近")
        else:
            print("❌ 测量模式不一致")

        # 计算系统性的偏移
        chair_ratio = chair_actual / chair_measured
        bottle_ratio = bottle_actual / bottle_measured

        print(f"\n系统性偏移分析:")
        print(f"椅子偏移系数: {chair_ratio:.3f}")
        print(f"桶偏移系数: {bottle_ratio:.3f}")

        if abs(chair_ratio - bottle_ratio) < 0.5:
            print("✅ 偏移相对一致，可以使用统一校准系数")
            avg_ratio = (chair_ratio + bottle_ratio) / 2
            print(f"建议校准系数: {avg_ratio:.3f}")
        else:
            print("❌ 偏移差异很大，可能存在其他问题")

    def check_stereo_parameters(self):
        """检查立体匹配参数"""
        print("\n=== 立体匹配参数检查 ===")

        # 当前配置参数
        num_disparities = 128
        min_disparity = 0

        print(f"视差范围: {min_disparity} - {min_disparity + num_disparities} 像素")

        # 计算可测量的最小和最大距离
        max_disparity = num_disparities
        min_distance = (self.focal_length * self.baseline) / max_disparity

        min_disparity_measurable = 1  # 最小可测量视差
        max_distance = (self.focal_length * self.baseline) / min_disparity_measurable

        print(f"可测量距离范围: {min_distance:.2f}m - {max_distance:.1f}m")

        # 检查椅子距离是否在范围内
        if chair_actual >= min_distance and chair_actual <= max_distance:
            print(f"✅ 椅子距离{chair_actual}m在测量范围内")
        else:
            print(f"❌ 椅子距离{chair_actual}m超出测量范围")

        # 检查桶距离是否在范围内
        if bottle_actual >= min_distance and bottle_actual <= max_distance:
            print(f"✅ 桶距离{bottle_actual}m在测量范围内")
        else:
            print(f"❌ 桶距离{bottle_actual}m超出测量范围")

    def suggest_immediate_fix(self):
        """建议立即修复方案"""
        print("\n=== 立即修复方案 ===")

        # 计算新的校准系数
        chair_ratio = 2.4 / 1.97
        bottle_ratio = 5.0 / 2.39
        new_calibration = (chair_ratio + bottle_ratio) / 2

        print(f"当前校准系数: 0.56")
        print(f"建议新校准系数: {new_calibration:.3f}")

        print(f"\n修改方法:")
        print("在 src/main.py 第54行修改:")
        print(f"self.depth_calibration_factor = {new_calibration:.3f}  # 根据实际测量调整")

        print(f"\n预期改进效果:")
        print("椅子: 1.97m -> {:.2f}m".format(1.97 * new_calibration))
        print("桶: 2.39m -> {:.2f}m".format(2.39 * new_calibration))

    def run_complete_debug(self):
        """运行完整调试"""
        print("=" * 60)
        print("立体匹配深度调试报告")
        print("=" * 60)

        self.analyze_fundamental_issue()
        self.check_stereo_parameters()
        self.suggest_immediate_fix()

if __name__ == "__main__":
    debugger = StereoDebugger()
    debugger.run_complete_debug()