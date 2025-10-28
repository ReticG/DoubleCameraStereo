"""
简单物体检测器
用于在没有复杂模型的情况下测试系统基本功能
"""

import cv2
import numpy as np

class SimpleDetector:
    """
    简单物体检测器
    使用OpenCV的背景减除和轮廓检测
    """

    def __init__(self, min_area=500, conf_threshold=0.5):
        """
        初始化简单检测器

        Args:
            min_area: 最小检测区域面积
            conf_threshold: 置信度阈值
        """
        self.min_area = min_area
        self.conf_threshold = conf_threshold
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=500, varThreshold=16, detectShadows=True
        )
        self.class_names = ['object']

    def detect(self, image):
        """
        检测图像中的移动物体

        Args:
            image: 输入图像

        Returns:
            detections: 检测结果列表
        """
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 应用背景减除
        fg_mask = self.background_subtractor.apply(gray)

        # 形态学操作去除噪声
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)

        # 查找轮廓
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detections = []

        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)

            if area > self.min_area:
                # 计算边界框
                x, y, w, h = cv2.boundingRect(contour)

                # 计算置信度（基于面积）
                confidence = min(area / (image.shape[0] * image.shape[1]) * 10, 1.0)

                if confidence > self.conf_threshold:
                    detections.append({
                        'class_id': 0,
                        'class_name': 'object',
                        'confidence': confidence,
                        'bbox': [x, y, x + w, y + h],
                        'center': (x + w/2, y + h/2)
                    })

        return detections

    def draw_detections(self, image, detections):
        """
        在图像上绘制检测结果

        Args:
            image: 原始图像
            detections: 检测结果列表

        Returns:
            image_with_detections: 绘制了检测结果的图像
        """
        image_copy = image.copy()

        for detection in detections:
            bbox = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']

            # 绘制边界框
            x1, y1, x2, y2 = map(int, bbox)
            cv2.rectangle(image_copy, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # 绘制标签
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            cv2.rectangle(image_copy, (x1, y1 - label_size[1] - 10),
                         (x1 + label_size[0], y1), (0, 255, 0), -1)
            cv2.putText(image_copy, label, (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)

            # 绘制中心点
            center_x, center_y = map(int, detection['center'])
            cv2.circle(image_copy, (center_x, center_y), 3, (255, 0, 0), -1)

        return image_copy

    def filter_detections_by_class(self, detections, class_names):
        """
        按类别过滤检测结果

        Args:
            detections: 检测结果列表
            class_names: 要保留的类别名称列表

        Returns:
            filtered_detections: 过滤后的检测结果
        """
        return [det for det in detections if det['class_name'] in class_names]


# 使用示例
if __name__ == "__main__":
    # 创建检测器
    detector = SimpleDetector()

    # 创建测试图像
    test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    # 进行检测
    detections = detector.detect(test_image)

    print(f"检测到 {len(detections)} 个物体")
    for det in detections:
        print(f"  {det['class_name']}: {det['confidence']:.2f} at {det['center']}")