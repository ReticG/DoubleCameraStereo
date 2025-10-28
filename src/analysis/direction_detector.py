import numpy as np
from collections import deque

class DirectionDetector:
    """
    物体位移方向检测器
    """

    def __init__(self, min_points=3, direction_threshold=0.1):
        """
        初始化方向检测器

        Args:
            min_points: 最小轨迹点数
            direction_threshold: 方向变化阈值
        """
        self.min_points = min_points
        self.direction_threshold = direction_threshold

        # 存储物体轨迹 {object_id: deque of positions}
        self.object_trajectories = {}

    def update_trajectory(self, object_id, position):
        """
        更新物体轨迹

        Args:
            object_id: 物体ID
            position: 当前位置 (x, y)
        """
        if object_id not in self.object_trajectories:
            self.object_trajectories[object_id] = deque(maxlen=10)

        self.object_trajectories[object_id].append(position)

    def detect_movement_direction(self, object_id):
        """
        检测物体运动方向

        Args:
            object_id: 物体ID

        Returns:
            direction_category: 方向类别 ('left', 'right', 'up', 'down', 'stationary')
            direction_vector: 方向向量 (dx, dy)
            movement_magnitude: 运动幅度
        """
        if object_id not in self.object_trajectories:
            return 'stationary', (0, 0), 0.0

        trajectory = list(self.object_trajectories[object_id])

        if len(trajectory) < self.min_points:
            return 'stationary', (0, 0), 0.0

        # 计算整体位移向量
        start_pos = trajectory[0]
        end_pos = trajectory[-1]

        dx = end_pos[0] - start_pos[0]
        dy = end_pos[1] - start_pos[1]

        movement_magnitude = np.sqrt(dx**2 + dy**2)

        # 如果位移太小，认为是静止
        if movement_magnitude < self.direction_threshold:
            return 'stationary', (dx, dy), movement_magnitude

        # 计算主要运动方向
        direction_category = self._categorize_direction(dx, dy)

        return direction_category, (dx, dy), movement_magnitude

    def _categorize_direction(self, dx, dy):
        """
        将位移向量分类为方向类别

        Args:
            dx: x方向位移
            dy: y方向位移

        Returns:
            direction_category: 方向类别
        """
        # 计算角度（弧度）
        angle = np.arctan2(dy, dx)
        angle_deg = np.degrees(angle)

        # 分类方向
        if -45 <= angle_deg <= 45:
            return 'right'
        elif 45 < angle_deg <= 135:
            return 'down'
        elif angle_deg > 135 or angle_deg <= -135:
            return 'left'
        else:  # -135 < angle_deg < -45
            return 'up'

    def detect_turning(self, object_id):
        """
        检测物体是否在转弯

        Args:
            object_id: 物体ID

        Returns:
            is_turning: 是否在转弯
            turn_angle: 转弯角度（度）
        """
        if object_id not in self.object_trajectories:
            return False, 0.0

        trajectory = list(self.object_trajectories[object_id])

        if len(trajectory) < 3:
            return False, 0.0

        # 计算最近几个点的方向变化
        recent_points = trajectory[-3:]
        vectors = []

        for i in range(len(recent_points) - 1):
            dx = recent_points[i+1][0] - recent_points[i][0]
            dy = recent_points[i+1][1] - recent_points[i][1]
            vectors.append((dx, dy))

        if len(vectors) < 2:
            return False, 0.0

        # 计算方向向量之间的角度
        v1 = np.array(vectors[0])
        v2 = np.array(vectors[1])

        # 归一化向量
        v1_norm = v1 / (np.linalg.norm(v1) + 1e-8)
        v2_norm = v2 / (np.linalg.norm(v2) + 1e-8)

        # 计算夹角
        dot_product = np.dot(v1_norm, v2_norm)
        dot_product = np.clip(dot_product, -1.0, 1.0)  # 防止数值误差
        angle = np.degrees(np.arccos(dot_product))

        # 判断是否转弯（角度变化大于阈值）
        is_turning = angle > 30  # 30度阈值

        return is_turning, angle

    def predict_future_position(self, object_id, steps=1):
        """
        预测物体未来位置

        Args:
            object_id: 物体ID
            steps: 预测步数

        Returns:
            predicted_position: 预测位置 (x, y)
        """
        if object_id not in self.object_trajectories:
            return None

        trajectory = list(self.object_trajectories[object_id])

        if len(trajectory) < 2:
            return None

        # 简单线性预测
        recent_points = trajectory[-3:]  # 使用最近3个点

        if len(recent_points) < 2:
            return None

        # 计算平均位移
        displacements = []
        for i in range(len(recent_points) - 1):
            dx = recent_points[i+1][0] - recent_points[i][0]
            dy = recent_points[i+1][1] - recent_points[i][1]
            displacements.append((dx, dy))

        avg_dx = np.mean([d[0] for d in displacements])
        avg_dy = np.mean([d[1] for d in displacements])

        # 预测未来位置
        last_position = trajectory[-1]
        predicted_x = last_position[0] + avg_dx * steps
        predicted_y = last_position[1] + avg_dy * steps

        return (predicted_x, predicted_y)

    def get_trajectory_length(self, object_id):
        """获取物体轨迹长度"""
        if object_id not in self.object_trajectories:
            return 0
        return len(self.object_trajectories[object_id])

    def clear_trajectory(self, object_id=None):
        """
        清除物体轨迹

        Args:
            object_id: 物体ID，如果为None则清除所有
        """
        if object_id is None:
            self.object_trajectories.clear()
        elif object_id in self.object_trajectories:
            del self.object_trajectories[object_id]

# 使用示例
if __name__ == "__main__":
    # 初始化方向检测器
    direction_detector = DirectionDetector()

    # 模拟物体运动轨迹
    object_id = "car_1"

    # 向右移动
    positions = [(100, 200), (120, 200), (140, 200), (160, 200)]

    for pos in positions:
        direction_detector.update_trajectory(object_id, pos)

    # 检测方向
    direction, vector, magnitude = direction_detector.detect_movement_direction(object_id)
    print(f"Movement Direction: {direction}")
    print(f"Direction Vector: {vector}")
    print(f"Movement Magnitude: {magnitude:.2f}")

    # 检测是否转弯
    is_turning, turn_angle = direction_detector.detect_turning(object_id)
    print(f"Is Turning: {is_turning}, Turn Angle: {turn_angle:.1f}°")

    # 预测未来位置
    future_pos = direction_detector.predict_future_position(object_id, steps=1)
    print(f"Predicted Position: {future_pos}")