#!/usr/bin/env python3
"""
双目测距精度综合诊断脚本
分析测距不准确的所有可能原因并提供解决方案
"""

import numpy as np
import yaml
from pathlib import Path

class DistanceDiagnostics:
    """测距诊断器"""

    def __init__(self):
        # 从配置文件加载参数
        self.load_config()

        # 实际测量数据
        self.measurements = [
            ("椅子", 1.97, 2.4),  # (名称, 测量值m, 实际值m)
            ("桶", 2.39, 5.0)
        ]

    def load_config(self):
        """加载配置参数"""
        try:
            with open('config/settings.yaml', 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            with open('data/calibration/stereo_calibration.yaml', 'r', encoding='utf-8') as f:
                calib = yaml.safe_load(f)

            self.focal_length = calib['focal_length']
            self.baseline = calib['baseline']
            self.current_calibration = 1.655  # 从main.py读取
            self.stereo_params = config['stereo']

        except Exception as e:
            print(f"配置加载失败: {e}")
            # 使用默认值
            self.focal_length = 1173.74
            self.baseline = 0.853108
            self.current_calibration = 1.655
            self.stereo_params = {
                'num_disparities': 128,
                'block_size': 7
            }

    def print_section(self, title):
        """打印分节标题"""
        print("\n" + "=" * 70)
        print(f"  {title}")
        print("=" * 70)

    def diagnose_measurement_errors(self):
        """诊断测量误差模式"""
        self.print_section("1. 测量误差分析")

        print("\n实际测量数据:")
        print(f"{'物体':<10} {'测量值':<10} {'实际值':<10} {'误差':<10} {'误差率':<10}")
        print("-" * 60)

        errors = []
        error_rates = []

        for name, measured, actual in self.measurements:
            error = actual - measured
            error_rate = (error / actual) * 100
            errors.append(error)
            error_rates.append(error_rate)

            print(f"{name:<10} {measured:<10.2f} {actual:<10.2f} {error:<10.2f} {error_rate:<10.1f}%")

        # 分析误差模式
        print("\n误差模式诊断:")
        if all(e > 0 for e in errors):
            print("[OK] 所有物体都测量偏近（系统性偏差）")
            print("  -> 原因：深度校准系数可能不正确")
        else:
            print("[!] 测量误差方向不一致")
            print("  -> 可能原因：视差计算质量问题或检测位置不准")

        # 检查误差是否线性
        avg_error_rate = np.mean(error_rates)
        std_error_rate = np.std(error_rates)

        print(f"\n误差率统计:")
        print(f"  平均误差率: {avg_error_rate:.1f}%")
        print(f"  误差率标准差: {std_error_rate:.1f}%")

        if std_error_rate < 10:
            print("[OK] 误差相对一致，可以用单一校准系数修正")
        else:
            print("[!] 误差差异较大，说明存在非线性问题")
            print("  可能的原因:")
            print("  1. 视差图质量随距离衰减")
            print("  2. 立体匹配参数不适合不同距离")
            print("  3. 相机标定在不同深度范围内精度不一致")

    def analyze_disparity_calculation(self):
        """分析视差计算"""
        self.print_section("2. 视差计算分析")

        print("\n理论视差 vs 实际需求:")
        print(f"{'物体':<10} {'实际距离':<12} {'理论视差':<12} {'视差(16位)':<15}")
        print("-" * 60)

        for name, measured, actual in self.measurements:
            theoretical_disparity = (self.focal_length * self.baseline) / actual
            disparity_16bit = theoretical_disparity * 16.0

            print(f"{name:<10} {actual:<12.2f}m {theoretical_disparity:<12.2f}px {disparity_16bit:<15.1f}")

        # 反推当前系统实际使用的视差
        print("\n当前系统反推的视差:")
        print(f"{'物体':<10} {'测量值':<12} {'推算原始深度':<15} {'推算视差':<12}")
        print("-" * 60)

        disparities = []
        for name, measured, actual in self.measurements:
            # 当前系统: 原始深度 × 校准系数 = 显示深度
            # 所以: 原始深度 = 显示深度 / 校准系数
            raw_depth = measured / self.current_calibration
            current_disparity = (self.focal_length * self.baseline) / raw_depth
            disparities.append(current_disparity)

            print(f"{name:<10} {measured:<12.2f}m {raw_depth:<15.2f}m {current_disparity:<12.2f}px")

        # 检查视差合理性
        print("\n视差合理性检查:")
        chair_disp, bottle_disp = disparities[0], disparities[1]
        chair_actual, bottle_actual = self.measurements[0][2], self.measurements[1][2]

        # 根据立体视觉原理：距离远的物体视差应该小
        if chair_disp > bottle_disp and chair_actual < bottle_actual:
            print("[OK] 视差与距离关系正确：近物体视差大，远物体视差小")
        else:
            print("[!] 视差与距离关系异常！")
            print(f"  椅子 {chair_actual}m 视差: {chair_disp:.2f}px")
            print(f"  桶 {bottle_actual}m 视差: {bottle_disp:.2f}px")

        # 检查视差是否在合理范围内
        max_disparity = self.stereo_params.get('num_disparities', 128)
        print(f"\n视差范围检查 (最大视差: {max_disparity}px):")
        for i, (name, _, actual) in enumerate(self.measurements):
            theoretical_disp = (self.focal_length * self.baseline) / actual
            if theoretical_disp <= max_disparity:
                print(f"[OK] {name}: {theoretical_disp:.2f}px (在范围内)")
            else:
                print(f"[!] {name}: {theoretical_disp:.2f}px (超出范围！)")

    def check_calibration_factor(self):
        """检查校准系数"""
        self.print_section("3. 校准系数诊断")

        print(f"\n当前校准系数: {self.current_calibration}")
        print("\n计算所需校准系数:")
        print(f"{'物体':<10} {'计算公式':<30} {'所需系数':<12}")
        print("-" * 60)

        required_factors = []
        for name, measured, actual in self.measurements:
            # 需要的系数 = 实际值 / 测量值
            required_factor = actual / measured
            required_factors.append(required_factor)

            print(f"{name:<10} {actual:.2f} / {measured:.2f} = {required_factor:<12.3f}")

        avg_factor = np.mean(required_factors)
        std_factor = np.std(required_factors)

        print(f"\n统计结果:")
        print(f"  平均所需系数: {avg_factor:.3f}")
        print(f"  标准差: {std_factor:.3f}")

        # 判断是否需要调整
        diff = abs(self.current_calibration - avg_factor)
        print(f"\n当前系数 vs 所需系数:")
        print(f"  当前: {self.current_calibration:.3f}")
        print(f"  所需: {avg_factor:.3f}")
        print(f"  差异: {diff:.3f}")

        if diff > 0.1:
            print(f"\n[WARNING] 建议更新校准系数！")
            print(f"   将 src/main.py 第55行的 depth_calibration_factor 改为 {avg_factor:.3f}")
        else:
            print("\n[OK] 校准系数基本正确")

        # 预测使用新系数的效果
        print("\n使用新系数的预期效果:")
        print(f"{'物体':<10} {'当前测量':<12} {'新系数测量':<12} {'实际值':<12} {'新误差':<12}")
        print("-" * 70)

        for name, measured, actual in self.measurements:
            new_measurement = measured * avg_factor / self.current_calibration
            new_error = actual - new_measurement

            print(f"{name:<10} {measured:<12.2f}m {new_measurement:<12.2f}m {actual:<12.2f}m {new_error:<12.2f}m")

    def check_stereo_matching_params(self):
        """检查立体匹配参数"""
        self.print_section("4. 立体匹配参数检查")

        print("\n当前SGBM参数:")
        for key, value in self.stereo_params.items():
            print(f"  {key}: {value}")

        # 计算可测量距离范围
        num_disp = self.stereo_params.get('num_disparities', 128)
        block_size = self.stereo_params.get('block_size', 7)

        min_measurable_dist = (self.focal_length * self.baseline) / num_disp
        max_measurable_dist = (self.focal_length * self.baseline) / 1.0  # 最小视差1px

        print(f"\n可测量距离范围:")
        print(f"  最小: {min_measurable_dist:.2f}m (视差={num_disp}px)")
        print(f"  最大: {max_measurable_dist:.1f}m (视差=1px)")

        # 检查测量距离是否在范围内
        print("\n测量距离范围检查:")
        for name, _, actual in self.measurements:
            in_range = min_measurable_dist <= actual <= max_measurable_dist
            status = "[OK]" if in_range else "[!]"
            print(f"  {status} {name}: {actual}m")

        # 参数优化建议
        print("\n参数优化建议:")

        # 检查块大小
        if block_size < 9:
            print(f"  - block_size当前为{block_size}，建议增加到9或11以提高匹配稳定性")
        else:
            print(f"  [OK] block_size={block_size} 较为合适")

        # 检查视差范围
        max_actual_dist = max(m[2] for m in self.measurements)
        required_disp = (self.focal_length * self.baseline) / max_actual_dist

        if required_disp > num_disp * 0.8:
            print(f"  [WARNING] 最远物体需要视差{required_disp:.1f}px，接近上限{num_disp}px")
            print(f"     考虑增加num_disparities到{int((required_disp * 1.5) // 16 * 16)}")
        else:
            print(f"  [OK] num_disparities={num_disp} 足够")

    def analyze_depth_formula(self):
        """分析深度计算公式的实现"""
        self.print_section("5. 深度计算公式验证")

        print("\n理论公式: Depth = (Focal_Length × Baseline) / Disparity")
        print(f"参数值: Depth = ({self.focal_length:.2f} × {self.baseline:.4f}) / Disparity")
        print(f"       Depth = {self.focal_length * self.baseline:.2f} / Disparity")

        print("\n完整计算流程验证:")
        print("步骤1: SGBM计算视差图 (16位定点数)")
        print("步骤2: 读取视差值并除以16转换为浮点")
        print("步骤3: 使用公式计算原始深度")
        print("步骤4: 乘以校准系数得到最终深度")

        # 验证示例
        print("\n示例验证 (假设视差为50px):")
        test_disparity_16bit = 50 * 16
        test_disparity = test_disparity_16bit / 16.0
        raw_depth = (self.focal_length * self.baseline) / test_disparity
        final_depth = raw_depth * self.current_calibration

        print(f"  16位视差值: {test_disparity_16bit}")
        print(f"  浮点视差: {test_disparity}px")
        print(f"  原始深度: {raw_depth:.2f}m")
        print(f"  校准后深度: {final_depth:.2f}m")

    def identify_root_causes(self):
        """识别根本原因"""
        self.print_section("6. 根本原因分析")

        # 计算所需校准系数
        required_factors = [actual / measured for _, measured, actual in self.measurements]
        avg_factor = np.mean(required_factors)
        std_factor = np.std(required_factors)

        problems = []

        # 检查1: 校准系数是否正确
        if abs(self.current_calibration - avg_factor) > 0.1:
            problems.append({
                'severity': 'HIGH',
                'issue': '校准系数不准确',
                'detail': f'当前{self.current_calibration:.3f}，应为{avg_factor:.3f}',
                'solution': f'修改 src/main.py:55 的 depth_calibration_factor = {avg_factor:.3f}'
            })

        # 检查2: 误差是否线性
        if std_factor > 0.3:
            problems.append({
                'severity': 'MEDIUM',
                'issue': '误差不线性，存在距离相关的偏差',
                'detail': f'不同物体的校准系数差异达到{std_factor:.3f}',
                'solution': '需要检查视差图质量或考虑非线性校准模型'
            })

        # 检查3: 视差是否合理
        disparities = []
        for _, measured, _ in self.measurements:
            raw_depth = measured / self.current_calibration
            disp = (self.focal_length * self.baseline) / raw_depth
            disparities.append(disp)

        if any(d < 1 or d > self.stereo_params.get('num_disparities', 128) for d in disparities):
            problems.append({
                'severity': 'HIGH',
                'issue': '视差超出有效范围',
                'detail': f'计算的视差为{disparities}',
                'solution': '检查立体匹配参数或相机标定'
            })

        # 输出问题列表
        if problems:
            print("\n发现的问题:")
            for i, prob in enumerate(problems, 1):
                print(f"\n问题 {i} [{prob['severity']}]:")
                print(f"  问题: {prob['issue']}")
                print(f"  详情: {prob['detail']}")
                print(f"  解决方案: {prob['solution']}")
        else:
            print("\n[OK] 未发现明显问题，系统配置基本合理")

    def provide_action_plan(self):
        """提供行动计划"""
        self.print_section("7. 改进行动计划")

        # 计算所需校准系数
        required_factors = [actual / measured for _, measured, actual in self.measurements]
        avg_factor = np.mean(required_factors)

        print("\n立即可执行的改进步骤:")
        print("\n步骤1: 更新校准系数 [优先级: 高]")
        print(f"  文件: src/main.py")
        print(f"  行号: 第55行")
        print(f"  修改前: self.depth_calibration_factor = {self.current_calibration}")
        print(f"  修改后: self.depth_calibration_factor = {avg_factor:.3f}")

        print("\n步骤2: 验证改进效果 [优先级: 高]")
        print("  运行系统并测量已知距离的物体")
        print("  记录新的测量值并计算误差")

        print("\n步骤3: 检查视差图质量 [优先级: 中]")
        print("  在config/settings.yaml中设置:")
        print("    display:")
        print("      show_disparity: true")
        print("  观察视差图是否有大量噪点或空洞")

        print("\n步骤4: 优化SGBM参数（如果视差图质量差）[优先级: 中]")
        print("  在config/settings.yaml中调整:")
        print("    stereo:")
        print("      block_size: 9  # 增加匹配窗口")
        print("      speckle_window_size: 200")
        print("      speckle_range: 32")

        print("\n步骤5: 长期改进 [优先级: 低]")
        print("  - 收集更多不同距离的测量数据")
        print("  - 建立校准数据库")
        print("  - 考虑实现自适应校准")

    def run_full_diagnostics(self):
        """运行完整诊断"""
        print("=" * 70)
        print(" " * 20 + "双目测距精度诊断报告")
        print("=" * 70)
        print(f"\n系统参数:")
        print(f"  焦距: {self.focal_length:.2f} 像素")
        print(f"  基线: {self.baseline:.4f} 米")
        print(f"  当前校准系数: {self.current_calibration}")

        # 运行所有诊断
        self.diagnose_measurement_errors()
        self.analyze_disparity_calculation()
        self.check_calibration_factor()
        self.check_stereo_matching_params()
        self.analyze_depth_formula()
        self.identify_root_causes()
        self.provide_action_plan()

        print("\n" + "=" * 70)
        print(" " * 25 + "诊断完成")
        print("=" * 70)

if __name__ == "__main__":
    diagnostics = DistanceDiagnostics()
    diagnostics.run_full_diagnostics()
