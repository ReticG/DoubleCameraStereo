# 故障排查指南

## 问题：系统运行但未检测到物体

### 症状
```
FPS: 1.8, 跟踪: 0个对象
FPS: 2.4, 跟踪: 0个对象
```

系统正常运行，但始终显示 `跟踪: 0个对象`。

---

## 快速诊断

### 方法1：使用检测测试脚本（推荐）

运行专门的测试脚本，使用超低阈值检测所有物体：

```bash
python test_detection.py
```

**这个脚本会：**
- 使用0.05超低阈值
- 检测所有80类物体（不限制person/boat）
- 显示原始图像（不预处理）
- 实时打印检测结果

**观察结果：**
- ✅ **检测到很多物体**：说明YOLO工作正常，需要调整主程序配置
- ⚠️ **检测到少量物体**：可能场景中确实没有person/boat
- ❌ **完全没检测到**：可能是摄像头画面问题或模型问题

---

### 方法2：使用调试配置启动

运行调试版本的主程序：

```bash
python start_maritime_debug.py
```

**调试配置特点：**
- 置信度阈值：0.05（超低）
- 检测类别：所有80类
- 图像预处理：全部禁用
- 其他功能：正常（跟踪、测距等）

---

## 常见原因和解决方案

### 原因1：置信度阈值太高

**当前配置：**
```yaml
confidence_threshold: 0.12
classes_to_detect: [0, 8]  # 只检测person和boat
```

**问题：**
- 远距离物体置信度可能低于0.12
- 场景中可能没有person或boat类别的物体

**解决方案：**

**选项A：降低阈值（推荐）**

编辑 `config/maritime_settings.yaml`：
```yaml
detection:
  confidence_threshold: 0.05  # 降低到0.05
```

**选项B：检测所有类别（临时测试）**

```yaml
detection:
  classes_to_detect: null  # null = 检测所有80类
```

**选项C：查看COCO所有类别**

如果场景中有其他物体（车、动物、家具等），可以添加：
```yaml
classes_to_detect: [0, 1, 2, 3, 8, 16, 17]
# 0=person, 1=bicycle, 2=car, 3=motorcycle,
# 8=boat, 16=dog, 17=horse
```

完整COCO类别列表：https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco.yaml

---

### 原因2：图像预处理太激进

**问题：**
海上场景的去雾、对比度增强可能在室内或陆地场景反而降低图像质量。

**解决方案：**

禁用图像预处理：

编辑 `config/maritime_settings.yaml`：
```yaml
image_preprocessing:
  enable_dehazing: false
  enable_contrast_enhancement: false
  enable_glare_reduction: false
```

或直接使用调试配置：
```bash
python start_maritime_debug.py
```

---

### 原因3：场景中确实没有目标物体

**检查方法：**

1. 查看摄像头画面是否清晰
2. 确认场景中有什么物体
3. 使用 `test_detection.py` 查看能检测到什么

**如果场景是室内/办公室：**

常见可检测物体：
- person (人)
- chair (椅子) - 类别ID 56
- laptop (笔记本电脑) - 类别ID 63
- cell phone (手机) - 类别ID 67
- bottle (瓶子) - 类别ID 39
- cup (杯子) - 类别ID 41

修改配置检测这些：
```yaml
classes_to_detect: [0, 39, 41, 56, 63, 67]
```

---

### 原因4：分辨率或处理问题

**当前处理分辨率：** 1280x720

**如果物体很小或很远：**

提高处理分辨率：
```yaml
performance:
  process_width: 1920   # 提高到全分辨率
  process_height: 1080
```

**警告：** 这会显著降低FPS（可能降到1 FPS以下）

---

## 调试步骤

### 步骤1：运行测试脚本

```bash
python test_detection.py
```

观察能检测到什么物体。

### 步骤2：分析结果

**情况A：检测到很多物体**
- 问题确认：阈值太高或类别过滤太严格
- 解决：降低阈值或扩大检测类别

**情况B：只检测到少量非目标物体**
- 问题确认：场景中没有person/boat
- 解决：添加场景中实际存在的物体类别

**情况C：完全没检测到**
- 问题确认：摄像头或图像问题
- 解决：检查摄像头连接、画面质量

### 步骤3：调整配置

根据步骤2的结果调整 `config/maritime_settings.yaml`

### 步骤4：重新运行

```bash
python start_maritime.py
```

观察是否检测到物体。

---

## 推荐配置

### 配置1：海上场景（原始）

```yaml
detection:
  model_path: "yolov8x.pt"
  confidence_threshold: 0.12
  classes_to_detect: [0, 8]  # person, boat

image_preprocessing:
  enable_dehazing: true
  enable_contrast_enhancement: true
  enable_glare_reduction: true
```

**适用：** 真实海上环境，有船只和人物

---

### 配置2：室内/陆地通用

```yaml
detection:
  model_path: "yolov8x.pt"
  confidence_threshold: 0.08
  classes_to_detect: null  # 所有类别

image_preprocessing:
  enable_dehazing: false
  enable_contrast_enhancement: false
  enable_glare_reduction: false
```

**适用：** 测试环境、室内场景

---

### 配置3：最大检测（调试用）

```yaml
detection:
  model_path: "yolov8x.pt"
  confidence_threshold: 0.05  # 超低
  classes_to_detect: null

image_preprocessing:
  enable_dehazing: false
  enable_contrast_enhancement: false
  enable_glare_reduction: false

performance:
  process_width: 1920   # 全分辨率
  process_height: 1080
  detection_interval: 1
```

**适用：** 调试、找问题

**警告：** FPS会很低

---

## 验证方法

### 1. 查看日志输出

正常检测时应该看到：
```
[OK] YOLOv8检测器初始化完成（模型: yolov8x.pt）
FPS: 2.4, 跟踪: 3个对象
```

### 2. 查看窗口标题

窗口应该显示：
```
Tracked: 3
```

### 3. 画面上的检测框

应该看到：
- 绿色边界框
- 跟踪ID
- 距离、速度、方向信息

---

## 仍然无法检测？

### 1. 保存测试帧

在 `test_detection.py` 运行时按 `s` 保存当前帧

检查保存的图像是否清晰、是否有物体

### 2. 尝试不同模型

```yaml
model_path: "yolov8n.pt"  # 尝试轻量模型
```

### 3. 检查YOLO版本

```bash
pip show ultralytics
```

确保版本 >= 8.0.0

### 4. 测试标准图像

下载一张包含人物的测试图片，直接用YOLO测试：

```python
from ultralytics import YOLO
model = YOLO('yolov8x.pt')
results = model('test_image.jpg')
results[0].show()
```

---

## 联系支持

如果以上方法都无效，请提供：
1. `test_detection.py` 的输出
2. 保存的测试帧图像
3. 摄像头型号和场景描述
4. 系统配置（GPU/CPU，内存等）

---

**快速检查清单：**
- [ ] 运行 `python test_detection.py`
- [ ] 降低置信度阈值到 0.05
- [ ] 禁用图像预处理
- [ ] 检测所有类别（不限制）
- [ ] 确认摄像头画面清晰
- [ ] 确认场景中有可检测物体
