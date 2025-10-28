import cv2
import numpy as np
import yaml

class CameraCalibration:
    """
    摄像头标定类 - 用于加载和使用MATLAB标定结果
    """

    def __init__(self):
        self.left_camera_matrix = None
        self.left_dist_coeffs = None
        self.right_camera_matrix = None
        self.right_dist_coeffs = None
        self.R = None  # 旋转矩阵
        self.T = None  # 平移向量
        self.baseline = None  # 基线距离
        self.focal_length = None  # 焦距
        self.loaded = False

    def load_from_matlab(self, calibration_file):
        """
        从MATLAB导出的文件加载标定参数

        Args:
            calibration_file: MATLAB导出的标定参数文件路径
        """
        try:
            # 这里假设MATLAB导出的文件格式
            # 实际使用时需要根据MATLAB导出格式调整
            if calibration_file.endswith('.yaml') or calibration_file.endswith('.yml'):
                self._load_from_yaml(calibration_file)
            elif calibration_file.endswith('.npz'):
                self._load_from_npz(calibration_file)
            else:
                print("不支持的标定文件格式")
                return False

            self.loaded = True
            print("标定参数加载成功")
            return True

        except Exception as e:
            print(f"加载标定参数失败: {e}")
            return False

    def _load_from_yaml(self, file_path):
        """从YAML文件加载标定参数"""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)

        # 加载左相机参数
        left_cam = data['left_camera']
        self.left_camera_matrix = np.array(left_cam['camera_matrix']['data']).reshape(3, 3)
        left_dist = left_cam['distortion_coefficients']
        self.left_dist_coeffs = np.array([
            left_dist['k1'], left_dist['k2'],
            left_dist['p1'], left_dist['p2'],
            left_dist.get('k3', 0.0)
        ])

        # 加载右相机参数
        right_cam = data['right_camera']
        self.right_camera_matrix = np.array(right_cam['camera_matrix']['data']).reshape(3, 3)
        right_dist = right_cam['distortion_coefficients']
        self.right_dist_coeffs = np.array([
            right_dist['k1'], right_dist['k2'],
            right_dist['p1'], right_dist['p2'],
            right_dist.get('k3', 0.0)
        ])

        # 加载立体参数
        stereo = data['stereo']
        self.R = np.array(stereo['rotation_matrix']['data']).reshape(3, 3)
        self.T = np.array(stereo['translation_vector']['data'])

        # 保存基线和焦距信息
        self.baseline = data.get('baseline', None)
        self.focal_length = data.get('focal_length', None)

    def _load_from_npz(self, file_path):
        """从NPZ文件加载标定参数"""
        data = np.load(file_path)
        self.left_camera_matrix = data['left_camera_matrix']
        self.left_dist_coeffs = data['left_dist_coeffs']
        self.right_camera_matrix = data['right_camera_matrix']
        self.right_dist_coeffs = data['right_dist_coeffs']
        self.R = data['R']
        self.T = data['T']

    def undistort_images(self, left_image, right_image):
        """
        对左右图像进行畸变校正

        Args:
            left_image: 左摄像头原始图像
            right_image: 右摄像头原始图像

        Returns:
            undistorted_left, undistorted_right: 校正后的图像
        """
        if not self.loaded:
            print("标定参数未加载")
            return left_image, right_image

        # 校正左图像
        undistorted_left = cv2.undistort(
            left_image,
            self.left_camera_matrix,
            self.left_dist_coeffs,
            None,
            self.left_camera_matrix
        )

        # 校正右图像
        undistorted_right = cv2.undistort(
            right_image,
            self.right_camera_matrix,
            self.right_dist_coeffs,
            None,
            self.right_camera_matrix
        )

        return undistorted_left, undistorted_right

    def rectify_stereo(self, left_image, right_image):
        """
        立体校正（自动处理分辨率缩放）

        Args:
            left_image: 左摄像头图像
            right_image: 右摄像头图像

        Returns:
            rectified_left, rectified_right: 校正后的图像
        """
        if not self.loaded:
            print("警告: 标定参数未加载，返回原始图像")
            return left_image, right_image

        try:
            # 获取当前图像尺寸
            current_size = (left_image.shape[1], left_image.shape[0])
            cache_key = f"{current_size[0]}x{current_size[1]}"

            # 检查是否需要重新计算映射（分辨率改变时）
            if not hasattr(self, '_maps_cache'):
                self._maps_cache = {}

            if cache_key not in self._maps_cache:
                # 推断标定时的原始分辨率（根据主点位置）
                cx_left = self.left_camera_matrix[0, 2]
                cy_left = self.left_camera_matrix[1, 2]

                # 假设主点在图像中心，推断原始分辨率
                calibration_width = int(cx_left * 2)
                calibration_height = int(cy_left * 2)

                print(f"\n[立体校正] 检测到分辨率变化")
                print(f"  标定分辨率（推断）: {calibration_width}x{calibration_height}")
                print(f"  当前图像分辨率: {current_size[0]}x{current_size[1]}")

                # 计算缩放比例
                scale_x = current_size[0] / calibration_width
                scale_y = current_size[1] / calibration_height

                if abs(scale_x - 1.0) > 0.01 or abs(scale_y - 1.0) > 0.01:
                    print(f"  缩放比例: X={scale_x:.3f}, Y={scale_y:.3f}")

                    # 缩放相机内参矩阵
                    left_K_scaled = self.left_camera_matrix.copy()
                    left_K_scaled[0, 0] *= scale_x  # fx
                    left_K_scaled[1, 1] *= scale_y  # fy
                    left_K_scaled[0, 2] *= scale_x  # cx
                    left_K_scaled[1, 2] *= scale_y  # cy

                    right_K_scaled = self.right_camera_matrix.copy()
                    right_K_scaled[0, 0] *= scale_x  # fx
                    right_K_scaled[1, 1] *= scale_y  # fy
                    right_K_scaled[0, 2] *= scale_x  # cx
                    right_K_scaled[1, 2] *= scale_y  # cy

                    print(f"  左相机缩放后主点: ({left_K_scaled[0,2]:.1f}, {left_K_scaled[1,2]:.1f})")
                    print(f"  右相机缩放后主点: ({right_K_scaled[0,2]:.1f}, {right_K_scaled[1,2]:.1f})")
                else:
                    # 分辨率匹配，无需缩放
                    left_K_scaled = self.left_camera_matrix
                    right_K_scaled = self.right_camera_matrix
                    print(f"  分辨率匹配，无需缩放")

                # alpha=0: 裁剪所有无效像素（变形最小）
                # alpha=1: 保留所有像素（可能有黑边）
                R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(
                    left_K_scaled, self.left_dist_coeffs,
                    right_K_scaled, self.right_dist_coeffs,
                    current_size,
                    self.R, self.T,
                    alpha=0  # 设为0减少变形
                )

                # 计算校正映射
                left_map1, left_map2 = cv2.initUndistortRectifyMap(
                    left_K_scaled, self.left_dist_coeffs, R1, P1,
                    current_size, cv2.CV_16SC2
                )

                right_map1, right_map2 = cv2.initUndistortRectifyMap(
                    right_K_scaled, self.right_dist_coeffs, R2, P2,
                    current_size, cv2.CV_16SC2
                )

                # 缓存映射和Q矩阵
                self._maps_cache[cache_key] = {
                    'left_map1': left_map1,
                    'left_map2': left_map2,
                    'right_map1': right_map1,
                    'right_map2': right_map2,
                    'Q': Q,
                    'left_K': left_K_scaled,
                    'right_K': right_K_scaled
                }

                print(f"  立体校正映射已创建并缓存")
                print(f"  Q矩阵:\n{Q}")

            # 从缓存获取映射
            cached = self._maps_cache[cache_key]
            self.Q = cached['Q']  # 更新当前Q矩阵

            # 应用校正映射
            rectified_left = cv2.remap(left_image, cached['left_map1'], cached['left_map2'], cv2.INTER_LINEAR)
            rectified_right = cv2.remap(right_image, cached['right_map1'], cached['right_map2'], cv2.INTER_LINEAR)

            return rectified_left, rectified_right

        except Exception as e:
            print(f"立体校正失败: {e}")
            return left_image, right_image

    def get_Q_matrix(self):
        """获取Q矩阵（用于reprojectImageTo3D）"""
        if hasattr(self, 'Q'):
            return self.Q
        return None

    def get_camera_parameters(self):
        """获取相机参数"""
        if not self.loaded:
            return None

        return {
            'left_camera_matrix': self.left_camera_matrix,
            'left_dist_coeffs': self.left_dist_coeffs,
            'right_camera_matrix': self.right_camera_matrix,
            'right_dist_coeffs': self.right_dist_coeffs,
            'rotation_matrix': self.R,
            'translation_vector': self.T
        }

# 使用示例
if __name__ == "__main__":
    calibration = CameraCalibration()

    # 加载标定参数
    if calibration.load_from_matlab("data/calibration/stereo_calibration.yaml"):
        print("标定参数:")
        params = calibration.get_camera_parameters()
        for key, value in params.items():
            print(f"{key}: {value}")