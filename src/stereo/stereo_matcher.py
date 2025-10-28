import cv2
import numpy as np

class StereoMatcher:
    """
    立体匹配器 - 用于计算视差图
    """

    def __init__(self, method='SGBM', use_wls_filter=True, **kwargs):
        """
        初始化立体匹配器

        Args:
            method: 匹配方法 ('SGBM' 或 'BM')
            use_wls_filter: 是否使用WLS滤波改善视差图
            **kwargs: 匹配器参数
        """
        self.method = method
        self.stereo = None
        self.stereo_right = None
        self.use_wls_filter = use_wls_filter
        self.wls_filter = None
        self._init_stereo_matcher(**kwargs)

    def _init_stereo_matcher(self, **kwargs):
        """初始化立体匹配器"""
        if self.method == 'SGBM':
            # Semi-Global Block Matching 参数
            min_disp = kwargs.get('min_disp', 1)  # 参考项目使用1
            num_disp = kwargs.get('num_disp', 64)
            block_size = kwargs.get('block_size', 3)  # 参考项目使用3
            speckle_window_size = kwargs.get('speckle_window_size', 100)  # 参考项目使用100
            speckle_range = kwargs.get('speckle_range', 100)  # 参考项目使用100
            disp12_max_diff = kwargs.get('disp12_max_diff', -1)  # 参考项目使用-1
            uniqueness_ratio = kwargs.get('uniqueness_ratio', 10)  # 参考项目使用10
            pre_filter_cap = kwargs.get('pre_filter_cap', 1)  # 参考项目使用1

            # 计算图像通道数（用于P1/P2计算）
            img_channels = 3

            self.stereo = cv2.StereoSGBM_create(
                minDisparity=min_disp,
                numDisparities=num_disp,
                blockSize=block_size,
                P1=8 * img_channels * block_size ** 2,  # 参考项目公式
                P2=32 * img_channels * block_size ** 2,  # 参考项目公式
                disp12MaxDiff=disp12_max_diff,
                preFilterCap=pre_filter_cap,
                uniquenessRatio=uniqueness_ratio,
                speckleWindowSize=speckle_window_size,
                speckleRange=speckle_range,
                mode=cv2.STEREO_SGBM_MODE_HH  # 参考项目使用HH模式（最高质量）
            )

            # 如果使用WLS滤波，创建右视差匹配器
            if self.use_wls_filter:
                try:
                    self.stereo_right = cv2.ximgproc.createRightMatcher(self.stereo)
                    # 创建WLS滤波器
                    self.wls_filter = cv2.ximgproc.createDisparityWLSFilter(self.stereo)
                    # WLS参数
                    self.wls_filter.setLambda(8000.0)  # 平滑程度
                    self.wls_filter.setSigmaColor(1.5)  # 颜色敏感度
                except AttributeError:
                    print("  警告：OpenCV缺少ximgproc模块，WLS滤波已禁用")
                    print("  安装方法：pip install opencv-contrib-python")
                    self.use_wls_filter = False
                    self.stereo_right = None
                    self.wls_filter = None

            print(f"SGBM参数（低纹理优化）:")
            print(f"  blockSize: {block_size}")
            print(f"  numDisparities: {num_disp}")
            print(f"  mode: STEREO_SGBM_MODE_HH（最高质量）")
            print(f"  P1: {8 * img_channels * block_size ** 2}")
            print(f"  P2: {32 * img_channels * block_size ** 2}")
            print(f"  speckleWindowSize: {speckle_window_size}")
            print(f"  speckleRange: {speckle_range}")
            if self.use_wls_filter:
                print(f"  WLS滤波: 已启用（Lambda=8000, SigmaColor=1.5）")

        elif self.method == 'BM':
            # Block Matching 参数
            num_disp = kwargs.get('num_disp', 64)
            block_size = kwargs.get('block_size', 15)

            self.stereo = cv2.StereoBM_create(
                numDisparities=num_disp,
                blockSize=block_size
            )

    def compute_disparity(self, left_image, right_image):
        """
        计算视差图（支持WLS滤波）

        Args:
            left_image: 左图像（灰度或彩色）
            right_image: 右图像（灰度或彩色）

        Returns:
            disparity: 视差图（经过WLS滤波，如果启用）
            disparity_normalized: 归一化视差图（用于显示）
        """
        # 确保图像是灰度图
        if len(left_image.shape) == 3:
            left_gray = cv2.cvtColor(left_image, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_image, cv2.COLOR_BGR2GRAY)
        else:
            left_gray = left_image
            right_gray = right_image

        # 计算左视差
        disparity_left = self.stereo.compute(left_gray, right_gray)

        # 如果启用WLS滤波
        if self.use_wls_filter and self.stereo_right is not None:
            # 计算右视差
            disparity_right = self.stereo_right.compute(right_gray, left_gray)

            # 应用WLS滤波
            disparity = self.wls_filter.filter(
                disparity_left, left_gray, None, disparity_right
            )
        else:
            disparity = disparity_left

        # 归一化视差图用于显示
        disparity_normalized = cv2.normalize(
            disparity, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U
        )

        return disparity, disparity_normalized


class DepthCalculator:
    """
    深度计算器 - 基于视差计算深度
    """

    def __init__(self, focal_length, baseline, Q_matrix=None):
        """
        初始化深度计算器

        Args:
            focal_length: 相机焦距（像素）
            baseline: 基线距离（米）
            Q_matrix: Q矩阵（用于reprojectImageTo3D，推荐使用）
        """
        self.focal_length = focal_length
        self.baseline = baseline
        self.Q_matrix = Q_matrix
        self.use_reprojection = Q_matrix is not None

        if self.use_reprojection:
            print("使用reprojectImageTo3D方法（参考项目技术）")
        else:
            print("使用传统公式方法")

    def compute_depth_from_disparity(self, disparity):
        """
        从视差计算深度

        Args:
            disparity: 视差值

        Returns:
            depth: 深度值（米）
        """
        # 避免除以零
        disparity = np.where(disparity == 0, 0.1, disparity)

        # 深度计算公式: Z = (f * B) / d
        depth = (self.focal_length * self.baseline) / disparity

        return depth

    def compute_depth_map(self, disparity_map):
        """
        计算深度图

        Args:
            disparity_map: 视差图

        Returns:
            depth_map: 深度图
        """
        # 创建深度图
        depth_map = np.zeros_like(disparity_map, dtype=np.float32)

        # 计算每个像素的深度
        valid_pixels = disparity_map > 0
        depth_map[valid_pixels] = self.compute_depth_from_disparity(
            disparity_map[valid_pixels]
        )

        return depth_map

    def get_depth_at_point(self, disparity_map, x, y, window_size=20):
        """
        获取指定点的深度（支持reprojectImageTo3D或传统方法）

        Args:
            disparity_map: 视差图
            x, y: 像素坐标
            window_size: 窗口大小（默认20）

        Returns:
            depth: 深度值（米）
        """
        if 0 <= x < disparity_map.shape[1] and 0 <= y < disparity_map.shape[0]:
            # 使用reprojectImageTo3D方法（参考项目技术）
            if self.use_reprojection and self.Q_matrix is not None:
                # 计算3D坐标
                # reprojectImageTo3D输出单位取决于Q矩阵中baseline和focal_length的单位
                threeD = cv2.reprojectImageTo3D(disparity_map, self.Q_matrix, handleMissingValues=True)

                # OpenCV的Q矩阵通常输出的3D坐标单位与baseline相同
                # 我们的baseline是米，所以3D坐标应该已经是米
                # 但需要测试验证

                # 使用窗口提高稳定性
                half_window = window_size // 2
                y_start = max(0, y - half_window)
                y_end = min(disparity_map.shape[0], y + half_window + 1)
                x_start = max(0, x - half_window)
                x_end = min(disparity_map.shape[1], x + half_window + 1)

                # 收集窗口内的有效距离
                distances = []
                for py in range(y_start, y_end):
                    for px in range(x_start, x_end):
                        point_3d = threeD[py, px]
                        # 计算距离（先假设单位是米）
                        dist = np.sqrt(point_3d[0]**2 + point_3d[1]**2 + point_3d[2]**2)

                        # 调试：打印第一个有效点的原始值
                        if len(distances) == 0 and not np.isinf(dist) and not np.isnan(dist) and dist > 0:
                            print(f"[DEBUG] 第一个3D点: ({point_3d[0]:.2f}, {point_3d[1]:.2f}, {point_3d[2]:.2f}), 距离: {dist:.2f}")

                        # 过滤无效值（先用宽松范围）
                        if 0.01 <= dist <= 500.0 and not np.isinf(dist) and not np.isnan(dist):
                            distances.append(dist)

                if len(distances) > 10:
                    # 使用25-75百分位数过滤
                    q25 = np.percentile(distances, 25)
                    q75 = np.percentile(distances, 75)
                    filtered = [d for d in distances if q25 <= d <= q75]
                    if len(filtered) > 0:
                        median_dist = float(np.median(filtered))
                        print(f"[DEBUG] reprojectImageTo3D原始距离: {median_dist:.2f}m, 样本数: {len(filtered)}")
                        return median_dist

            # 传统方法（备用）
            else:
                half_window = window_size // 2
                y_start = max(0, y - half_window)
                y_end = min(disparity_map.shape[0], y + half_window + 1)
                x_start = max(0, x - half_window)
                x_end = min(disparity_map.shape[1], x + half_window + 1)

                window = disparity_map[y_start:y_end, x_start:x_end]
                valid_disparities = window[window > 0]

                if len(valid_disparities) > 10:
                    q25 = np.percentile(valid_disparities, 25)
                    q75 = np.percentile(valid_disparities, 75)
                    filtered = valid_disparities[(valid_disparities >= q25) & (valid_disparities <= q75)]

                    if len(filtered) > 0:
                        disparity_raw = np.median(filtered)
                    else:
                        disparity_raw = np.median(valid_disparities)

                    disparity = disparity_raw / 16.0

                    if disparity > 0.5:
                        depth = self.compute_depth_from_disparity(disparity)
                        if 0.3 <= depth <= 50.0:
                            return depth
        return None


class StereoDepthSystem:
    """
    双目测距系统 - 集成立体匹配和深度计算
    """

    def __init__(self, focal_length, baseline, Q_matrix=None, matcher_method='SGBM', **kwargs):
        """
        初始化双目测距系统

        Args:
            focal_length: 焦距
            baseline: 基线距离
            Q_matrix: Q矩阵（用于reprojectImageTo3D，推荐）
            matcher_method: 立体匹配方法
            **kwargs: 立体匹配器参数
        """
        self.stereo_matcher = StereoMatcher(method=matcher_method, **kwargs)
        self.depth_calculator = DepthCalculator(focal_length, baseline, Q_matrix)

    def process_stereo_pair(self, left_image, right_image):
        """
        处理立体图像对

        Args:
            left_image: 左图像
            right_image: 右图像

        Returns:
            results: 包含视差图和深度图的字典
        """
        # 计算视差
        disparity, disparity_normalized = self.stereo_matcher.compute_disparity(
            left_image, right_image
        )

        # 计算深度
        depth_map = self.depth_calculator.compute_depth_map(disparity)

        return {
            'disparity': disparity,
            'disparity_normalized': disparity_normalized,
            'depth_map': depth_map
        }

    def get_depth_at_coordinates(self, disparity_map, coordinates):
        """
        获取多个坐标点的深度

        Args:
            disparity_map: 视差图
            coordinates: 坐标列表 [(x1, y1), (x2, y2), ...]

        Returns:
            depths: 深度值列表
        """
        depths = []
        for x, y in coordinates:
            depth = self.depth_calculator.get_depth_at_point(disparity_map, x, y)
            depths.append(depth)
        return depths

# 使用示例
if __name__ == "__main__":
    # 示例参数（需要根据实际标定结果设置）
    focal_length = 1000  # 像素
    baseline = 0.1  # 米

    # 初始化测距系统
    stereo_system = StereoDepthSystem(focal_length, baseline)

    # 示例：处理立体图像对
    # left_img = cv2.imread("left.jpg")
    # right_img = cv2.imread("right.jpg")
    # results = stereo_system.process_stereo_pair(left_img, right_img)

    # 显示结果
    # cv2.imshow("Disparity", results['disparity_normalized'])
    # cv2.waitKey(0)
    # cv2.destroyAllWindows()