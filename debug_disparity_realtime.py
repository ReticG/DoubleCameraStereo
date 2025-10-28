#!/usr/bin/env python3
"""
实时视差图调试工具
显示视差图并统计有效视差值
"""

import cv2
import numpy as np
import yaml
from src.camera.camera_reader import CameraReader
from src.camera.calibration import CameraCalibration
from src.stereo.stereo_matcher import StereoMatcher, DepthCalculator

class DisparityDebugger:
    """视差调试器"""

    def __init__(self):
        # 加载配置
        with open('config/settings.yaml', 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        with open('data/calibration/stereo_calibration.yaml', 'r', encoding='utf-8') as f:
            calib_data = yaml.safe_load(f)

        self.focal_length = calib_data['focal_length']
        self.baseline = calib_data['baseline']

        # 初始化相机
        camera_config = self.config['camera']
        self.camera_reader = CameraReader(
            left_url=camera_config['left']['rtsp_url'],
            right_url=camera_config['right']['rtsp_url'],
            buffer_size=camera_config.get('buffer_size', 1)
        )

        # 初始化标定
        self.calibration = CameraCalibration('data/calibration/stereo_calibration.yaml')

        # 测试不同的视差范围
        self.test_configs = [
            {'num_disp': 96, 'block_size': 9, 'name': '96px (原始)'},
            {'num_disp': 128, 'block_size': 9, 'name': '128px'},
            {'num_disp': 256, 'block_size': 9, 'name': '256px'},
            {'num_disp': 384, 'block_size': 9, 'name': '384px'},
            {'num_disp': 512, 'block_size': 9, 'name': '512px (当前)'},
        ]

        self.current_config_idx = 4  # 从512开始
        self.matcher = None
        self.depth_calculator = DepthCalculator(self.focal_length, self.baseline)

        self.create_matcher()

    def create_matcher(self):
        """创建立体匹配器"""
        config = self.test_configs[self.current_config_idx]
        print(f"\n创建匹配器: {config['name']}")
        print(f"  视差范围: {config['num_disp']}")
        print(f"  块大小: {config['block_size']}")

        self.matcher = StereoMatcher(
            method='SGBM',
            num_disp=config['num_disp'],
            block_size=config['block_size'],
            speckle_window_size=200,
            speckle_range=32
        )

    def analyze_disparity(self, disparity):
        """分析视差图"""
        # 统计
        total_pixels = disparity.size
        valid_pixels = np.sum(disparity > 0)
        valid_percent = (valid_pixels / total_pixels) * 100

        # 视差值统计（转换为浮点）
        disparity_float = disparity[disparity > 0].astype(np.float32) / 16.0

        if len(disparity_float) > 0:
            min_disp = np.min(disparity_float)
            max_disp = np.max(disparity_float)
            mean_disp = np.mean(disparity_float)
            median_disp = np.median(disparity_float)

            # 计算对应的深度
            min_depth = (self.focal_length * self.baseline) / max_disp if max_disp > 0 else 0
            max_depth = (self.focal_length * self.baseline) / min_disp if min_disp > 0 else 0
            mean_depth = (self.focal_length * self.baseline) / mean_disp if mean_disp > 0 else 0
        else:
            min_disp = max_disp = mean_disp = median_disp = 0
            min_depth = max_depth = mean_depth = 0

        return {
            'total_pixels': total_pixels,
            'valid_pixels': valid_pixels,
            'valid_percent': valid_percent,
            'min_disp': min_disp,
            'max_disp': max_disp,
            'mean_disp': mean_disp,
            'median_disp': median_disp,
            'min_depth': min_depth,
            'max_depth': max_depth,
            'mean_depth': mean_depth
        }

    def run(self):
        """运行调试"""
        if not self.camera_reader.start():
            print("相机启动失败！")
            return

        print("\n=== 视差图实时调试 ===")
        print("按键:")
        print("  数字1-5: 切换不同的视差范围")
        print("  's': 保存当前视差图")
        print("  'q': 退出")

        frame_count = 0

        try:
            while True:
                # 读取帧
                left_frame, right_frame = self.camera_reader.read()

                if left_frame is None or right_frame is None:
                    continue

                frame_count += 1

                # 每隔几帧处理一次
                if frame_count % 3 != 0:
                    continue

                # 缩放到处理分辨率
                process_size = (640, 360)
                left_small = cv2.resize(left_frame, process_size)
                right_small = cv2.resize(right_frame, process_size)

                # 校正
                left_rect, right_rect = self.calibration.rectify_stereo_pair(
                    left_small, right_small
                )

                # 计算视差
                disparity, disparity_norm = self.matcher.compute_disparity(
                    left_rect, right_rect
                )

                # 分析视差
                stats = self.analyze_disparity(disparity)

                # 显示信息
                config = self.test_configs[self.current_config_idx]
                info_img = np.zeros((400, 640, 3), dtype=np.uint8)

                cv2.putText(info_img, f"Config: {config['name']}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(info_img, f"Valid pixels: {stats['valid_percent']:.1f}%", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1)
                cv2.putText(info_img, f"Disparity range: {stats['min_disp']:.1f} - {stats['max_disp']:.1f} px", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)
                cv2.putText(info_img, f"Mean disparity: {stats['mean_disp']:.1f} px", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)
                cv2.putText(info_img, f"Depth range: {stats['min_depth']:.2f} - {stats['max_depth']:.2f} m", (10, 150),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
                cv2.putText(info_img, f"Mean depth: {stats['mean_depth']:.2f} m", (10, 180),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)

                # 建议
                if stats['valid_percent'] < 20:
                    cv2.putText(info_img, "WARNING: Low valid pixels!", (10, 220),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                    cv2.putText(info_img, "Try smaller disparity range", (10, 250),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

                # 显示图像
                display = np.hstack([left_rect, cv2.applyColorMap(disparity_norm, cv2.COLORMAP_JET)])
                display_resized = cv2.resize(display, (1280, 360))

                cv2.imshow("Left | Disparity", display_resized)
                cv2.imshow("Info", info_img)

                # 处理按键
                key = cv2.waitKey(1) & 0xFF

                if key == ord('q'):
                    break
                elif key == ord('s'):
                    cv2.imwrite('debug_disparity.png', disparity_norm)
                    print("视差图已保存到 debug_disparity.png")
                elif ord('1') <= key <= ord('5'):
                    self.current_config_idx = key - ord('1')
                    self.create_matcher()

        finally:
            self.camera_reader.stop()
            cv2.destroyAllWindows()

            # 打印最终建议
            print("\n=== 调试总结 ===")
            print("\n测试结果:")
            for i, config in enumerate(self.test_configs):
                marker = " <-- 当前" if i == self.current_config_idx else ""
                print(f"  {i+1}. {config['name']}{marker}")

            print("\n建议:")
            print("  - 如果有效像素<20%，视差范围太大")
            print("  - 如果深度都很远(>10m)，可能需要更大的视差范围")
            print("  - 如果深度都很近(<1m)，视差范围太大")

if __name__ == "__main__":
    try:
        debugger = DisparityDebugger()
        debugger.run()
    except KeyboardInterrupt:
        print("\n调试中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
