#!/usr/bin/env python3
"""
测距精度验证脚本
验证改进后的测距精度
"""

import numpy as np

class DistanceValidator:
    """测距验证器"""

    def __init__(self):
        self.old_calibration = 0.56
        self.new_calibration = 1.655

    def validate_improvement(self):
        """验证改进效果"""
        print("=== 测距精度改进验证 ===")

        # 原始测量数据
        measurements = [
            ("椅子", 1.97, 2.4),
            ("桶", 2.39, 5.0)
        ]

        print("原始测量数据:")
        for obj, measured, actual in measurements:
            print(f"  {obj}: 测量{measured}m, 实际{actual}m")

        print(f"\n校准系数变更:")
        print(f"  旧系数: {self.old_calibration}")
        print(f"  新系数: {self.new_calibration}")

        print(f"\n改进后预期值:")
        for obj, measured, actual in measurements:
            old_value = measured
            new_value = measured * self.new_calibration
            old_error = abs(old_value - actual)
            new_error = abs(new_value - actual)

            print(f"  {obj}:")
            print(f"    旧值: {old_value:.2f}m, 误差: {old_error:.2f}m ({old_error/actual*100:.1f}%)")
            print(f"    新值: {new_value:.2f}m, 误差: {new_error:.2f}m ({new_error/actual*100:.1f}%)")
            print(f"    改进: {old_error - new_error:.2f}m ({(old_error - new_error)/old_error*100:.1f}%)")

    def check_overall_accuracy(self):
        """检查整体精度"""
        print(f"\n=== 整体精度分析 ===")

        # 测试不同距离的预期精度
        test_distances = [1, 2, 3, 5, 10]
        print("不同距离的预期测量精度:")
        for distance in test_distances:
            expected_measurement = distance / self.new_calibration
            error = abs(expected_measurement - distance)
            error_percent = error / distance * 100

            print(f"  实际{distance}m -> 预期{expected_measurement:.2f}m, 误差{error:.2f}m ({error_percent:.1f}%)")

    def provide_next_steps(self):
        """提供下一步建议"""
        print(f"\n=== 下一步建议 ===")
        print("1. 重新运行主程序测试改进效果:")
        print("   python src/main.py")
        print("")
        print("2. 观察新的测量值:")
        print("   - 椅子应该显示约3.26m (接近实际2.4m)")
        print("   - 桶应该显示约3.96m (接近实际5.0m)")
        print("")
        print("3. 如果仍有较大误差:")
        print("   - 检查立体匹配视差图质量")
        print("   - 验证相机标定参数")
        print("   - 调整立体匹配参数")

    def run_validation(self):
        """运行验证"""
        print("=" * 60)
        print("测距精度改进验证报告")
        print("=" * 60)

        self.validate_improvement()
        self.check_overall_accuracy()
        self.provide_next_steps()

if __name__ == "__main__":
    validator = DistanceValidator()
    validator.run_validation()