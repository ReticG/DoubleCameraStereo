"""
OpenCV DNN物体检测器
使用OpenCV的DNN模块进行物体检测，避免PyTorch兼容性问题
"""

import cv2
import numpy as np
import os

class OpenCVDetector:
    """
    OpenCV DNN物体检测器
    使用YOLOv4-tiny模型，轻量级且兼容性好
    """

    def __init__(self, model_path=None, conf_threshold=0.5, nms_threshold=0.4):
        """
        初始化OpenCV DNN检测器

        Args:
            model_path: 模型文件路径（可选，如不提供则使用默认配置）
            conf_threshold: 置信度阈值
            nms_threshold: 非极大值抑制阈值
        """
        self.conf_threshold = conf_threshold
        self.nms_threshold = nms_threshold

        # 如果没有提供模型路径，使用默认配置
        if model_path is None:
            # 使用COCO数据集的类别名称
            self.class_names = [
                'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck',
                'boat', 'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench',
                'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra',
                'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee',
                'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove',
                'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup',
                'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple', 'sandwich', 'orange',
                'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair', 'couch',
                'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse',
                'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink',
                'refrigerator', 'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier',
                'toothbrush'
            ]
            print("[INFO] 使用默认配置，需要下载YOLOv4-tiny模型")
            print("[INFO] 如需使用，请下载以下文件:")
            print("  权重: https://github.com/AlexeyAB/darknet/releases/download/darknet_yolo_v4_pre/yolov4-tiny.weights")
            print("  配置: https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg")
            print("  类别: https://raw.githubusercontent.com/pjreddie/darknet/master/data/coco.names")
            self.net = None
        else:
            # 加载模型
            self._load_model(model_path)

    def _load_model(self, model_path):
        """加载DNN模型"""
        try:
            # 假设模型路径包含权重文件、配置文件和类别文件
            weights_path = os.path.join(model_path, "yolov4-tiny.weights")
            config_path = os.path.join(model_path, "yolov4-tiny.cfg")
            names_path = os.path.join(model_path, "coco.names")

            # 加载网络
            self.net = cv2.dnn.readNet(weights_path, config_path)

            # 设置后端（优先使用CUDA）
            try:
                self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
                self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
                print("[INFO] 使用CUDA加速")
            except:
                self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
                self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
                print("[INFO] 使用CPU")

            # 加载类别名称
            with open(names_path, 'r') as f:
                self.class_names = f.read().strip().split('\n')

            # 获取输出层名称
            layer_names = self.net.getLayerNames()
            self.output_layers = [layer_names[i - 1] for i in self.net.getUnconnectedOutLayers()]

            print(f"[SUCCESS] 模型加载成功，共 {len(self.class_names)} 个类别")

        except Exception as e:
            print(f"[ERROR] 模型加载失败: {e}")
            self.net = None

    def detect(self, image):
        """
        检测图像中的物体

        Args:
            image: 输入图像

        Returns:
            detections: 检测结果列表
        """
        if self.net is None:
            print("[WARNING] 模型未加载，返回空检测结果")
            return []

        # 获取图像尺寸
        height, width = image.shape[:2]

        # 创建blob
        blob = cv2.dnn.blobFromImage(image, 1/255.0, (416, 416), swapRB=True, crop=False)
        self.net.setInput(blob)

        # 前向传播
        outputs = self.net.forward(self.output_layers)

        # 解析输出
        boxes = []
        confidences = []
        class_ids = []

        for output in outputs:
            for detection in output:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]

                if confidence > self.conf_threshold:
                    # 获取边界框坐标
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)

                    # 计算边界框坐标
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)

                    boxes.append([x, y, w, h])
                    confidences.append(float(confidence))
                    class_ids.append(class_id)

        # 应用非极大值抑制
        indices = cv2.dnn.NMSBoxes(boxes, confidences, self.conf_threshold, self.nms_threshold)

        detections = []
        if len(indices) > 0:
            for i in indices.flatten():
                x, y, w, h = boxes[i]
                confidence = confidences[i]
                class_id = class_ids[i]

                detections.append({
                    'class_id': class_id,
                    'class_name': self.class_names[class_id],
                    'confidence': confidence,
                    'bbox': [x, y, x + w, y + h],  # [x1, y1, x2, y2]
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
    detector = OpenCVDetector()

    # 创建测试图像
    test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    # 进行检测
    detections = detector.detect(test_image)

    print(f"检测到 {len(detections)} 个物体")
    for det in detections:
        print(f"  {det['class_name']}: {det['confidence']:.2f} at {det['center']}")