import numpy as np
import cv2
import yaml
import os

class StereoCalibration:
    """
    双目摄像头标定参数类
    用于加载和管理MATLAB标定结果
    """

    def __init__(self):
        # 左摄像头内参矩阵
        self.left_camera_matrix = None
        # 左摄像头畸变系数 [k1, k2, p1, p2, k3]
        self.left_dist_coeffs = None

        # 右摄像头内参矩阵
        self.right_camera_matrix = None
        # 右摄像头畸变系数 [k1, k2, p1, p2, k3]
        self.right_dist_coeffs = None

        # 旋转矩阵 (从右摄像头到左摄像头)
        self.rotation_matrix = None
        # 平移向量 (从右摄像头到左摄像头)
        self.translation_vector = None

        # 立体校正参数
        self.R1 = None  # 左摄像头校正旋转矩阵
        self.R2 = None  # 右摄像头校正旋转矩阵
        self.P1 = None  # 左摄像头投影矩阵
        self.P2 = None  # 右摄像头投影矩阵
        self.Q = None   # 重投影矩阵

    def load_from_matlab(self, mat_file_path):
        """
        从MATLAB .mat文件加载标定参数

        Args:
            mat_file_path: MATLAB .mat文件路径
        """
        try:
            import scipy.io
            data = scipy.io.loadmat(mat_file_path)

            # 提取参数
            left_params = data['leftParams']
            right_params = data['rightParams']
            stereo_params = data['stereoParams']

            # 左摄像头参数
            self.left_camera_matrix = left_params['IntrinsicMatrix'][0][0].T
            self.left_dist_coeffs = np.array([
                left_params['RadialDistortion'][0][0][0],
                left_params['RadialDistortion'][0][0][1],
                left_params['TangentialDistortion'][0][0][0],
                left_params['TangentialDistortion'][0][0][1],
                left_params['RadialDistortion'][0][0][2] if len(left_params['RadialDistortion'][0][0]) > 2 else 0
            ])

            # 右摄像头参数
            self.right_camera_matrix = right_params['IntrinsicMatrix'][0][0].T
            self.right_dist_coeffs = np.array([
                right_params['RadialDistortion'][0][0][0],
                right_params['RadialDistortion'][0][0][1],
                right_params['TangentialDistortion'][0][0][0],
                right_params['TangentialDistortion'][0][0][1],
                right_params['RadialDistortion'][0][0][2] if len(right_params['RadialDistortion'][0][0]) > 2 else 0
            ])

            # 立体参数
            self.rotation_matrix = stereo_params['RotationOfCamera2'][0][0]
            self.translation_vector = stereo_params['TranslationOfCamera2'][0][0]

            print("标定参数从MATLAB文件加载成功!")
            return True

        except Exception as e:
            print(f"从MATLAB文件加载标定参数失败: {e}")
            return False

    def load_from_text(self, text_file_path):
        """
        从文本文件加载标定参数

        Args:
            text_file_path: 文本文件路径
        """
        try:
            with open(text_file_path, 'r') as f:
                lines = f.readlines()

            # 解析文本文件
            section = ""
            for i, line in enumerate(lines):
                line = line.strip()
                if not line or line.startswith('==='):
                    continue

                if line == '左摄像头内参矩阵:':
                    section = 'left_intrinsic'
                    matrix_lines = []
                    for j in range(3):
                        matrix_lines.append(lines[i+1+j].strip())
                    self.left_camera_matrix = np.array([list(map(float, line.split())) for line in matrix_lines])

                elif line == '左摄像头畸变系数: [k1 k2 p1 p2 k3]':
                    section = 'left_distortion'
                    dist_line = lines[i+1].strip()
                    self.left_dist_coeffs = np.array(list(map(float, dist_line.split())))

                elif line == '右摄像头内参矩阵:':
                    section = 'right_intrinsic'
                    matrix_lines = []
                    for j in range(3):
                        matrix_lines.append(lines[i+1+j].strip())
                    self.right_camera_matrix = np.array([list(map(float, line.split())) for line in matrix_lines])

                elif line == '右摄像头畸变系数: [k1 k2 p1 p2 k3]':
                    section = 'right_distortion'
                    dist_line = lines[i+1].strip()
                    self.right_dist_coeffs = np.array(list(map(float, dist_line.split())))

                elif line == '旋转矩阵:':
                    section = 'rotation'
                    matrix_lines = []
                    for j in range(3):
                        matrix_lines.append(lines[i+1+j].strip())
                    self.rotation_matrix = np.array([list(map(float, line.split())) for line in matrix_lines])

                elif line == '平移向量 (mm):':
                    section = 'translation'
                    trans_line = lines[i+1].strip()
                    self.translation_vector = np.array(list(map(float, trans_line.split())))

            print("标定参数从文本文件加载成功!")
            return True

        except Exception as e:
            print(f"从文本文件加载标定参数失败: {e}")
            return False

    def save_to_yaml(self, yaml_file_path):
        """
        保存标定参数到YAML文件

        Args:
            yaml_file_path: YAML文件路径
        """
        try:
            calibration_data = {
                'left_camera_matrix': self.left_camera_matrix.tolist(),
                'left_dist_coeffs': self.left_dist_coeffs.tolist(),
                'right_camera_matrix': self.right_camera_matrix.tolist(),
                'right_dist_coeffs': self.right_dist_coeffs.tolist(),
                'rotation_matrix': self.rotation_matrix.tolist(),
                'translation_vector': self.translation_vector.tolist()
            }

            with open(yaml_file_path, 'w') as f:
                yaml.dump(calibration_data, f, default_flow_style=False)

            print(f"标定参数已保存到: {yaml_file_path}")
            return True

        except Exception as e:
            print(f"保存标定参数到YAML文件失败: {e}")
            return False

    def compute_stereo_rectification(self, image_size):
        """
        计算立体校正参数

        Args:
            image_size: 图像尺寸 (width, height)
        """
        try:
            # 计算立体校正参数
            R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
                self.left_camera_matrix, self.left_dist_coeffs,
                self.right_camera_matrix, self.right_dist_coeffs,
                image_size, self.rotation_matrix, self.translation_vector,
                flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
            )

            self.R1 = R1
            self.R2 = R2
            self.P1 = P1
            self.P2 = P2
            self.Q = Q

            print("立体校正参数计算完成!")
            return True

        except Exception as e:
            print(f"计算立体校正参数失败: {e}")
            return False

    def get_rectification_maps(self, image_size):
        """
        获取立体校正映射

        Args:
            image_size: 图像尺寸 (width, height)

        Returns:
            left_map_x, left_map_y, right_map_x, right_map_y
        """
        if self.R1 is None or self.R2 is None:
            self.compute_stereo_rectification(image_size)

        # 计算校正映射
        left_map_x, left_map_y = cv2.initUndistortRectifyMap(
            self.left_camera_matrix, self.left_dist_coeffs, self.R1, self.P1,
            image_size, cv2.CV_32FC1
        )

        right_map_x, right_map_y = cv2.initUndistortRectifyMap(
            self.right_camera_matrix, self.right_dist_coeffs, self.R2, self.P2,
            image_size, cv2.CV_32FC1
        )

        return left_map_x, left_map_y, right_map_x, right_map_y

    def print_calibration_info(self):
        """打印标定信息"""
        print("\n=== 双目摄像头标定信息 ===")
        print(f"左摄像头内参矩阵:\n{self.left_camera_matrix}")
        print(f"左摄像头畸变系数: {self.left_dist_coeffs}")
        print(f"右摄像头内参矩阵:\n{self.right_camera_matrix}")
        print(f"右摄像头畸变系数: {self.right_dist_coeffs}")
        print(f"旋转矩阵:\n{self.rotation_matrix}")
        print(f"平移向量: {self.translation_vector}")

        if self.Q is not None:
            print(f"重投影矩阵:\n{self.Q}")


def main():
    """测试函数"""
    calibration = StereoCalibration()

    # 从文本文件加载标定参数
    if calibration.load_from_text('matlab/calibration_scripts/calibration_parameters.txt'):
        calibration.print_calibration_info()

        # 保存为YAML文件
        calibration.save_to_yaml('config/stereo_calibration.yaml')

        # 计算立体校正参数 (假设图像尺寸为1280x720)
        calibration.compute_stereo_rectification((1280, 720))

if __name__ == "__main__":
    main()