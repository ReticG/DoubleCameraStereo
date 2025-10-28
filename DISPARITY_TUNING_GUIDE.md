# 视差范围调优指南

## 当前问题

深度计算全部失败，原因：**视差范围512像素太大**

### 为什么512会失败？

1. **计算质量下降**：视差范围越大，SGBM匹配的搜索空间越大，容易出错
2. **纹理要求高**：大视差需要图像有丰富的纹理特征
3. **计算时间长**：可能超时或内存不足
4. **参数不匹配**：P1/P2等平滑参数需要调整

## 渐进式调优方案

### 方案1：保守配置（推荐先试）

测量范围：3.9m - 1000m

**修改 config/settings.yaml:**
```yaml
stereo:
  method: "SGBM"
  min_disparity: 0
  num_disparities: 256  # 从512降到256
  block_size: 11        # 增大块提高稳定性
  speckle_window_size: 200
  speckle_range: 32
```

**效果预期：**
- 可测量范围：3.9米到无限远
- 椅子2.4米：**超出范围**（需要392视差）
- 桶5.0米：可以测量（需要200视差）

### 方案2：中等配置

测量范围：2.6m - 1000m

**修改 config/settings.yaml:**
```yaml
stereo:
  method: "SGBM"
  min_disparity: 0
  num_disparities: 384  # 384像素
  block_size: 11
  speckle_window_size: 200
  speckle_range: 32
```

**效果预期：**
- 可测量范围：2.6米到无限远
- 椅子2.4米：接近边界（需要392视差）
- 桶5.0米：可以测量

### 方案3：激进配置（需要好的图像质量）

测量范围：2.0m - 1000m

**修改 config/settings.yaml:**
```yaml
stereo:
  method: "SGBM"
  min_disparity: 0
  num_disparities: 512
  block_size: 15        # 更大的块
  speckle_window_size: 100  # 降低去噪阈值
  speckle_range: 16
```

**同时修改 src/stereo/stereo_matcher.py 的P1/P2参数:**

找到第37-38行，修改为：
```python
P1=4 * 3 * block_size ** 2,   # 降低平滑惩罚
P2=16 * 3 * block_size ** 2,  # 降低平滑惩罚
```

## 立即行动：快速测试

### 步骤1：使用256配置测试

```yaml
# config/settings.yaml
stereo:
  num_disparities: 256
  block_size: 11
```

运行系统，看是否能测量到桶（5米）。

### 步骤2：如果256成功

逐步增加：256 → 320 → 384 → 448

每次增加64，测试是否仍能正常工作。

### 步骤3：找到临界点

找到能稳定工作的最大视差范围。

## 替代方案：使用BM算法

如果SGBM始终失败，可以尝试更快但质量较差的BM算法：

```yaml
stereo:
  method: "BM"
  num_disparities: 384
  block_size: 21  # BM需要更大的块
  speckle_window_size: 200
  speckle_range: 32
```

BM算法的优点：
- 速度快3-5倍
- 对大视差范围更稳定
- 缺点：精度稍差，噪点多

## 检查图像质量

视差计算失败也可能是图像问题：

### 检查清单

1. **光照**：是否太暗或太亮？
2. **纹理**：墙壁、地面是否有足够的纹理？
3. **同步**：两个摄像头是否同步？
4. **校正**：图像校正是否正确？

### 提高图像质量

1. 增加环境光照
2. 在测试区域放置有纹理的物体（如海报、书籍）
3. 确保摄像头参数一致（曝光、增益等）

## 诊断工具

运行视差调试工具查看实际情况：

```bash
python debug_disparity_realtime.py
```

这个工具会：
- 实时显示视差图
- 统计有效像素百分比
- 显示视差和深度范围
- 允许快速切换不同配置

按1-5键测试不同的视差范围（96/128/256/384/512）。

## 预期结果判断

### 好的视差图

- 有效像素 > 40%
- 视差值连续分布
- 物体轮廓清晰
- 深度值合理

### 差的视差图

- 有效像素 < 20%
- 大量黑色区域（无匹配）
- 噪点多
- 深度计算失败

## 最终建议

根据你的实际情况（椅子2.4m，桶5.0m），我建议：

**优先尝试：384像素配置**

```yaml
stereo:
  method: "SGBM"
  num_disparities: 384
  block_size: 11
  speckle_window_size: 200
  speckle_range: 32
```

这个配置：
- 可测量2.6米以上（略高于椅子2.4米）
- 性能和质量平衡
- 成功率较高

如果384仍然失败，降到256。
如果384成功，可以尝试增加到448或512。
