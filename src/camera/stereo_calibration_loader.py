import numpy as np
import cv2
import scipy.io
import os

class StereoCalibrationLoader:
    """
    加载MATLAB Stereo Camera Calibrator导出的标定参数
    """

    def __init__(self):
        self.stereo_params = None
        self.image_size = None

    def load_from_matlab_script(self, matlab_script_path):
        """
        运行MATLAB脚本并获取标定参数

        Args:
            matlab_script_path: MATLAB脚本路径
        """
        print("注意: 需要在MATLAB中运行标定脚本生成.mat文件")
        print("请先在MATLAB中运行:")
        print(f"  run('{matlab_script_path}')")
        print("然后使用load_from_mat_file()加载生成的.mat文件")
        return False

    def load_from_mat_file(self, mat_file_path):
        """
        从MATLAB .mat文件加载标定参数

        Args:
            mat_file_path: .mat文件路径
        """
        try:
            # 加载MAT文件
            data = scipy.io.loadmat(mat_file_path)

            # 提取立体标定参数
            self.stereo_params = data['stereoParams']

            # 提取相机参数
            camera_params1 = self.stereo_params['CameraParameters1'][0][0]
            camera_params2 = self.stereo_params['CameraParameters2'][0][0]

            # 左摄像头参数
            self.left_camera_matrix = camera_params1['IntrinsicMatrix'][0][0].T
            self.left_dist_coeffs = np.array([
                camera_params1['RadialDistortion'][0][0][0],
                camera_params1['RadialDistortion'][0][0][1],
                camera_params1['TangentialDistortion'][0][0][0],
                camera_params1['TangentialDistortion'][0][0][1],
                camera_params1['RadialDistortion'][0][0][2] if len(camera_params1['RadialDistortion'][0][0]) > 2 else 0
            ])

            # 右摄像头参数
            self.right_camera_matrix = camera_params2['IntrinsicMatrix'][0][0].T
            self.right_dist_coeffs = np.array([
                camera_params2['RadialDistortion'][0][0][0],
                camera_params2['RadialDistortion'][0][0][1],
                camera_params2['TangentialDistortion'][0][0][0],
                camera_params2['TangentialDistortion'][0][0][1],
                camera_params2['RadialDistortion'][0][0][2] if len(camera_params2['RadialDistortion'][0][0]) > 2 else 0
            ])

            # 立体参数
            self.rotation_matrix = self.stereo_params['RotationOfCamera2'][0][0]
            self.translation_vector = self.stereo_params['TranslationOfCamera2'][0][0]

            # 图像尺寸
            self.image_size = tuple(self.stereo_params['CameraParameters1'][0][0]['ImageSize'][0][0].flatten().astype(int))

            print("[SUCCESS] MATLAB标定参数加载成功!")
            self.print_calibration_info()
            return True

        except Exception as e:
            print(f"[ERROR] 加载MATLAB标定参数失败: {e}")
            return False

    def compute_stereo_rectification(self):
        """计算立体校正参数"""
        if self.image_size is None:
            print("错误: 未设置图像尺寸")
            return False

        try:
            # 计算立体校正参数
            R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
                self.left_camera_matrix, self.left_dist_coeffs,
                self.right_camera_matrix, self.right_dist_coeffs,
                self.image_size, self.rotation_matrix, self.translation_vector,
                flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
            )

            self.R1 = R1
            self.R2 = R2
            self.P1 = P1
            self.P2 = P2
            self.Q = Q

            print("[SUCCESS] 立体校正参数计算完成!")
            return True

        except Exception as e:
            print(f"[ERROR] 计算立体校正参数失败: {e}")
            return False

    def get_rectification_maps(self):
        """获取立体校正映射"""
        if self.R1 is None or self.R2 is None:
            if not self.compute_stereo_rectification():
                return None

        # 计算校正映射
        left_map_x, left_map_y = cv2.initUndistortRectifyMap(
            self.left_camera_matrix, self.left_dist_coeffs, self.R1, self.P1,
            self.image_size, cv2.CV_32FC1
        )

        right_map_x, right_map_y = cv2.initUndistortRectifyMap(
            self.right_camera_matrix, self.right_dist_coeffs, self.R2, self.P2,
            self.image_size, cv2.CV_32FC1
        )

        return left_map_x, left_map_y, right_map_x, right_map_y

    def save_to_yaml(self, yaml_file_path):
        """保存标定参数到YAML文件"""
        try:
            import yaml

            calibration_data = {
                'left_camera_matrix': self.left_camera_matrix.tolist(),
                'left_dist_coeffs': self.left_dist_coeffs.tolist(),
                'right_camera_matrix': self.right_camera_matrix.tolist(),
                'right_dist_coeffs': self.right_dist_coeffs.tolist(),
                'rotation_matrix': self.rotation_matrix.tolist(),
                'translation_vector': self.translation_vector.tolist(),
                'image_size': self.image_size
            }

            with open(yaml_file_path, 'w') as f:
                yaml.dump(calibration_data, f, default_flow_style=False)

            print(f"[SUCCESS] 标定参数已保存到: {yaml_file_path}")
            return True

        except Exception as e:
            print(f"[ERROR] 保存标定参数到YAML文件失败: {e}")
            return False

    def print_calibration_info(self):
        """打印标定信息"""
        print("\n=== 双目摄像头标定信息 ===")
        print(f"图像尺寸: {self.image_size}")
        print(f"左摄像头内参矩阵:\n{self.left_camera_matrix}")
        print(f"左摄像头畸变系数: {self.left_dist_coeffs}")
        print(f"右摄像头内参矩阵:\n{self.right_camera_matrix}")
        print(f"右摄像头畸变系数: {self.right_dist_coeffs}")
        print(f"旋转矩阵:\n{self.rotation_matrix}")
        print(f"平移向量 (mm): {self.translation_vector}")

        # 计算基线距离
        baseline_mm = np.linalg.norm(self.translation_vector)
        print(f"基线距离: {baseline_mm:.2f} mm")


def test_stereo_rectification():
    """测试立体校正"""
    # 加载标定参数
    calibration = StereoCalibrationLoader()

    # 从MAT文件加载参数（需要先在MATLAB中运行标定脚本生成.mat文件）
    mat_file_path = "matlab/calibration_scripts/stereoParams.mat"

    if calibration.load_from_mat_file(mat_file_path):
        # 保存为YAML文件
        calibration.save_to_yaml("config/stereo_calibration.yaml")

        # 计算立体校正参数
        if calibration.compute_stereo_rectification():
            print("\n[SUCCESS] 立体校正准备完成!")
            print("现在可以使用get_rectification_maps()获取校正映射")

    else:
        print("\n[ERROR] 请先在MATLAB中运行标定脚本生成.mat文件")
        print("步骤:")
        print("1. 打开MATLAB")
        print("2. 运行: run('matlab/calibration_scripts/calibration_1.m')")
        print("3. 确保生成了 'stereoParams.mat' 文件")

if __name__ == "__main__":
    test_stereo_rectification()