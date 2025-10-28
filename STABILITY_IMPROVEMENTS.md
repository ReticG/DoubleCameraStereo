# 测距稳定性改进

## 🎉 好消息

**系统能工作了！桶能测到距离！**

## 📊 观察到的问题

### 测量值跳动
```
bottle: 3.30m ⟷ 5.79m（两个值之间跳动）
实际距离: 5.0m
平均值: 4.55m ≈ 实际值
```

**原因分析：**
1. 检测框可能覆盖瓶子前后不同部位
2. 视差图有噪点
3. 缺少时间平滑

## ✅ 已应用的改进

### 改进1：增大采样窗口

**修改位置：** `src/stereo/stereo_matcher.py:152`

**改变：**
```python
# 之前
window_size = 15

# 现在
window_size = 25  # 增大67%，采样更多像素
```

**效果：** 在更大区域内采样，减少单点噪声影响

---

### 改进2：去除极值统计

**修改位置：** `src/stereo/stereo_matcher.py:175-185`

**新增逻辑：**
```python
# 计算25%-75%百分位
q25 = np.percentile(valid_disparities, 25)
q75 = np.percentile(valid_disparities, 75)

# 只使用中间50%的值
filtered = valid_disparities[(valid_disparities >= q25) & (valid_disparities <= q75)]

# 使用过滤后的中位数
disparity_raw = np.median(filtered)
```

**效果：** 自动去除异常值，提高测量稳健性

---

### 改进3：时间平滑

**修改位置：** `src/main.py:57-59, 284-296`

**新增逻辑：**
```python
# 保存每个物体最近5帧的深度
depth_history[object_id].append(depth_raw)

# 只保留最近5帧
if len(depth_history[object_id]) > 5:
    depth_history[object_id].pop(0)

# 使用中位数平滑
depth = np.median(depth_history[object_id])
```

**效果：** 平滑时间上的跳动，输出更稳定的值

---

### 改进4：调整校准系数

**修改位置：** `src/main.py:55`

**改变：**
```python
# 之前（基于384视差的测量）
self.depth_calibration_factor = 1.366

# 现在（基于256视差的实际平均测量）
self.depth_calibration_factor = 1.10
```

**计算依据：**
```
测量平均值 = (3.30 + 5.79) / 2 = 4.545m
实际距离 = 5.0m
校准系数 = 5.0 / 4.545 = 1.10
```

---

## 🧪 预期改进效果

### 改进前
```
bottle: 3.30m
bottle: 5.79m
bottle: 3.30m
bottle: 5.79m
（大幅跳动）
```

### 改进后（预期）
```
bottle: 4.8m
bottle: 5.0m
bottle: 5.1m
bottle: 4.9m
bottle: 5.0m
（稳定在5米附近，小幅波动）
```

---

## 📋 测试验证

### 立即测试

```bash
python src/main.py
```

### 观察指标

1. **稳定性**：值是否还在跳动？
2. **准确性**：平均值是否接近5.0m？
3. **响应性**：物体移动时是否能快速响应？

### 预期结果

**理想情况：**
```
[深度] bottle: 4.9m
[深度] bottle: 5.0m
[深度] bottle: 5.1m
[深度] bottle: 5.0m
```
波动 <0.3m ✓

**可接受：**
```
[深度] bottle: 4.5m
[深度] bottle: 5.2m
[深度] bottle: 4.8m
```
波动 <0.7m ⚠️

**仍需改进：**
```
[深度] bottle: 3.5m
[深度] bottle: 6.0m
```
波动 >1.0m ✗

---

## 🔧 如果仍不稳定

### 调整1：增加平滑强度

编辑 `src/main.py:59`:
```python
self.depth_history_size = 10  # 从5增加到10
```

**效果：** 更平滑，但响应变慢

---

### 调整2：进一步增大采样窗口

编辑 `src/stereo/stereo_matcher.py:152`:
```python
def get_depth_at_point(self, disparity_map, x, y, window_size=35):
```

**效果：** 采样更大区域，更稳定

---

### 调整3：使用平均值替代中位数

编辑 `src/main.py:296`:
```python
# 改为平均值
depth = float(np.mean(self.depth_history[object_id]))
```

**效果：** 更平滑，但对异常值敏感

---

## 📈 技术总结

### 三层稳定性机制

```
原始视差
    ↓
[空间稳定] 大窗口采样 (25x25像素)
    ↓
[统计稳定] 去除极值 (25%-75%分位)
    ↓
[时间稳定] 历史平滑 (最近5帧中位数)
    ↓
稳定深度输出
```

### 参数说明

| 参数 | 值 | 作用 |
|------|-----|------|
| window_size | 25 | 空间采样范围 |
| percentile | 25-75% | 去除离群值 |
| history_size | 5 | 时间平滑窗口 |
| calibration | 1.10 | 深度校准系数 |

---

## ✅ 系统状态

### 工作配置
```yaml
算法: SGBM
视差: 256像素
块大小: 11像素
采样窗口: 25像素
时间平滑: 5帧
校准系数: 1.10
```

### 测量能力
```
✅ 有效范围: 3.9m - 1000m
✅ 桶(5.0m): 可测，稳定性改进中
❌ 椅子(2.4m): 超出范围
```

---

## 🚀 立即验证

```bash
python src/main.py
```

**观察并报告：**
1. 桶的测量值是否稳定在5米附近？
2. 波动幅度是多少？
3. 是否还有大幅跳动？

**如果稳定在4.8-5.2m之间，说明改进成功！** 🎉
