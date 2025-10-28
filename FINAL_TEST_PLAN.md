# 最终测试方案

## 当前状态

### 已完成
- ✅ 桶能测量（3.66m → 需校准到5.0m）
- ✅ 校准系数已更新：1.366
- ✅ SGBM参数已优化（自适应P1/P2）
- ❌ 椅子仍失败（需要更大视差范围）

## 测试方案

### 测试A：最新配置（512视差 + 优化参数）

**已应用的配置：**
```yaml
num_disparities: 512
block_size: 15
speckle_window_size: 100
speckle_range: 16
calibration_factor: 1.366
```

**测试命令：**
```bash
python src/main.py
```

**预期结果：**

#### 场景1：完全成功 🎉
```
[深度] bottle: 4.8-5.2m  ✓
[深度] chair: 2.2-2.6m   ✓
```
→ **大功告成！** 记录数值并计算最终校准系数

#### 场景2：部分成功 ⚠️
```
[深度] bottle: 4.8-5.2m  ✓
[深度] chair: 计算失败   ✗
```
→ 512仍不够稳定，尝试测试B

#### 场景3：全部失败 ❌
```
[深度] bottle: 计算失败
[深度] chair: 计算失败
```
→ 512对SGBM太大，切换到测试B（BM算法）

---

### 测试B：BM算法（如果测试A失败）

**切换到BM配置：**
```bash
# 保存当前SGBM配置
copy config\settings.yaml config\settings_SGBM_512.yaml

# 使用BM配置
copy config\settings_BM.yaml config\settings.yaml

# 同时更新BM配置的校准系数
```

手动编辑 `config/settings.yaml`，找到最后一行，在文件末尾添加：
```yaml
# 或者直接在BM配置中修改main.py中的calibration_factor
```

**更简单的方法 - 直接修改主配置：**

编辑 `config/settings.yaml`:
```yaml
stereo:
  method: "BM"        # 改为BM
  num_disparities: 448
  block_size: 21      # BM需要奇数且更大
```

**测试命令：**
```bash
python src/main.py
```

**BM算法特点：**
- ✅ 更稳定，能处理大视差
- ✅ 速度快
- ⚠️ 精度稍低，可能需要重新校准

---

### 测试C：保底方案（384视差）

**如果一切都失败，使用已知工作的配置：**

编辑 `config/settings.yaml`:
```yaml
stereo:
  method: "SGBM"
  num_disparities: 384
  block_size: 11
  speckle_window_size: 200
  speckle_range: 32
```

**这个配置已验证：**
- 桶能稳定测到
- 椅子测不到但系统可用

---

## 决策树

```
开始测试
│
├─ 运行测试A（512 SGBM）
│  │
│  ├─ 两个都能测到 → 成功！计算最终校准系数 ✓
│  │
│  ├─ 只有桶能测到 → 可接受，使用384配置 ⚠️
│  │
│  └─ 全部失败 → 进入测试B（BM算法）
│     │
│     ├─ BM成功 → 使用BM方案 ✓
│     │
│     └─ BM也失败 → 使用测试C保底方案 ⚠️
```

## 最终校准计算

### 如果两个物体都能测到

记录测量值：
- 椅子测量值：_____ m
- 桶测量值：_____ m

计算校准系数：
```python
chair_factor = 2.4 / 椅子测量值
bottle_factor = 5.0 / 桶测量值
final_factor = (chair_factor + bottle_factor) / 2
```

**示例：**
```
椅子测2.3m → 2.4/2.3 = 1.043
桶测4.8m   → 5.0/4.8 = 1.042
平均 = (1.043 + 1.042) / 2 = 1.043
```

更新 `src/main.py:56`:
```python
self.depth_calibration_factor = 1.043
```

### 如果只有桶能测到

使用当前的1.366，验证桶的精度：
- 如果桶现在显示4.8-5.2m → 很好
- 如果桶显示6.0m+ → 系数太大，降到1.20
- 如果桶显示4.0m- → 系数太小，增到1.45

---

## 实际行动

### 立即执行（现在！）

```bash
# 测试512视差 + 优化SGBM
python src/main.py
```

观察并报告：
1. **椅子**：能测到？测量值？
2. **桶**：测量值？（应该约5米）
3. **稳定性**：值是否跳动？

### 根据结果下一步

| 结果 | 下一步 |
|------|--------|
| 两个都能测到 | 记录数值，计算最终校准 ✓ |
| 只有桶 | 接受现状或试BM |
| 全部失败 | 切换到BM算法 |

---

## 成功标准

### 可接受的结果
- ✅ 桶：4.5-5.5米（误差<10%）
- ⚠️ 椅子：可以测不到

### 理想结果
- ✅ 桶：4.8-5.2米（误差<5%）
- ✅ 椅子：2.2-2.6米（误差<10%）

---

## 现在立即测试！

当前配置已经是最优化的512 SGBM。

**运行命令：**
```bash
python src/main.py
```

**然后告诉我：**
1. 椅子状态：`[深度] chair: ____`
2. 桶的测量值：`[深度] bottle: ____`
3. 是否稳定
