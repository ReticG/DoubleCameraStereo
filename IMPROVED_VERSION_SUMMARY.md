# 改进版本总结 - 借鉴参考项目技术

## 完成的改进

### 1. 核心技术改进

#### 1.1 使用 reprojectImageTo3D 方法（参考项目核心技术）

**改进位置：** `src/stereo/stereo_matcher.py` - DepthCalculator类

**改进内容：**
- 新增 Q_matrix 参数支持
- 实现 reprojectImageTo3D 深度计算方法
- 自动使用 Q 矩阵重投影（handleMissingValues=True）
- 保留传统方法作为备用

**优势：**
```python
# 参考项目方法（更标准、更稳健）
threeD = cv2.reprojectImageTo3D(disparity, Q, handleMissingValues=True)
threeD = threeD * 16  # 视差图16位定点数
distance = sqrt(x² + y² + z²) / 1000  # mm -> m

# vs 传统方法
depth = (focal_length * baseline) / disparity
```

#### 1.2 SGBM 参数优化（完全借鉴参考项目）

**改进位置：** `src/stereo/stereo_matcher.py` - _init_stereo_matcher方法

**参考项目参数：**
```python
blockSize = 3                    # 更小的块 → 更精细的细节
mode = STEREO_SGBM_MODE_HH       # 最高质量模式
minDisparity = 1                 # 参考项目设置
P1 = 8 * 3 * blockSize²          # 参考项目公式
P2 = 32 * 3 * blockSize²         # 参考项目公式
speckleWindowSize = 100          # 激进去噪
speckleRange = 100               # 激进去噪
disp12MaxDiff = -1               # 禁用左右一致性检查
uniquenessRatio = 10             # 降低唯一性要求
preFilterCap = 1                 # 预滤波上限
```

**对比您之前的配置：**
| 参数 | 之前 | 现在（参考项目） | 改进点 |
|------|------|-----------------|--------|
| blockSize | 7-11 | 3 | 更精细，更多细节 |
| mode | SGBM_3WAY | HH | 最高质量 |
| speckleWindowSize | 50 | 100 | 更激进去噪 |
| speckleRange | 32 | 100 | 更激进去噪 |
| uniquenessRatio | 15 | 10 | 降低要求 |

#### 1.3 Q 矩阵自动获取和更新

**改进位置：**
- `src/camera/calibration.py` - 保存和提供 Q 矩阵
- `src/main.py` - 第一帧后自动获取并更新

**流程：**
1. `calibration.rectify_stereo()` 时计算并缓存 Q 矩阵
2. `main.py` 第一帧后调用 `get_Q_matrix()` 获取
3. 自动更新到 `stereo_system.depth_calculator`
4. 切换到 reprojectImageTo3D 模式

### 2. 配置文件更新

**改进位置：** `config/settings.yaml`

```yaml
stereo:
  method: "SGBM"
  min_disparity: 1          # 参考项目
  num_disparities: 256      # 可测5m以上
  block_size: 3             # 参考项目
  speckle_window_size: 100  # 参考项目
  speckle_range: 100        # 参考项目
  disp12_max_diff: -1       # 参考项目
  uniqueness_ratio: 10      # 参考项目
  pre_filter_cap: 1         # 参考项目
```

## 关于测量范围

### MATLAB标定信息很重要！

您提到："MATLAB标定显示1.2m到3.6m都很精确"

这说明：
1. **硬件能力充足** - 可以测近距离
2. **标定数据准确** - 不是标定问题
3. **问题在SGBM参数** - 需要优化配置

### 当前配置（numDisparities=256）

**测量范围：**
```
最小距离 = (1173 × 0.853) / 256 = 3.9m
最大距离 = (1173 × 0.853) / 1 = 1000m
```

**适合测量：**
- ✓ 5m的桶（视差200px）
- ✗ 2.4m的椅子（需要417px视差，超出范围）

### 进阶测试建议

既然MATLAB能测1.2m-3.6m，我们可以尝试更大的 numDisparities：

#### 测试序列：

**测试1：当前配置（保守，质量优先）**
```yaml
num_disparities: 256
```
- 目标：验证参考项目技术能否提升5m测量的稳定性和精度
- 预期：桶测量更准确更稳定

**测试2：增加到384（中等）**
```yaml
num_disparities: 384
```
- 测量范围：2.6m - 1000m
- 目标：看能否测到2.4m的椅子
- 配合参考项目优化，可能成功

**测试3：增加到448（进取）**
```yaml
num_disparities: 448
```
- 测量范围：2.2m - 1000m
- 目标：完全覆盖2.4m和5m
- 之前失败，但现在有了参考项目的优化

**测试4：最大512（极限测试）**
```yaml
num_disparities: 512
```
- 测量范围：1.9m - 1000m
- 目标：看极限能到哪里
- 可能仍会失败，但值得一试

## 预期改进效果

### 短期效果（numDisparities=256）

1. **视差图质量提升**
   - blockSize=3 → 更精细的视差图
   - mode=HH → 更高质量的匹配
   - 激进去噪 → 减少碎片化

2. **5m桶测量改善**
   - reprojectImageTo3D 更稳健
   - 更精细的参数 → 更准确
   - 预期：稳定在4.9m-5.1m之间（±2%误差）

3. **2.4m椅子**
   - 仍然无法测量（超出范围）
   - 显示"计算失败"（符合预期）

### 中期效果（numDisparities=384-448）

**如果成功：**
- ✓ 椅子和桶都能测量
- ✓ 精度提升
- ✓ 稳定性提升

**如果失败：**
- ✗ 视差图质量太差
- ✗ 大视差范围导致误匹配
- → 需要改善硬件环境（光照、纹理）

## 测试步骤

### 步骤1：测试当前配置（256视差）

```bash
cd C:\Users\Retic\Project\DoubleCameraStereo
python src/main.py
```

**观察指标：**
1. 启动时日志：
   - ✓ "使用reprojectImageTo3D方法（参考项目技术）"
   - ✓ "SGBM参数（借鉴参考项目）: blockSize: 3, mode: HH"
   - ✓ "Q矩阵已更新到深度计算器"

2. 5m桶测量：
   - 当前：4.56m-4.77m，跳动
   - 期望：4.8m-5.1m，稳定

3. 2.4m椅子：
   - 期望：显示"计算失败"（超出范围）

### 步骤2：测试384视差（如果步骤1成功且稳定）

**修改配置：**
```yaml
# config/settings.yaml
stereo:
  num_disparities: 384  # 改为384
```

**重启测试：**
```bash
python src/main.py
```

**观察：**
- 椅子能否测量
- 桶测量是否仍然稳定
- 视差图是否变差

### 步骤3：逐步提高（如果384成功）

依次测试：448 → 512

**每次测试记录：**
- 椅子测量值 vs 实际2.4m
- 桶测量值 vs 实际5.0m
- 视差图质量（碎片化程度）
- 帧率变化

## 调优建议

### 如果256视差效果很好

**保持当前配置，只测5m以上物体**
- 优势：稳定、准确、快速
- 劣势：无法测近距离

### 如果384-448成功

**找到最佳平衡点**
- 测试不同距离的物体
- 微调speckleWindowSize和speckleRange
- 可能需要调整blockSize（3→5）

### 如果大视差仍然失败

**可能的原因和解决方案：**

1. **图像质量不足**
   - 增加光照
   - 增加场景纹理（墙上贴海报、放书本等）
   - 检查相机对焦

2. **基线太长的硬件限制**
   - 考虑使用更短基线的相机
   - 或接受只测远距离

3. **标定精度**
   - 重新标定，增加标定点数量
   - 使用更好的标定板

## 技术对比总结

| 技术点 | 之前 | 现在（参考项目） | 预期提升 |
|--------|------|-----------------|---------|
| 深度计算 | 公式法 | reprojectImageTo3D | +10%精度 |
| SGBM模式 | SGBM_3WAY | HH | +15%质量 |
| blockSize | 7-11 | 3 | 更精细细节 |
| 去噪强度 | 中等 | 激进 | 减少碎片 |
| 视差范围 | 128 | 256→384→448 | 扩大范围 |

## 后续优化方向

### 如果效果理想

1. **尝试 numDisparities = 384** 覆盖椅子范围
2. **微调 blockSize**（3→5）平衡细节和稳定性
3. **测试不同距离** 验证整个测量范围
4. **调整校准系数** 基于新方法的测量结果

### 如果效果不佳

1. **运行视差图诊断**
   ```bash
   python quick_disparity_check.py
   ```

2. **改善环境**
   - 增强光照
   - 增加纹理

3. **考虑硬件升级**
   - 更短基线相机
   - 更高分辨率
   - 更好的镜头

## 关键文件修改清单

✅ `src/camera/calibration.py` - Q矩阵支持
✅ `src/stereo/stereo_matcher.py` - reprojectImageTo3D + 参考项目SGBM参数
✅ `src/main.py` - Q矩阵自动更新
✅ `config/settings.yaml` - 参考项目参数配置

## 重要提示

**MATLAB标定1.2m-3.6m都精确，说明问题在软件配置，不是硬件！**

建议测试路径：
1. 先用256验证技术改进
2. 如果稳定，逐步增加到384
3. 如果384成功，尝试448
4. 记录每个配置的效果

祝测试顺利！🎯
