"""
多目标跟踪模块
实现ByteTrack风格的跟踪算法，适用于海上多目标场景
"""

import numpy as np
from collections import OrderedDict
import time


class TrackState:
    """跟踪状态枚举"""
    New = 0
    Tracked = 1
    Lost = 2
    Removed = 3


class Track:
    """
    单个跟踪对象
    """
    _next_id = 1  # 全局ID计数器

    def __init__(self, detection, track_id=None):
        """
        初始化跟踪对象

        Args:
            detection: 检测结果字典
            track_id: 跟踪ID（如果为None则自动分配）
        """
        if track_id is None:
            self.track_id = Track._next_id
            Track._next_id += 1
        else:
            self.track_id = track_id

        self.bbox = detection['bbox']
        self.class_id = detection['class_id']
        self.class_name = detection['class_name']
        self.confidence = detection['confidence']
        self.center = detection['center']

        # 跟踪状态
        self.state = TrackState.New
        self.frame_count = 1  # 存在帧数
        self.time_since_update = 0  # 未更新帧数

        # 历史信息
        self.position_history = [self.center]
        self.bbox_history = [self.bbox]
        self.depth_history = []
        self.speed_history = []

        # 时间戳
        self.start_time = time.time()
        self.last_update_time = self.start_time

    def update(self, detection):
        """
        更新跟踪对象

        Args:
            detection: 新的检测结果
        """
        self.bbox = detection['bbox']
        self.confidence = detection['confidence']
        self.center = detection['center']

        # 更新历史
        self.position_history.append(self.center)
        self.bbox_history.append(self.bbox)

        # 保持历史记录大小
        max_history = 30
        if len(self.position_history) > max_history:
            self.position_history.pop(0)
            self.bbox_history.pop(0)

        # 更新状态
        self.state = TrackState.Tracked
        self.time_since_update = 0
        self.frame_count += 1
        self.last_update_time = time.time()

    def mark_missed(self):
        """标记为丢失"""
        self.time_since_update += 1
        if self.state == TrackState.Tracked:
            self.state = TrackState.Lost

    def mark_removed(self):
        """标记为删除"""
        self.state = TrackState.Removed

    def get_current_bbox(self):
        """获取当前边界框"""
        return self.bbox

    def get_center(self):
        """获取当前中心点"""
        return self.center

    def is_active(self):
        """是否为活跃跟踪"""
        return self.state == TrackState.Tracked

    def get_age(self):
        """获取跟踪年龄（秒）"""
        return time.time() - self.start_time


class MultiObjectTracker:
    """
    多目标跟踪器 - ByteTrack风格
    """

    def __init__(self, config=None):
        """
        初始化跟踪器

        Args:
            config: 配置字典
        """
        if config is None:
            config = {}

        # 跟踪参数
        self.track_buffer = config.get('track_buffer', 30)  # 跟踪缓冲帧数
        self.match_threshold = config.get('match_threshold', 0.8)  # 匹配阈值
        self.min_box_area = config.get('min_box_area', 100)  # 最小检测框面积

        # 高低置信度阈值
        self.high_conf_threshold = config.get('high_conf_threshold', 0.5)
        self.low_conf_threshold = config.get('low_conf_threshold', 0.1)

        # 跟踪对象列表
        self.tracks = []  # 活跃的跟踪
        self.lost_tracks = []  # 丢失的跟踪
        self.removed_tracks = []  # 已删除的跟踪

        # 帧计数
        self.frame_id = 0

        print(f"[MultiObjectTracker] 初始化完成")
        print(f"  跟踪缓冲: {self.track_buffer} 帧")
        print(f"  匹配阈值: {self.match_threshold}")

    def update(self, detections):
        """
        更新跟踪器

        Args:
            detections: 检测结果列表

        Returns:
            tracked_objects: 跟踪结果列表
        """
        self.frame_id += 1

        # 过滤小目标
        detections = self._filter_small_detections(detections)

        # 分离高低置信度检测
        high_conf_dets = [d for d in detections if d['confidence'] >= self.high_conf_threshold]
        low_conf_dets = [d for d in detections if self.low_conf_threshold <= d['confidence'] < self.high_conf_threshold]

        # 第一步：高置信度检测与已跟踪对象匹配
        unmatched_tracks = []
        unmatched_dets = []
        matched_pairs = []

        if len(self.tracks) > 0 and len(high_conf_dets) > 0:
            matched_pairs, unmatched_tracks, unmatched_dets = self._match_detections_to_tracks(
                high_conf_dets, self.tracks
            )
        else:
            unmatched_tracks = list(range(len(self.tracks)))
            unmatched_dets = list(range(len(high_conf_dets)))

        # 更新匹配的跟踪
        for track_idx, det_idx in matched_pairs:
            self.tracks[track_idx].update(high_conf_dets[det_idx])

        # 第二步：低置信度检测与未匹配的跟踪匹配
        if len(low_conf_dets) > 0 and len(unmatched_tracks) > 0:
            unmatched_tracks_objs = [self.tracks[i] for i in unmatched_tracks]
            matched_pairs_low, unmatched_tracks_low, _ = self._match_detections_to_tracks(
                low_conf_dets, unmatched_tracks_objs
            )

            # 更新匹配的跟踪
            for track_idx, det_idx in matched_pairs_low:
                original_idx = unmatched_tracks[track_idx]
                self.tracks[original_idx].update(low_conf_dets[det_idx])
                unmatched_tracks.remove(original_idx)

        # 处理未匹配的跟踪
        for track_idx in unmatched_tracks:
            self.tracks[track_idx].mark_missed()

        # 创建新的跟踪
        for det_idx in unmatched_dets:
            if high_conf_dets[det_idx]['confidence'] >= self.high_conf_threshold:
                new_track = Track(high_conf_dets[det_idx])
                self.tracks.append(new_track)

        # 移除长时间未更新的跟踪
        self._remove_lost_tracks()

        # 返回活跃的跟踪对象
        return self._get_tracked_objects()

    def _filter_small_detections(self, detections):
        """
        过滤小目标

        Args:
            detections: 检测结果列表

        Returns:
            filtered_detections: 过滤后的检测结果
        """
        filtered = []
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            area = (x2 - x1) * (y2 - y1)
            if area >= self.min_box_area:
                filtered.append(det)
        return filtered

    def _match_detections_to_tracks(self, detections, tracks):
        """
        匹配检测与跟踪

        Args:
            detections: 检测结果列表
            tracks: 跟踪对象列表

        Returns:
            matched_pairs: 匹配对 [(track_idx, det_idx), ...]
            unmatched_tracks: 未匹配的跟踪索引
            unmatched_detections: 未匹配的检测索引
        """
        if len(tracks) == 0:
            return [], [], list(range(len(detections)))

        if len(detections) == 0:
            return [], list(range(len(tracks))), []

        # 计算IoU矩阵
        iou_matrix = np.zeros((len(tracks), len(detections)))
        for i, track in enumerate(tracks):
            for j, det in enumerate(detections):
                iou_matrix[i, j] = self._calculate_iou(track.get_current_bbox(), det['bbox'])

        # 贪婪匹配
        matched_pairs = []
        unmatched_tracks = list(range(len(tracks)))
        unmatched_detections = list(range(len(detections)))

        # 按IoU从大到小排序
        matches = []
        for i in range(len(tracks)):
            for j in range(len(detections)):
                if iou_matrix[i, j] >= self.match_threshold:
                    matches.append((i, j, iou_matrix[i, j]))

        matches = sorted(matches, key=lambda x: x[2], reverse=True)

        # 匹配
        matched_track_indices = set()
        matched_det_indices = set()

        for track_idx, det_idx, iou in matches:
            if track_idx not in matched_track_indices and det_idx not in matched_det_indices:
                # 类别一致性检查
                if tracks[track_idx].class_id == detections[det_idx]['class_id']:
                    matched_pairs.append((track_idx, det_idx))
                    matched_track_indices.add(track_idx)
                    matched_det_indices.add(det_idx)

        # 更新未匹配列表
        unmatched_tracks = [i for i in unmatched_tracks if i not in matched_track_indices]
        unmatched_detections = [j for j in unmatched_detections if j not in matched_det_indices]

        return matched_pairs, unmatched_tracks, unmatched_detections

    def _calculate_iou(self, bbox1, bbox2):
        """
        计算两个边界框的IoU

        Args:
            bbox1: 边界框1 [x1, y1, x2, y2]
            bbox2: 边界框2 [x1, y1, x2, y2]

        Returns:
            iou: IoU值
        """
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2

        # 计算交集
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)

        if x2_i < x1_i or y2_i < y1_i:
            return 0.0

        intersection = (x2_i - x1_i) * (y2_i - y1_i)

        # 计算并集
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection

        if union <= 0:
            return 0.0

        return intersection / union

    def _remove_lost_tracks(self):
        """移除长时间丢失的跟踪"""
        # 移动到lost_tracks
        for track in self.tracks:
            if track.time_since_update > self.track_buffer:
                track.mark_removed()
                self.removed_tracks.append(track)

        # 保留活跃的跟踪
        self.tracks = [t for t in self.tracks if t.state != TrackState.Removed]

        # 清理removed_tracks（保持最近1000个）
        if len(self.removed_tracks) > 1000:
            self.removed_tracks = self.removed_tracks[-1000:]

    def _get_tracked_objects(self):
        """
        获取当前活跃的跟踪对象

        Returns:
            tracked_objects: 跟踪对象列表
        """
        tracked_objects = []

        for track in self.tracks:
            if track.is_active() or track.state == TrackState.New:
                obj = {
                    'track_id': track.track_id,
                    'bbox': track.bbox,
                    'center': track.center,
                    'class_id': track.class_id,
                    'class_name': track.class_name,
                    'confidence': track.confidence,
                    'frame_count': track.frame_count,
                    'age': track.get_age()
                }
                tracked_objects.append(obj)

        return tracked_objects

    def reset(self):
        """重置跟踪器"""
        self.tracks = []
        self.lost_tracks = []
        self.removed_tracks = []
        self.frame_id = 0
        Track._next_id = 1


# 测试代码
if __name__ == "__main__":
    # 创建跟踪器
    config = {
        'track_buffer': 30,
        'match_threshold': 0.8,
        'min_box_area': 100
    }

    tracker = MultiObjectTracker(config)

    # 模拟检测结果
    detections = [
        {
            'bbox': [100, 100, 200, 200],
            'class_id': 0,
            'class_name': 'person',
            'confidence': 0.9,
            'center': (150, 150)
        },
        {
            'bbox': [300, 300, 400, 400],
            'class_id': 8,
            'class_name': 'boat',
            'confidence': 0.85,
            'center': (350, 350)
        }
    ]

    # 更新跟踪器
    tracked_objects = tracker.update(detections)

    print(f"跟踪到 {len(tracked_objects)} 个对象:")
    for obj in tracked_objects:
        print(f"  ID:{obj['track_id']}, 类别:{obj['class_name']}, 置信度:{obj['confidence']:.2f}")

    print("MultiObjectTracker 模块已准备就绪")
