import cv2
import numpy as np
import yaml
import time
import logging
import sys
from pathlib import Path

# 添加项目根目录和src目录到路径
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(current_dir))

# 导入自定义模块
from camera.rtsp_reader import RTSPCameraReader
from camera.calibration import CameraCalibration
from detection.yolov8_detector import YOLOv8Detector
from stereo.stereo_matcher import StereoDepthSystem
from analysis.speed_calculator import SpeedCalculator
from analysis.direction_detector import DirectionDetector

class DoubleCameraStereoSystem:
    """
    双目摄像头立体视觉系统主程序
    """

    def __init__(self, config_path="config/settings.yaml"):
        """
        初始化系统

        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self._setup_logging()

        # 初始化各模块
        self.camera_reader = None
        self.calibration = None
        self.detector = None
        self.stereo_system = None
        self.speed_calculator = None
        self.direction_detector = None

        self.is_running = False
        self.frame_count = 0

    def _load_config(self, config_path):
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return {}

    def _setup_logging(self):
        """设置日志"""
        log_config = self.config.get('logging', {})
        logging.basicConfig(
            level=getattr(logging, log_config.get('level', 'INFO')),
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_config.get('file_path', 'app.log')),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def initialize_system(self):
        """初始化系统各模块"""
        try:
            # 1. 初始化摄像头读取器（优化版）
            camera_config = self.config['camera']
            buffer_size = camera_config.get('buffer_size', 1)
            self.camera_reader = RTSPCameraReader(
                camera_config['left']['rtsp_url'],
                camera_config['right']['rtsp_url'],
                buffer_size=buffer_size
            )
            self.logger.info(f"摄像头读取器初始化（buffer_size={buffer_size}）")

            # 2. 初始化标定模块
            self.calibration = CameraCalibration()
            calib_config = self.config['calibration']
            if not self.calibration.load_from_matlab(calib_config['file_path']):
                self.logger.warning("标定参数加载失败，使用默认参数")

            # 3. 初始化物体检测器
            det_config = self.config['detection']
            self.detector = YOLOv8Detector(
                model_path=det_config['model_path'],
                conf_threshold=det_config['confidence_threshold'],
                iou_threshold=det_config['iou_threshold']
            )

            # 4. 初始化立体测距系统
            stereo_config = self.config['stereo']
            self.stereo_system = StereoDepthSystem(
                focal_length=calib_config['focal_length'],
                baseline=calib_config['baseline'],
                matcher_method=stereo_config['method']
            )

            # 5. 初始化测速器
            speed_config = self.config['speed']
            self.speed_calculator = SpeedCalculator(
                max_history=speed_config['max_history'],
                fps=speed_config['fps']
            )

            # 6. 初始化方向检测器
            dir_config = self.config['direction']
            self.direction_detector = DirectionDetector(
                min_points=dir_config['min_points'],
                direction_threshold=dir_config['direction_threshold']
            )

            self.logger.info("系统初始化完成")
            return True

        except Exception as e:
            self.logger.error(f"系统初始化失败: {e}")
            return False

    def start(self):
        """启动系统"""
        if not self.initialize_system():
            return False

        # 启动摄像头
        if not self.camera_reader.start():
            self.logger.error("摄像头启动失败")
            return False

        self.is_running = True
        self.logger.info("系统启动成功")

        # 主循环
        self._main_loop()

        return True

    def _main_loop(self):
        """主处理循环"""
        display_config = self.config.get('display', {})

        while self.is_running:
            try:
                # 获取摄像头帧
                left_frame, right_frame = self.camera_reader.get_frames()

                if left_frame is None or right_frame is None:
                    time.sleep(0.01)
                    continue

                self.frame_count += 1

                # 1. 图像校正
                left_undistorted, right_undistorted = self.calibration.undistort_images(
                    left_frame, right_frame
                )

                # 2. 立体校正
                left_rectified, right_rectified = self.calibration.rectify_stereo(
                    left_undistorted, right_undistorted
                )

                # 3. 物体检测（使用左图像）
                detections = self.detector.detect(left_rectified)

                # 4. 计算视差和深度
                stereo_results = self.stereo_system.process_stereo_pair(
                    left_rectified, right_rectified
                )

                # 5. 处理每个检测到的物体
                for i, detection in enumerate(detections):
                    object_id = f"obj_{i}_{self.frame_count}"
                    center_x, center_y = detection['center']

                    # 获取物体深度
                    depth = self.stereo_system.depth_calculator.get_depth_at_point(
                        stereo_results['disparity'], int(center_x), int(center_y)
                    )

                    if depth is not None:
                        # 更新测速器
                        self.speed_calculator.update_object_position(
                            object_id, (center_x, center_y), depth
                        )

                        # 更新方向检测器
                        self.direction_detector.update_trajectory(
                            object_id, (center_x, center_y)
                        )

                        # 计算速度和方向
                        speed_2d, speed_3d, _ = self.speed_calculator.calculate_speed(object_id)
                        direction, _, _ = self.direction_detector.detect_movement_direction(object_id)

                        # 在检测结果中添加深度、速度和方向信息
                        detection.update({
                            'depth': depth,
                            'speed_2d': speed_2d,
                            'speed_3d': speed_3d,
                            'direction': direction
                        })

                # 6. 显示结果
                self._display_results(
                    left_rectified, detections, stereo_results, display_config
                )

                # 检查退出条件
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' 或 ESC
                    break

            except Exception as e:
                self.logger.error(f"处理帧时出错: {e}")
                time.sleep(0.1)

        self.stop()

    def _display_results(self, image, detections, stereo_results, display_config):
        """显示处理结果"""
        # 绘制检测结果
        result_image = self.detector.draw_detections(image, detections)

        # 添加深度、速度和方向信息
        for detection in detections:
            if 'depth' in detection and 'speed_3d' in detection and 'direction' in detection:
                x1, y1, x2, y2 = map(int, detection['bbox'])

                info_text = [
                    f"Depth: {detection['depth']:.2f}m",
                    f"Speed: {detection['speed_3d']:.2f}m/s",
                    f"Dir: {detection['direction']}"
                ]

                # 在检测框下方显示信息
                y_offset = y2 + 5
                for text in info_text:
                    cv2.putText(
                        result_image, text, (x1, y_offset),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1
                    )
                    y_offset += 15

        # 显示图像
        cv2.imshow("Double Camera Stereo System", result_image)

        # 可选：显示视差图
        if display_config.get('show_disparity', False):
            cv2.imshow("Disparity", stereo_results['disparity_normalized'])

        # 可选：显示深度图
        if display_config.get('show_depth', False):
            depth_normalized = cv2.normalize(
                stereo_results['depth_map'], None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U
            )
            cv2.imshow("Depth", depth_normalized)

    def stop(self):
        """停止系统"""
        self.is_running = False

        if self.camera_reader:
            self.camera_reader.stop()

        cv2.destroyAllWindows()
        self.logger.info("系统已停止")

    def __del__(self):
        """析构函数"""
        self.stop()


def main():
    """主函数"""
    system = DoubleCameraStereoSystem()

    try:
        system.start()
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
    finally:
        system.stop()


if __name__ == "__main__":
    main()