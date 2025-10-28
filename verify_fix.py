#!/usr/bin/env python3
"""
验证测距修复效果
检查配置是否正确应用，并计算新的测量范围
"""

import yaml
import numpy as np
from pathlib import Path

class FixVerification:
    """修复验证器"""

    def __init__(self):
        self.config_path = "config/settings.yaml"
        self.calibration_path = "data/calibration/stereo_calibration.yaml"
        self.load_config()

    def load_config(self):
        """加载配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            with open(self.calibration_path, 'r', encoding='utf-8') as f:
                self.calibration = yaml.safe_load(f)

            self.focal_length = self.calibration['focal_length']
            self.baseline = self.calibration['baseline']
            self.stereo_params = self.config['stereo']
        except Exception as e:
            print(f"配置加载失败: {e}")
            return False
        return True

    def print_header(self, title):
        """打印标题"""
        print("\n" + "=" * 70)
        print(f"  {title}")
        print("=" * 70)

    def verify_configuration(self):
        """验证配置修复"""
        self.print_header("配置验证")

        print("\n当前系统参数:")
        print(f"  焦距: {self.focal_length:.2f} 像素")
        print(f"  基线: {self.baseline:.4f} 米")

        # 检查视差范围
        num_disp = self.stereo_params.get('num_disparities', 0)
        block_size = self.stereo_params.get('block_size', 0)

        print(f"\n立体匹配参数:")
        print(f"  方法: {self.stereo_params.get('method', 'N/A')}")
        print(f"  视差范围: {num_disp} 像素")
        print(f"  块大小: {block_size} 像素")

        # 验证修复
        issues = []

        if num_disp < 512:
            issues.append(f"[WARNING] 视差范围 {num_disp} 仍然较小，建议至少512")
        else:
            print(f"\n[OK] 视差范围已修正为 {num_disp}")

        if block_size < 9:
            issues.append(f"[WARNING] 块大小 {block_size} 较小，建议至少9")
        else:
            print(f"[OK] 块大小已优化为 {block_size}")

        if issues:
            print("\n发现问题:")
            for issue in issues:
                print(f"  {issue}")
            return False
        else:
            print("\n[SUCCESS] 配置验证通过！")
            return True

    def calculate_measurement_range(self):
        """计算新的测量范围"""
        self.print_header("测量范围计算")

        num_disp = self.stereo_params.get('num_disparities', 128)
        constant = self.focal_length * self.baseline

        min_distance = constant / num_disp
        max_distance = constant / 1.0

        print(f"\n理论测量范围:")
        print(f"  最小距离: {min_distance:.2f} 米 (视差 = {num_disp} 像素)")
        print(f"  最大距离: {max_distance:.1f} 米 (视差 = 1 像素)")

        # 检查常见测量距离
        print(f"\n常见距离对应的视差:")
        test_distances = [1, 2, 3, 5, 10, 20]
        for dist in test_distances:
            required_disp = constant / dist
            in_range = required_disp <= num_disp

            status = "[OK]" if in_range else "[OUT]"
            print(f"  {status} {dist:3d}m -> 需要视差 {required_disp:6.1f} 像素")

        return min_distance, max_distance

    def predict_measurement_improvement(self):
        """预测测量改进效果"""
        self.print_header("预期改进效果")

        # 原始测量数据
        measurements = [
            ("椅子", 1.97, 2.4),
            ("桶", 2.39, 5.0)
        ]

        print("\n修复前的测量（视差96，校准1.655）:")
        print(f"{'物体':<10} {'实际距离':<12} {'测量值':<12} {'误差':<12}")
        print("-" * 50)

        for name, measured_old, actual in measurements:
            error_old = actual - measured_old
            print(f"{name:<10} {actual:<12.2f}m {measured_old:<12.2f}m {error_old:<12.2f}m")

        # 预测新测量（假设视差修正后基本准确）
        print("\n修复后的预期（视差512，校准1.0）:")
        print(f"{'物体':<10} {'实际距离':<12} {'预期测量':<12} {'预期误差':<12}")
        print("-" * 50)

        num_disp = self.stereo_params.get('num_disparities', 512)
        constant = self.focal_length * self.baseline

        for name, _, actual in measurements:
            # 理论视差
            theoretical_disp = constant / actual

            if theoretical_disp <= num_disp:
                # 在范围内，预期测量会接近实际值
                # 考虑约5-10%的系统误差
                predicted_error_percent = 0.08
                predicted_measured = actual * (1 - predicted_error_percent)
                predicted_error = actual - predicted_measured

                print(f"{name:<10} {actual:<12.2f}m {predicted_measured:<12.2f}m {predicted_error:<12.2f}m")
            else:
                print(f"{name:<10} {actual:<12.2f}m {'超出范围':<12} {'N/A':<12}")

        print("\n说明:")
        print("  - 预期测量值基于理想情况，实际可能有5-10%的系统误差")
        print("  - 如果实际测量仍有偏差，需要重新计算校准系数")
        print("  - 建议公式: 新校准系数 = 实际距离 / 测量距离")

    def provide_next_steps(self):
        """提供后续步骤"""
        self.print_header("后续测试步骤")

        print("\n1. 运行系统测试:")
        print("   python src/main.py")

        print("\n2. 测量已知距离的物体:")
        print("   - 记录椅子(2.4m)的新测量值: _____ m")
        print("   - 记录桶(5.0m)的新测量值: _____ m")

        print("\n3. 如果仍有误差，计算新的校准系数:")
        print("   椅子校准系数 = 2.4 / 测量值")
        print("   桶校准系数 = 5.0 / 测量值")
        print("   平均校准系数 = (椅子系数 + 桶系数) / 2")

        print("\n4. 更新校准系数（如需要）:")
        print("   编辑 src/main.py 第56行:")
        print("   self.depth_calibration_factor = <新计算的系数>")

        print("\n5. 性能优化（如果帧率太低）:")
        print("   - 选项A: 减小视差范围到384（测量范围: 2.6m+）")
        print("   - 选项B: 增加stereo_interval到3或5")
        print("   - 选项C: 使用BM算法（速度快但质量较差）")

    def run_verification(self):
        """运行完整验证"""
        print("=" * 70)
        print(" " * 20 + "测距修复验证报告")
        print("=" * 70)

        if not self.load_config():
            print("\n[ERROR] 配置加载失败！")
            return

        config_ok = self.verify_configuration()
        self.calculate_measurement_range()
        self.predict_measurement_improvement()
        self.provide_next_steps()

        print("\n" + "=" * 70)
        if config_ok:
            print(" " * 15 + "[SUCCESS] 修复验证完成")
        else:
            print(" " * 15 + "[WARNING] 发现配置问题，请检查")
        print("=" * 70)

if __name__ == "__main__":
    verifier = FixVerification()
    verifier.run_verification()
