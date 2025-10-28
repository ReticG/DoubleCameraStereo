# 迁移参考项目并修改硬件参数的可行性分析

## 方案：使用参考项目代码 + 替换为您的标定数据

### 需要修改的参数

**参考项目原始参数：**
```python
# 基线
T = np.array([-120.3559901, -0.188953775, -0.662073075])  # 基线约120mm

# 焦距
left_camera_matrix = np.array([[516.5066236, ...], ...])  # 焦距约516px

# 视差范围
numDisparities = 64
```

**改为您的参数：**
```python
# 从您的 stereo_calibration.yaml 中
baseline = 0.853108  # 853mm
focal_length = 1173.737653  # 1173px

# 需要的视差范围（这是关键）
numDisparities = ???  # 这个需要计算
```

### 计算您需要的 numDisparities

**测量目标：**
- 椅子：2.4m
- 桶：5.0m

**计算公式：** disparity = (focal_length × baseline) / distance

```
测量 2.4m：
disparity = (1173 × 0.853) / 2.4 = 416.6 像素

测量 5.0m：
disparity = (1173 × 0.853) / 5.0 = 200.1 像素

结论：需要 numDisparities ≥ 432（取整到16倍数 = 448 或 512）
```

### 问题：您之前已经测试过大视差范围

**之前的测试结果：**
- numDisparities = 384 → ❌ 全部计算失败
- numDisparities = 448 → ❌ 全部计算失败
- numDisparities = 512 → ❌ 全部计算失败
- numDisparities = 256 → ✓ 部分成功（只能测5m，测不到2.4m）

**原因分析：**
不是代码问题，而是 **SGBM算法的物理极限**：
- 视差范围越大，匹配难度呈指数级增长
- 在大视差下，需要图像有极高的质量和纹理
- 您的硬件（长基线853mm）天然需要更大的视差范围

### 参考项目为什么能用小视差？

**核心差异：**

| 项目 | 基线 | 焦距 | 测量1m需要的视差 | numDisparities |
|------|------|------|-----------------|----------------|
| 参考项目 | 120mm | 516px | 61.9 px | 64 (足够) |
| 您的系统 | 853mm | 1173px | 1000.6 px | 需要1008! |

**结论：** 参考项目能用64视差是因为他们的短基线(120mm)，这是硬件物理决定的。

## 但仍然值得尝试的优化

虽然直接替换参数会遇到同样的大视差问题，但参考项目有一些**其他技术细节**值得借鉴：

### 1. 使用 reprojectImageTo3D（推荐尝试）

**参考项目的方法：**
```python
# 计算Q矩阵
R1, R2, P1, P2, Q, validPixROI1, validPixROI2 = cv2.stereoRectify(
    left_camera_matrix, left_distortion,
    right_camera_matrix, right_distortion,
    size, R, T
)

# 计算3D坐标
threeD = cv2.reprojectImageTo3D(disparity, Q, handleMissingValues=True)
threeD = threeD * 16  # 深度图是16位定点数

# 计算距离
distance = math.sqrt(threeD[y][x][0]**2 + threeD[y][x][1]**2 + threeD[y][x][2]**2)
distance = distance / 1000.0  # mm -> m
```

**优势：**
- 更标准的立体视觉流程
- handleMissingValues 更好地处理无效区域
- 可能对边缘情况处理更好

### 2. 更优的SGBM参数组合

**参考项目：**
```python
blockSize = 3  # 极小的块
mode = cv2.STEREO_SGBM_MODE_HH  # 最高质量模式
speckleWindowSize = 100  # 激进去噪
speckleRange = 100
```

**可以测试的组合：**
```python
# 针对大视差优化
numDisparities = 256  # 能测5m以上
blockSize = 3         # 借鉴参考项目
mode = STEREO_SGBM_MODE_HH  # 借鉴参考项目
P1 = 8 * 3 * 3 * 3 = 216
P2 = 32 * 3 * 3 * 3 = 864
speckleWindowSize = 100  # 借鉴参考项目
speckleRange = 100       # 借鉴参考项目
```

### 3. 完整的畸变校正流程

参考项目使用完整的remap流程：
```python
left_map1, left_map2 = cv2.initUndistortRectifyMap(
    left_camera_matrix, left_distortion, R1, P1, size, cv2.CV_16SC2
)
right_map1, right_map2 = cv2.initUndistortRectifyMap(
    right_camera_matrix, right_distortion, R2, P2, size, cv2.CV_16SC2
)

img1_rectified = cv2.remap(imgL, left_map1, left_map2, cv2.INTER_LINEAR)
img2_rectified = cv2.remap(imgR, right_map1, right_map2, cv2.INTER_LINEAR)
```

检查您的系统是否也是这样做的。

## 实际可行的迁移方案

### 方案A：借鉴技术 + 保持可行的视差范围（推荐）

```python
# 使用您的标定数据
baseline = 0.853108
focal_length = 1173.737653
# ... 完整的标定矩阵 ...

# 借鉴参考项目的参数（调整到可行范围）
numDisparities = 256  # 不是64，因为硬件不同
blockSize = 3         # 借鉴
mode = STEREO_SGBM_MODE_HH  # 借鉴

# 使用参考项目的计算方法
threeD = cv2.reprojectImageTo3D(disparity, Q, handleMissingValues=True)
threeD = threeD * 16
distance = math.sqrt(threeD[y][x][0]**2 + threeD[y][x][1]**2 + threeD[y][x][2]**2) / 1000.0
```

**预期效果：**
- 可以测量 5m 以上的物体（桶 ✓）
- 无法测量 2.4m 的物体（椅子 ✗）
- 但稳定性和质量可能提升

### 方案B：强行尝试大视差 + 参考项目优化（实验性）

```python
numDisparities = 512  # 强行测试
blockSize = 3
mode = STEREO_SGBM_MODE_HH
P1 = 8 * 3 * blockSize**2  # 调整为小值
P2 = 32 * 3 * blockSize**2
uniquenessRatio = 10
speckleWindowSize = 100
speckleRange = 100
```

**可能结果：**
- 大概率还是失败（之前测试过）
- 但值得用参考项目的其他优化再试一次
- 如果图像质量足够好，可能会有改善

## 建议的实施步骤

1. **先测试技术迁移（方案A）**
   - 保持numDisparities=256（已知可行）
   - 改用reprojectImageTo3D方法
   - 使用参考项目的blockSize=3和mode=HH
   - 看质量是否提升

2. **如果方案A成功且质量好**
   - 再尝试增加到numDisparities=384
   - 然后448，最后512
   - 逐步测试极限

3. **同时改善环境**
   - 增加光照
   - 增加场景纹理
   - 确保相机对焦清晰

## 结论

**直接答案：**
可以把硬件数据全改成您的基线，但会遇到和之前一样的问题：

- ✅ 技术上可以改
- ✅ 可以借鉴他们的优化技术
- ❌ 但仍然需要大视差范围（448-512）
- ❌ 这在您的硬件上之前已经失败了

**更好的方案：**
借鉴他们的**技术方法**（reprojectImageTo3D、blockSize=3、mode=HH等），但使用**可行的视差范围**（256），看能否提升当前的测量质量。

**要不要试？**
值得试！我可以帮您创建一个测试版本，结合参考项目的技术优化。
