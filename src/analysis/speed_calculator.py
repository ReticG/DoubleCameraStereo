import numpy as np
import time
from collections import deque

class SpeedCalculator:
    """
    物体测速器 - 基于时间序列的位置变化计算速度
    """

    def __init__(self, max_history=10, fps=30):
        """
        初始化测速器

        Args:
            max_history: 最大历史记录数
            fps: 摄像头帧率
        """
        self.max_history = max_history
        self.fps = fps
        self.time_interval = 1.0 / fps

        # 存储物体历史位置 {object_id: deque of (timestamp, position, depth)}
        self.object_history = {}

    def update_object_position(self, object_id, position, depth, timestamp=None):
        """
        更新物体位置

        Args:
            object_id: 物体ID
            position: 物体位置 (x, y) 像素坐标
            depth: 物体深度（米）
            timestamp: 时间戳，如果为None则使用当前时间
        """
        if timestamp is None:
            timestamp = time.time()

        if object_id not in self.object_history:
            self.object_history[object_id] = deque(maxlen=self.max_history)

        # 添加新位置记录
        self.object_history[object_id].append((timestamp, position, depth))

    def calculate_speed(self, object_id):
        """
        计算物体速度

        Args:
            object_id: 物体ID

        Returns:
            speed_2d: 2D平面速度（像素/秒）
            speed_3d: 3D空间速度（米/秒）
            direction: 运动方向（弧度）
        """
        if object_id not in self.object_history or len(self.object_history[object_id]) < 2:
            return 0.0, 0.0, 0.0

        history = self.object_history[object_id]

        # 获取最新的两个位置点
        (t1, pos1, depth1) = history[-1]
        (t2, pos2, depth2) = history[-2]

        # 计算时间差
        time_diff = t1 - t2
        if time_diff <= 0:
            return 0.0, 0.0, 0.0

        # 计算2D位移（像素）
        dx_pixels = pos1[0] - pos2[0]
        dy_pixels = pos1[1] - pos2[1]
        distance_2d_pixels = np.sqrt(dx_pixels**2 + dy_pixels**2)

        # 计算2D速度（像素/秒）
        speed_2d = distance_2d_pixels / time_diff

        # 计算3D位移（米）
        # 假设像素到米的转换需要相机内参，这里简化处理
        # 实际应用中需要根据相机参数和深度信息计算
        avg_depth = (depth1 + depth2) / 2

        # 简化的3D位移计算（需要根据实际相机参数调整）
        dx_meters = dx_pixels * avg_depth / 1000  # 简化转换
        dy_meters = dy_pixels * avg_depth / 1000
        dz_meters = depth1 - depth2

        distance_3d = np.sqrt(dx_meters**2 + dy_meters**2 + dz_meters**2)

        # 计算3D速度（米/秒）
        speed_3d = distance_3d / time_diff

        # 计算运动方向（2D平面）
        direction = np.arctan2(dy_pixels, dx_pixels)

        return speed_2d, speed_3d, direction

    def calculate_average_speed(self, object_id, window_size=5):
        """
        计算平均速度（滑动窗口）

        Args:
            object_id: 物体ID
            window_size: 窗口大小

        Returns:
            avg_speed_2d: 平均2D速度
            avg_speed_3d: 平均3D速度
        """
        if object_id not in self.object_history or len(self.object_history[object_id]) < 2:
            return 0.0, 0.0

        history = list(self.object_history[object_id])
        window_size = min(window_size, len(history) - 1)

        speeds_2d = []
        speeds_3d = []

        for i in range(len(history) - window_size, len(history) - 1):
            speed_2d, speed_3d, _ = self.calculate_speed_from_pair(
                history[i], history[i+1]
            )
            speeds_2d.append(speed_2d)
            speeds_3d.append(speed_3d)

        avg_speed_2d = np.mean(speeds_2d) if speeds_2d else 0.0
        avg_speed_3d = np.mean(speeds_3d) if speeds_3d else 0.0

        return avg_speed_2d, avg_speed_3d

    def calculate_speed_from_pair(self, point1, point2):
        """
        从两个点计算速度

        Args:
            point1: (timestamp1, position1, depth1)
            point2: (timestamp2, position2, depth2)

        Returns:
            speed_2d, speed_3d, direction
        """
        t1, pos1, depth1 = point1
        t2, pos2, depth2 = point2

        time_diff = t1 - t2
        if time_diff <= 0:
            return 0.0, 0.0, 0.0

        # 2D位移和速度
        dx_pixels = pos1[0] - pos2[0]
        dy_pixels = pos1[1] - pos2[1]
        distance_2d_pixels = np.sqrt(dx_pixels**2 + dy_pixels**2)
        speed_2d = distance_2d_pixels / time_diff

        # 3D位移和速度
        avg_depth = (depth1 + depth2) / 2
        dx_meters = dx_pixels * avg_depth / 1000
        dy_meters = dy_pixels * avg_depth / 1000
        dz_meters = depth1 - depth2
        distance_3d = np.sqrt(dx_meters**2 + dy_meters**2 + dz_meters**2)
        speed_3d = distance_3d / time_diff

        # 方向
        direction = np.arctan2(dy_pixels, dx_pixels)

        return speed_2d, speed_3d, direction

    def clear_object_history(self, object_id=None):
        """
        清除物体历史记录

        Args:
            object_id: 物体ID，如果为None则清除所有
        """
        if object_id is None:
            self.object_history.clear()
        elif object_id in self.object_history:
            del self.object_history[object_id]

    def get_object_count(self):
        """获取跟踪的物体数量"""
        return len(self.object_history)

# 使用示例
if __name__ == "__main__":
    # 初始化测速器
    speed_calculator = SpeedCalculator(fps=30)

    # 模拟物体运动
    object_id = "car_1"
    positions = [(100, 200), (110, 205), (120, 210), (130, 215)]
    depths = [5.0, 5.1, 5.2, 5.3]  # 米

    for i, (pos, depth) in enumerate(zip(positions, depths)):
        speed_calculator.update_object_position(object_id, pos, depth)

        if i >= 1:
            speed_2d, speed_3d, direction = speed_calculator.calculate_speed(object_id)
            print(f"Frame {i}: 2D Speed = {speed_2d:.2f} px/s, "
                  f"3D Speed = {speed_3d:.2f} m/s, "
                  f"Direction = {np.degrees(direction):.1f}°")