# 测距问题快速修复指南

## 问题总结

经过详细诊断，发现了测距不准确的**根本原因**：

### 核心问题
**视差范围设置太小，导致系统无法准确测量近距离物体！**

- 当前系统视差范围：**96像素**（main.py硬编码）
- 测量2.4米物体需要：**417像素**
- 测量5.0米物体需要：**200像素**

结果：系统根本无法正确测量2-5米范围的物体！

## 快速修复步骤

### 第1步：修改 src/main.py

找到第147-153行，修改stereo_system的初始化：

**修改前：**
```python
self.stereo_system = StereoDepthSystem(
    focal_length=focal_length,
    baseline=baseline,
    matcher_method="SGBM",
    num_disp=96,  # ← 这里太小了！
    block_size=9
)
```

**修改后：**
```python
# 使用配置文件中的参数，不要硬编码
self.stereo_system = StereoDepthSystem(
    focal_length=focal_length,
    baseline=baseline,
    matcher_method=stereo_config.get('method', 'SGBM'),
    num_disp=stereo_config.get('num_disparities', 512),  # 从配置读取
    block_size=stereo_config.get('block_size', 9),       # 从配置读取
    speckle_window_size=stereo_config.get('speckle_window_size', 200),
    speckle_range=stereo_config.get('speckle_range', 32)
)
```

### 第2步：修改 config/settings.yaml

更新stereo配置：

**修改前：**
```yaml
stereo:
  method: "SGBM"
  min_disparity: 0
  num_disparities: 128  # 太小
  block_size: 7         # 太小
```

**修改后：**
```yaml
stereo:
  method: "SGBM"
  min_disparity: 0
  num_disparities: 512  # 增加到512，可测量2米以上
  block_size: 9         # 增加块大小提高稳定性
  speckle_window_size: 200
  speckle_range: 32
```

### 第3步：调整深度校准系数（暂时）

找到 src/main.py 第55行：

**修改前：**
```python
self.depth_calibration_factor = 1.655
```

**修改后：**
```python
# 暂时设为1.0，先观察修正视差后的原始测量值
self.depth_calibration_factor = 1.0
```

## 测试验证

1. 修改完成后，运行系统：
   ```bash
   python src/main.py
   ```

2. 测量已知距离的物体（如椅子2.4m，桶5.0m）

3. 观察新的测量结果

4. 如果仍有偏差，根据实际测量计算新的校准系数：
   ```
   新校准系数 = 实际距离 / 测量距离
   ```

## 预期改进

修正前：
- 椅子2.4m → 测量1.97m（误差18%）
- 桶5.0m → 测量2.39m（误差52%）

修正后（预期）：
- 椅子2.4m → 测量约2.2-2.5m（误差<10%）
- 桶5.0m → 测量约4.5-5.5m（误差<10%）

然后通过微调校准系数可进一步提高精度。

## 性能影响

视差范围从96增加到512，会影响性能：

- 计算时间增加：约5-6倍
- 原来30 FPS → 可能降到10-15 FPS

如果性能不可接受，可以折中：
- 384像素：测量范围2.6m-1000m，速度约15-20 FPS
- 256像素：测量范围3.9m-1000m，速度约20-25 FPS

## 如果仍有问题

修正后如果测距仍然不准，可能的原因：

1. **相机标定不准确** - 需要重新标定
2. **视差图质量差** - 检查：
   - 双摄像头同步性
   - 图像纹理是否丰富
   - 光照条件
3. **物体检测位置不准** - 使用更大的采样窗口

可以运行诊断脚本查看详情：
```bash
python diagnose_distance_accuracy.py
```

## 技术原理说明

### 为什么视差范围影响测距？

立体视觉公式：`Depth = (Focal_Length × Baseline) / Disparity`

- 焦距 = 1173.74像素
- 基线 = 0.853米
- 常数 = 1173.74 × 0.853 = 1001.32

测量近距离物体需要大视差：
- 1米物体：需要1001像素视差
- 2米物体：需要500像素视差
- 5米物体：需要200像素视差

当系统最大视差只有96时，只能准确测量：
- 最近距离 = 1001.32 / 96 = **10.4米**

所以2-5米的物体完全在有效测量范围之外！

### 为什么之前的校准系数无效？

校准系数1.655是基于错误的视差计算出来的"修正值"。当视差本身就不正确时，再怎么校准也无法得到准确结果。

必须先修正视差范围，然后重新测量校准。
