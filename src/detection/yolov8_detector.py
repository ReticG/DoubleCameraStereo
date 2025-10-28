import torch
from ultralytics import YOLO
import cv2
import numpy as np

# 添加安全全局变量以解决PyTorch 2.6+兼容性问题
try:
    import ultralytics.nn.tasks
    import ultralytics.nn.modules
    import torch.nn.modules.container

    # 添加所有需要的安全全局变量
    torch.serialization.add_safe_globals([
        ultralytics.nn.tasks.DetectionModel,
        ultralytics.nn.modules.Conv,
        ultralytics.nn.modules.Bottleneck,
        ultralytics.nn.modules.C2f,
        ultralytics.nn.modules.SPPF,
        torch.nn.modules.container.Sequential,
        torch.nn.modules.conv.Conv2d,
        torch.nn.modules.batchnorm.BatchNorm2d,
        torch.nn.modules.activation.SiLU,
        torch.nn.modules.activation.ReLU,
        torch.nn.modules.pooling.MaxPool2d,
        torch.nn.modules.linear.Linear
    ])
    print("[INFO] 安全全局变量设置成功")
except Exception as e:
    print(f"[WARNING] 安全全局变量设置失败: {e}")

class YOLOv8Detector:
    """
    YOLOv8物体检测器
    """

    def __init__(self, model_path='yolov8n.pt', conf_threshold=0.5, iou_threshold=0.5, classes=None):
        """
        初始化YOLOv8检测器

        Args:
            model_path: YOLOv8模型路径
            conf_threshold: 置信度阈值
            iou_threshold: IOU阈值
            classes: 要检测的类别列表，None表示检测所有类别
        """
        # 方法：修补ultralytics的torch_safe_load函数
        from ultralytics.nn import tasks

        # 保存原始函数
        original_torch_safe_load = tasks.torch_safe_load

        def patched_torch_safe_load(file):
            """
            修补的torch_safe_load函数，使用weights_only=False
            """
            try:
                # 首先尝试使用weights_only=True
                return torch.load(file, map_location='cpu', weights_only=True), file
            except Exception:
                # 如果失败，使用weights_only=False
                print("[INFO] 使用weights_only=False加载YOLO模型")
                return torch.load(file, map_location='cpu', weights_only=False), file

        # 应用补丁
        tasks.torch_safe_load = patched_torch_safe_load

        try:
            self.model = YOLO(model_path)
            print("[INFO] YOLOv8检测器初始化成功")
        except Exception as e:
            print(f"[ERROR] YOLO模型加载失败: {e}")
            # 恢复原始函数
            tasks.torch_safe_load = original_torch_safe_load
            raise e

        # 恢复原始函数
        tasks.torch_safe_load = original_torch_safe_load

        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.classes = classes
        self.class_names = self.model.names

    def detect(self, image):
        """
        检测图像中的物体

        Args:
            image: 输入图像

        Returns:
            results: 检测结果列表，每个元素为[class_id, confidence, bbox]
        """
        # 运行YOLOv8推理
        results = self.model(
            image,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            classes=self.classes,  # 添加类别过滤
            verbose=False
        )

        detections = []

        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # 获取检测信息
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    bbox = box.xyxy[0].cpu().numpy()  # [x1, y1, x2, y2]

                    detections.append({
                        'class_id': class_id,
                        'class_name': self.class_names[class_id],
                        'confidence': confidence,
                        'bbox': bbox,
                        'center': self._get_bbox_center(bbox)
                    })

        return detections

    def _get_bbox_center(self, bbox):
        """计算边界框中心点"""
        x1, y1, x2, y2 = bbox
        center_x = (x1 + x2) / 2
        center_y = (y1 + y2) / 2
        return (center_x, center_y)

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
    # 初始化检测器
    detector = YOLOv8Detector()

    # 读取测试图像
    image = cv2.imread("test_image.jpg")

    if image is not None:
        # 进行检测
        detections = detector.detect(image)

        # 绘制检测结果
        result_image = detector.draw_detections(image, detections)

        # 显示结果
        cv2.imshow("YOLOv8 Detection", result_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

        # 打印检测结果
        for det in detections:
            print(f"{det['class_name']}: {det['confidence']:.2f} at {det['center']}")