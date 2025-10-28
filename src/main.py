"""
最终统一版本 - 解决所有问题：
1. 椅子检测框显示
2. 距离、速度、方向信息显示
3. 使用最佳参数配置
"""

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

class DoubleCameraStereoSystemFinal:
    """
    双目摄像头立体视觉系统最终版本
    解决椅子检测、信息显示和性能优化
    """

    def __init__(self, config_path="config/settings.yaml"):
        """
        初始化系统

        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self._setup_logging()

        # 性能优化参数
        # 恢复已知可用配置：640x360已调优，改变分辨率会破坏参数平衡
        self.process_resolution = (640, 360)  # 固定使用已调优配置
        self.display_resolution = (1280, 720)  # 显示分辨率
        self.detection_interval = 1  # 每帧都检测
        self.stereo_interval = 2     # 每2帧计算一次立体匹配

        # 深度校准系数（恢复到原始配置）
        self.depth_calibration_factor = 1.0  # 先不校准，测试原始值

        # 深度平滑参数（减少跳动）
        self.depth_history = {}  # 每个物体的深度历史
        self.depth_history_size = 5  # 保存最近5帧

        # 计算缩放比例
        self.scale_x = self.display_resolution[0] / self.process_resolution[0]
        self.scale_y = self.display_resolution[1] / self.process_resolution[1]

        # 初始化各模块
        self.camera_reader = None
        self.calibration = None
        self.detector = None
        self.stereo_system = None
        self.speed_calculator = None
        self.direction_detector = None

        self.is_running = False
        self.frame_count = 0
        self.last_detection_frame = 0
        self.last_stereo_frame = 0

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

    def _resize_image(self, image, target_size):
        """调整图像大小"""
        if image is None:
            return None
        return cv2.resize(image, target_size, interpolation=cv2.INTER_LINEAR)

    def initialize_system(self):
        """初始化系统各模块"""
        try:
            # 1. 初始化摄像头读取器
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
            if self.calibration.load_from_matlab(calib_config['file_path']):
                self.logger.info(f"标定参数加载成功 - 原始焦距:{self.calibration.focal_length:.2f}px, 基线:{self.calibration.baseline:.3f}m")
                # 使用标定文件中的参数
                focal_length_original = self.calibration.focal_length
                baseline = self.calibration.baseline

                # 计算焦距缩放比例（标定是1920x1080，现在处理用1280x720）
                original_width = 1920
                scale_factor = self.process_resolution[0] / original_width
                focal_length = focal_length_original * scale_factor

                self.logger.info(f"焦距缩放: {focal_length_original:.2f}px * {scale_factor:.3f} = {focal_length:.2f}px")
                self.logger.info(f"处理分辨率提高到 {self.process_resolution[0]}x{self.process_resolution[1]} 以改善视差质量")
            else:
                self.logger.error("标定参数加载失败！使用配置文件中的默认参数")
                # 使用配置文件中的参数
                focal_length = calib_config['focal_length']
                baseline = calib_config['baseline']

            # 3. 初始化YOLOv8检测器 - 降低置信度提高检测率
            self.detector = YOLOv8Detector(
                model_path='yolov8n.pt',
                conf_threshold=0.25,  # 进一步降低到0.25以检测远距离小物体
                iou_threshold=0.45,   # 默认IOU阈值
                classes=None  # 检测所有类别
            )
            self.logger.info("YOLOv8检测器初始化完成（置信度阈值=0.25）")

            # 4. 初始化立体测距系统 - 借鉴参考项目技术
            # 注意：Q矩阵会在第一次rectify_stereo时创建并缓存
            stereo_config = self.config['stereo']
            self.stereo_system = StereoDepthSystem(
                focal_length=focal_length,
                baseline=baseline,
                Q_matrix=None,  # Q矩阵将在第一次rectify后从calibration获取
                matcher_method=stereo_config.get('method', 'SGBM'),
                num_disp=stereo_config.get('num_disparities', 256),
                block_size=stereo_config.get('block_size', 3),
                min_disp=stereo_config.get('min_disparity', 1),
                speckle_window_size=stereo_config.get('speckle_window_size', 100),
                speckle_range=stereo_config.get('speckle_range', 100),
                disp12_max_diff=stereo_config.get('disp12_max_diff', -1),
                uniqueness_ratio=stereo_config.get('uniqueness_ratio', 10),
                pre_filter_cap=stereo_config.get('pre_filter_cap', 1)
            )
            self.logger.info(f"立体测距系统初始化（参考项目优化）- 焦距:{focal_length:.2f}px, 基线:{baseline:.3f}m")
            self.logger.info(f"SGBM配置: num_disp={stereo_config.get('num_disparities', 256)}, block_size={stereo_config.get('block_size', 3)}, mode=HH")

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
            self.logger.info(f"处理分辨率: {self.process_resolution}")
            self.logger.info(f"显示分辨率: {self.display_resolution}")
            self.logger.info(f"缩放比例: X={self.scale_x:.2f}, Y={self.scale_y:.2f}")
            self.logger.info("使用极低阈值优化椅子检测")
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

                # 调整分辨率以提高性能
                left_small = self._resize_image(left_frame, self.process_resolution)
                right_small = self._resize_image(right_frame, self.process_resolution)

                # 1. 立体校正（内部已包含去畸变，一次完成两个变换）
                left_rectified, right_rectified = self.calibration.rectify_stereo(
                    left_small, right_small
                )

                # 2.5 在第一次校正后，获取Q矩阵并更新到深度计算器
                # 暂时禁用reprojectImageTo3D，先测试SGBM参数优化效果
                if False and self.frame_count == 1:  # 临时禁用
                    Q_matrix = self.calibration.get_Q_matrix()
                    if Q_matrix is not None:
                        self.stereo_system.depth_calculator.Q_matrix = Q_matrix
                        self.stereo_system.depth_calculator.use_reprojection = True
                        self.logger.info("Q矩阵已更新到深度计算器，使用reprojectImageTo3D方法")

                # 3. 计算视差和深度
                if self.frame_count % self.stereo_interval == 0:
                    try:
                        stereo_results = self.stereo_system.process_stereo_pair(
                            left_rectified, right_rectified
                        )
                        self.last_stereo_frame = self.frame_count
                        last_stereo_results = stereo_results
                    except Exception as e:
                        print(f"[视差图] 计算异常: {e}")
                        stereo_results = None
                else:
                    stereo_results = last_stereo_results

                # 4. 物体检测（在原始图像上检测，避免校正变形影响）
                detections = []
                if self.frame_count - self.last_detection_frame >= self.detection_interval:
                    detections = self.detector.detect(left_small)  # 使用原始未校正图像
                    self.last_detection_frame = self.frame_count

                    # 总是打印检测结果（调试用）
                    if len(detections) > 0:
                        objects = ', '.join([f"{d['class_name']}({d['confidence']:.2f})" for d in detections])
                        print(f"[检测] {len(detections)} 个物体: {objects}")
                    elif self.frame_count % 30 == 0:  # 没检测到时每30帧提示一次
                        print("[检测] 未检测到物体")

                # 5. 处理每个检测到的物体
                for i, detection in enumerate(detections):
                    # 使用类别ID作为跟踪标识（简化版，实际应使用物体跟踪算法）
                    object_id = f"{detection['class_name']}_{i}"
                    center_x, center_y = detection['center']

                    # 使用几何中心采样（简单有效）
                    center_x, center_y = detection['center']
                    sample_x = int(center_x)
                    sample_y = int(center_y)

                    # 初始化信息字段（即使计算失败也要有这些字段）
                    detection['depth'] = None
                    detection['speed_2d'] = None
                    detection['speed_3d'] = None
                    detection['direction'] = None

                    # 获取物体深度（带时间平滑）
                    depth = None
                    if stereo_results is not None and stereo_results.get('disparity') is not None:
                        try:
                            depth_raw = self.stereo_system.depth_calculator.get_depth_at_point(
                                stereo_results['disparity'], sample_x, sample_y
                            )
                            if depth_raw is not None and depth_raw > 0:
                                # 应用校准系数
                                depth_raw = depth_raw * self.depth_calibration_factor

                                # 时间平滑：保存历史深度值
                                if object_id not in self.depth_history:
                                    self.depth_history[object_id] = []

                                self.depth_history[object_id].append(depth_raw)

                                # 只保留最近N帧
                                if len(self.depth_history[object_id]) > self.depth_history_size:
                                    self.depth_history[object_id].pop(0)

                                # 使用中位数平滑（抗跳动）
                                import numpy as np
                                depth = float(np.median(self.depth_history[object_id]))

                                detection['depth'] = depth
                                # 简化的调试信息
                                print(f"[深度] {detection['class_name']}: {depth:.2f}m")
                            else:
                                print(f"[深度] {detection['class_name']}: 计算失败")
                        except Exception as e:
                            print(f"[深度] {detection['class_name']}: 计算失败 - {e}")
                            self.logger.debug(f"深度计算失败: {e}")

                    # 如果有有效深度，计算速度和方向
                    if detection['depth'] is not None and detection['depth'] > 0:
                        # 更新测速器
                        self.speed_calculator.update_object_position(
                            object_id, (center_x, center_y), detection['depth']
                        )

                        # 更新方向检测器
                        self.direction_detector.update_trajectory(
                            object_id, (center_x, center_y)
                        )

                        # 计算速度和方向
                        speed_2d, speed_3d, _ = self.speed_calculator.calculate_speed(object_id)
                        direction, _, _ = self.direction_detector.detect_movement_direction(object_id)

                        # 更新检测结果
                        detection['speed_2d'] = speed_2d
                        detection['speed_3d'] = speed_3d
                        detection['direction'] = direction

                # 6. 显示结果（使用原始图像，画面不歪斜）
                self._display_results(
                    left_small, detections, stereo_results
                )

                # 计算并显示FPS
                current_time = time.time()
                if current_time - last_fps_time >= 1.0:
                    fps = fps_counter / (current_time - last_fps_time)
                    print(f"FPS: {fps:.1f}")
                    fps_counter = 0
                    last_fps_time = current_time

                # 检查退出条件
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' 或 ESC
                    break

            except Exception as e:
                self.logger.error(f"处理帧时出错: {e}")
                time.sleep(0.1)

        self.stop()

    def _display_results(self, image, detections, stereo_results):
        """显示处理结果 - 确保所有信息都正确显示"""
        # image已经是process_resolution (640x360)，直接放大到display_resolution显示
        display_image = self._resize_image(image, self.display_resolution)
        result_image = display_image.copy()

        # 计算缩放比例（从process到display）
        scale_x = self.display_resolution[0] / self.process_resolution[0]
        scale_y = self.display_resolution[1] / self.process_resolution[1]

        # 绘制每个检测结果及其信息
        for detection in detections:
            # bbox坐标是process_resolution下的，需要缩放到display_resolution
            x1, y1, x2, y2 = detection['bbox']
            x1 = int(x1 * scale_x)
            y1 = int(y1 * scale_y)
            x2 = int(x2 * scale_x)
            y2 = int(y2 * scale_y)

            # 检测框颜色
            color = (0, 255, 0)  # 绿色

            # 绘制边界框
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)

            # 绘制中心点
            center_x, center_y = int((x1 + x2) / 2), int((y1 + y2) / 2)
            cv2.circle(result_image, (center_x, center_y), 5, (0, 0, 255), -1)

            # 准备信息文本（使用英文避免乱码）
            info_text = []
            info_text.append(f"{detection['class_name']}: {detection['confidence']:.2f}")

            # 添加深度信息（距离）
            if 'depth' in detection and detection['depth'] is not None and detection['depth'] > 0:
                info_text.append(f"Dist: {detection['depth']:.2f}m")
            else:
                info_text.append(f"Dist: calculating...")

            # 添加速度信息
            if 'speed_3d' in detection and detection['speed_3d'] is not None and detection['speed_3d'] > 0.01:
                info_text.append(f"Speed: {detection['speed_3d']:.2f}m/s")
            else:
                info_text.append(f"Speed: 0.00m/s")

            # 添加方向信息
            if 'direction' in detection and detection['direction'] is not None and detection['direction'] != 'unknown':
                info_text.append(f"Dir: {detection['direction']}")
            else:
                info_text.append(f"Dir: --")

            # 绘制信息文本（在边界框上方）
            text_y = max(y1 - 10, 20)  # 确保不会超出画面上边缘
            for text in info_text:
                text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
                # 背景框
                cv2.rectangle(result_image,
                            (x1, text_y - text_size[1] - 5),
                            (x1 + text_size[0] + 5, text_y + 2),
                            color, -1)
                # 文本
                cv2.putText(result_image, text, (x1 + 2, text_y - 3),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                text_y -= text_size[1] + 8

        # 在左上角显示统计信息（使用英文）
        stats_y = 30
        cv2.putText(result_image, f"Objects: {len(detections)}", (10, stats_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # 显示深度图状态和标定参数
        if stereo_results is not None and stereo_results.get('disparity') is not None:
            cv2.putText(result_image, "Depth: OK", (10, stats_y + 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            cv2.putText(result_image, "Depth: Computing", (10, stats_y + 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

        # 显示标定参数信息
        focal = self.stereo_system.depth_calculator.focal_length
        baseline = self.stereo_system.depth_calculator.baseline
        cv2.putText(result_image, f"F:{focal:.0f}px B:{baseline:.2f}m", (10, stats_y + 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        # 显示图像
        cv2.imshow("双目立体视觉系统", result_image)

    def stop(self):
        """停止系统"""
        self.is_running = False
        if self.camera_reader:
            self.camera_reader.stop()
        cv2.destroyAllWindows()
        self.logger.info("系统已停止")

if __name__ == "__main__":
    system = DoubleCameraStereoSystemFinal()
    system.start()