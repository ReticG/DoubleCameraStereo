"""
海上远距离多目标检测系统
专为海上场景优化：多船只、多人物、远距离检测和跟踪
"""

import cv2
import numpy as np
import yaml
import time
import logging
import sys
from pathlib import Path

# 添加项目路径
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
from preprocessing.maritime_image_processor import MaritimeImageProcessor, AdaptiveThresholdManager
from tracking.multi_object_tracker import MultiObjectTracker


class MaritimeAlertSystem:
    """海上告警系统"""

    def __init__(self, config=None):
        if config is None:
            config = {}

        self.enable_alerts = config.get('enable_alerts', True)
        self.collision_distance = config.get('collision_warning_distance', 30.0)
        self.min_alert_interval = config.get('min_alert_interval', 5.0)

        self.last_alert_time = {}

    def check_alerts(self, tracked_objects):
        """
        检查告警条件

        Args:
            tracked_objects: 跟踪对象列表

        Returns:
            alerts: 告警列表
        """
        alerts = []
        current_time = time.time()

        for obj in tracked_objects:
            track_id = obj['track_id']
            depth = obj.get('depth')

            if depth is None or depth <= 0:
                continue

            # 碰撞预警
            if depth < self.collision_distance:
                alert_key = f"collision_{track_id}"
                if alert_key not in self.last_alert_time or \
                   (current_time - self.last_alert_time[alert_key]) > self.min_alert_interval:
                    alerts.append({
                        'type': 'collision_warning',
                        'track_id': track_id,
                        'class_name': obj['class_name'],
                        'distance': depth,
                        'message': f"警告: {obj['class_name']} 距离过近 ({depth:.1f}m)"
                    })
                    self.last_alert_time[alert_key] = current_time

            # 人物落水检测
            if obj['class_name'] == 'person' and depth > 5.0:
                alert_key = f"overboard_{track_id}"
                if alert_key not in self.last_alert_time or \
                   (current_time - self.last_alert_time[alert_key]) > self.min_alert_interval:
                    alerts.append({
                        'type': 'person_overboard',
                        'track_id': track_id,
                        'distance': depth,
                        'message': f"警告: 检测到远处人物 ({depth:.1f}m) - 可能落水"
                    })
                    self.last_alert_time[alert_key] = current_time

        return alerts


class MaritimeStereoSystem:
    """海上双目立体视觉系统"""

    def __init__(self, config_path="config/maritime_settings.yaml"):
        """初始化系统"""
        self.config = self._load_config(config_path)
        self._setup_logging()

        # 性能参数（从配置读取）
        perf_config = self.config.get('performance', {})
        self.process_resolution = (
            perf_config.get('process_width', 1280),
            perf_config.get('process_height', 720)
        )
        self.display_resolution = (
            perf_config.get('display_width', 1920),
            perf_config.get('display_height', 1080)
        )
        self.detection_interval = perf_config.get('detection_interval', 1)
        self.stereo_interval = perf_config.get('stereo_interval', 2)

        # 深度参数
        depth_config = self.config.get('depth', {})
        self.depth_history_size = depth_config.get('depth_smoothing_window', 7)
        self.depth_history = {}

        # 缩放比例
        self.scale_x = self.display_resolution[0] / self.process_resolution[0]
        self.scale_y = self.display_resolution[1] / self.process_resolution[1]

        # 初始化各模块
        self.camera_reader = None
        self.calibration = None
        self.detector = None
        self.stereo_system = None
        self.speed_calculator = None
        self.direction_detector = None
        self.image_processor = None
        self.threshold_manager = None
        self.tracker = None
        self.alert_system = None

        self.is_running = False
        self.frame_count = 0

        self.logger.info("=== 海上远距离多目标检测系统 ===")
        self.logger.info(f"处理分辨率: {self.process_resolution}")
        self.logger.info(f"显示分辨率: {self.display_resolution}")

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
                logging.FileHandler(log_config.get('file_path', 'logs/maritime_app.log')),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def initialize_system(self):
        """初始化系统各模块"""
        try:
            # 1. 摄像头读取器
            camera_config = self.config['camera']
            self.camera_reader = RTSPCameraReader(
                camera_config['left']['rtsp_url'],
                camera_config['right']['rtsp_url'],
                buffer_size=camera_config.get('buffer_size', 1)
            )
            self.logger.info("[OK] 摄像头读取器初始化完成")

            # 2. 标定模块
            self.calibration = CameraCalibration()
            calib_config = self.config['calibration']
            if self.calibration.load_from_matlab(calib_config['file_path']):
                focal_length_original = self.calibration.focal_length
                baseline = self.calibration.baseline

                # 计算焦距缩放
                original_width = 1920
                scale_factor = self.process_resolution[0] / original_width
                focal_length = focal_length_original * scale_factor

                self.logger.info(f"[OK] 标定参数加载完成")
                self.logger.info(f"  焦距: {focal_length:.2f}px (缩放比例: {scale_factor:.3f})")
                self.logger.info(f"  基线: {baseline:.3f}m")
            else:
                focal_length = calib_config['focal_length']
                baseline = calib_config['baseline']
                self.logger.warning("使用配置文件中的默认标定参数")

            # 3. 图像预处理器（海上场景）
            preproc_config = self.config.get('image_preprocessing', {})
            self.image_processor = MaritimeImageProcessor(preproc_config)
            self.logger.info("[OK] 海上场景图像预处理器初始化完成")

            # 4. 自适应阈值管理器
            det_config = self.config['detection']
            self.threshold_manager = AdaptiveThresholdManager(
                base_threshold=det_config.get('confidence_threshold', 0.15),
                min_threshold=0.1,
                max_threshold=0.4
            )
            self.logger.info("[OK] 自适应阈值管理器初始化完成")

            # 5. YOLOv8检测器（升级到m版本）
            classes_to_detect = det_config.get('classes_to_detect')
            self.detector = YOLOv8Detector(
                model_path=det_config.get('model_path', 'yolov8m.pt'),
                conf_threshold=det_config.get('confidence_threshold', 0.15),
                iou_threshold=det_config.get('iou_threshold', 0.45),
                classes=classes_to_detect
            )
            self.logger.info(f"[OK] YOLOv8检测器初始化完成（模型: {det_config.get('model_path')}）")
            if classes_to_detect:
                self.logger.info(f"  目标类别: {classes_to_detect}")

            # 6. 立体测距系统（远距离优化）
            stereo_config = self.config['stereo']
            self.stereo_system = StereoDepthSystem(
                focal_length=focal_length,
                baseline=baseline,
                Q_matrix=None,
                matcher_method=stereo_config.get('method', 'SGBM'),
                num_disp=stereo_config.get('num_disparities', 256),
                block_size=stereo_config.get('block_size', 7),
                min_disp=stereo_config.get('min_disparity', 0),
                speckle_window_size=stereo_config.get('speckle_window_size', 100),
                speckle_range=stereo_config.get('speckle_range', 32),
                disp12_max_diff=stereo_config.get('disp12_max_diff', 1),
                uniqueness_ratio=stereo_config.get('uniqueness_ratio', 10),
                pre_filter_cap=stereo_config.get('pre_filter_cap', 63)
            )
            self.logger.info(f"[OK] 立体测距系统初始化完成（远距离优化）")

            # 7. 多目标跟踪器
            track_config = self.config.get('tracking', {})
            self.tracker = MultiObjectTracker(track_config)
            self.logger.info("[OK] 多目标跟踪器初始化完成")

            # 8. 测速器
            speed_config = self.config['speed']
            self.speed_calculator = SpeedCalculator(
                max_history=speed_config['max_history'],
                fps=speed_config['fps']
            )

            # 9. 方向检测器
            dir_config = self.config['direction']
            self.direction_detector = DirectionDetector(
                min_points=dir_config['min_points'],
                direction_threshold=dir_config['direction_threshold']
            )

            # 10. 告警系统
            alert_config = self.config.get('alerts', {})
            self.alert_system = MaritimeAlertSystem(alert_config)
            self.logger.info("[OK] 海上告警系统初始化完成")

            self.logger.info("=== 系统初始化完成 ===")
            return True

        except Exception as e:
            self.logger.error(f"系统初始化失败: {e}", exc_info=True)
            return False

    def start(self):
        """启动系统"""
        if not self.initialize_system():
            return False

        if not self.camera_reader.start():
            self.logger.error("摄像头启动失败")
            return False

        self.is_running = True
        self.logger.info("系统启动成功，开始处理...")

        self._main_loop()
        return True

    def _main_loop(self):
        """主处理循环"""
        fps_counter = 0
        last_fps_time = time.time()
        last_stereo_results = None

        while self.is_running:
            try:
                # 获取摄像头帧
                left_frame, right_frame = self.camera_reader.get_frames()

                if left_frame is None or right_frame is None:
                    time.sleep(0.01)
                    continue

                self.frame_count += 1
                fps_counter += 1

                # 调整分辨率
                left_small = cv2.resize(left_frame, self.process_resolution)
                right_small = cv2.resize(right_frame, self.process_resolution)

                # ===== 图像预处理（海上场景） =====
                left_processed = self.image_processor.process(left_small)
                right_processed = self.image_processor.process(right_small)

                # 立体校正
                left_rectified, right_rectified = self.calibration.rectify_stereo(
                    left_processed, right_processed
                )

                # 计算视差和深度
                if self.frame_count % self.stereo_interval == 0:
                    try:
                        stereo_results = self.stereo_system.process_stereo_pair(
                            left_rectified, right_rectified
                        )
                        last_stereo_results = stereo_results
                    except Exception as e:
                        self.logger.debug(f"视差计算异常: {e}")
                        stereo_results = None
                else:
                    stereo_results = last_stereo_results

                # ===== 物体检测 =====
                detections = []
                if self.frame_count % self.detection_interval == 0:
                    # 动态调整阈值
                    current_threshold = self.threshold_manager.update(left_processed)
                    self.detector.conf_threshold = current_threshold

                    detections = self.detector.detect(left_processed)

                    if len(detections) > 0:
                        objects = ', '.join([
                            f"{d['class_name']}({d['confidence']:.2f})"
                            for d in detections
                        ])
                        self.logger.debug(f"检测: {len(detections)}个物体 - {objects}")

                # ===== 多目标跟踪 =====
                if len(detections) > 0:
                    tracked_objects = self.tracker.update(detections)
                else:
                    tracked_objects = self.tracker.update([])

                # ===== 深度、速度、方向计算 =====
                for obj in tracked_objects:
                    track_id = obj['track_id']
                    center_x, center_y = obj['center']

                    # 初始化字段
                    obj['depth'] = None
                    obj['speed_3d'] = None
                    obj['direction'] = None

                    # 获取深度
                    if stereo_results is not None and stereo_results.get('disparity') is not None:
                        try:
                            depth_raw = self.stereo_system.depth_calculator.get_depth_at_point(
                                stereo_results['disparity'],
                                int(center_x),
                                int(center_y)
                            )

                            if depth_raw is not None and depth_raw > 0:
                                # 深度平滑
                                if track_id not in self.depth_history:
                                    self.depth_history[track_id] = []

                                self.depth_history[track_id].append(depth_raw)

                                if len(self.depth_history[track_id]) > self.depth_history_size:
                                    self.depth_history[track_id].pop(0)

                                depth = float(np.median(self.depth_history[track_id]))
                                obj['depth'] = depth

                        except Exception as e:
                            self.logger.debug(f"深度计算失败: {e}")

                    # 计算速度和方向
                    if obj['depth'] is not None and obj['depth'] > 0:
                        self.speed_calculator.update_object_position(
                            track_id, (center_x, center_y), obj['depth']
                        )
                        self.direction_detector.update_trajectory(
                            track_id, (center_x, center_y)
                        )

                        _, speed_3d, _ = self.speed_calculator.calculate_speed(track_id)
                        direction, _, _ = self.direction_detector.detect_movement_direction(track_id)

                        obj['speed_3d'] = speed_3d
                        obj['direction'] = direction

                # ===== 告警检查 =====
                alerts = self.alert_system.check_alerts(tracked_objects)
                for alert in alerts:
                    self.logger.warning(alert['message'])

                # ===== 显示结果 =====
                self._display_results(
                    left_processed, tracked_objects, stereo_results, alerts
                )

                # 计算FPS
                current_time = time.time()
                if current_time - last_fps_time >= 1.0:
                    fps = fps_counter / (current_time - last_fps_time)
                    self.logger.info(f"FPS: {fps:.1f}, 跟踪: {len(tracked_objects)}个对象")
                    fps_counter = 0
                    last_fps_time = current_time

                # 检查退出
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:
                    break

            except Exception as e:
                self.logger.error(f"处理帧时出错: {e}", exc_info=True)
                time.sleep(0.1)

        self.stop()

    def _display_results(self, image, tracked_objects, stereo_results, alerts):
        """显示处理结果"""
        display_image = cv2.resize(image, self.display_resolution)
        result_image = display_image.copy()

        scale_x = self.display_resolution[0] / self.process_resolution[0]
        scale_y = self.display_resolution[1] / self.process_resolution[1]

        display_config = self.config.get('display', {})

        # 绘制跟踪对象
        for obj in tracked_objects:
            x1, y1, x2, y2 = obj['bbox']
            x1, y1 = int(x1 * scale_x), int(y1 * scale_y)
            x2, y2 = int(x2 * scale_x), int(y2 * scale_y)

            # 根据类别选择颜色
            if obj['class_name'] == 'person':
                color = (0, 255, 255) if display_config.get('highlight_persons', True) else (0, 255, 0)
            elif obj['class_name'] == 'boat':
                color = (255, 128, 0) if display_config.get('highlight_boats', True) else (0, 255, 0)
            else:
                color = (0, 255, 0)

            # 绘制边界框
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)

            # 绘制中心点
            center_x, center_y = int(obj['center'][0] * scale_x), int(obj['center'][1] * scale_y)
            cv2.circle(result_image, (center_x, center_y), 5, (0, 0, 255), -1)

            # 准备信息文本
            info_text = []
            info_text.append(f"ID:{obj['track_id']} {obj['class_name']}")

            if obj.get('depth') is not None and obj['depth'] > 0:
                info_text.append(f"Dist: {obj['depth']:.1f}m")
            else:
                info_text.append(f"Dist: --")

            if obj.get('speed_3d') is not None and obj['speed_3d'] > 0.1:
                info_text.append(f"Spd: {obj['speed_3d']:.1f}m/s")

            if obj.get('direction') is not None and obj['direction'] != 'unknown':
                info_text.append(f"Dir: {obj['direction']}")

            # 绘制信息文本
            text_y = max(y1 - 10, 20)
            for text in info_text:
                text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
                cv2.rectangle(result_image,
                              (x1, text_y - text_size[1] - 5),
                              (x1 + text_size[0] + 5, text_y + 2),
                              color, -1)
                cv2.putText(result_image, text, (x1 + 2, text_y - 3),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                text_y -= text_size[1] + 8

        # 显示统计信息
        stats_y = 30
        cv2.putText(result_image, f"Tracked: {len(tracked_objects)}", (10, stats_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # 显示告警
        if len(alerts) > 0:
            alert_y = stats_y + 35
            for alert in alerts[:3]:  # 最多显示3条
                cv2.putText(result_image, alert['message'], (10, alert_y),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                alert_y += 30

        cv2.imshow("Maritime Stereo Detection System", result_image)

    def stop(self):
        """停止系统"""
        self.is_running = False
        if self.camera_reader:
            self.camera_reader.stop()
        cv2.destroyAllWindows()
        self.logger.info("系统已停止")


if __name__ == "__main__":
    system = MaritimeStereoSystem()
    system.start()
