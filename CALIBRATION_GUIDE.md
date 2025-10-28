# 双目相机重新标定指南

## 标定参数

- **标定板**：10×7 内角点（11×8格子）
- **格子大小**：70mm
- **采集距离**：0.9m起，步长30cm
- **建议采集范围**：0.9m ~ 3.6m（9个距离点）
- **每个距离**：5张不同角度

## 采集步骤

### 1. 准备工作

确保：
- ✓ 标定板打印清晰（推荐激光打印或专业标定板）
- ✓ 标定板平整（粘贴在硬板上）
- ✓ 环境光照充足均匀
- ✓ 相机稳定不晃动

### 2. 运行采集脚本

```bash
cd C:\Users\Retic\Project\DoubleCameraStereo
python calibration_capture.py
```

### 3. 采集流程

**距离序列（建议）：**
1. 0.9m - 近距离
2. 1.2m
3. 1.5m
4. 1.8m
5. 2.1m
6. 2.4m - 您的目标测量距离
7. 2.7m
8. 3.0m
9. 3.3m
10. 3.6m - MATLAB标定精确的最大距离

**每个距离采集3个水平位置：**
- **左侧**：相机视野中心偏左30cm
- **中心**：相机视野正中心
- **右侧**：相机视野中心偏右30cm

**每个位置采集5个角度：**

```
采集流程（共150张）：

距离0.9m:
  左侧(-30cm):
    ① 正面
    ② 左倾 (~15度)
    ③ 右倾 (~15度)
    ④ 上倾 (~15度)
    ⑤ 下倾 (~15度)
  中心:
    ① 正面
    ② 左倾
    ...
  右侧(+30cm):
    ① 正面
    ...

距离1.2m:
  左侧(-30cm): 5个角度
  中心: 5个角度
  右侧(+30cm): 5个角度

... (继续到3.6m)

总计：10距离 × 3位置 × 5角度 = 150张
```

**标定板位置示意：**

```
俯视图（水平位置）：

左侧         中心         右侧
(-30cm)       (0)       (+30cm)
  [板]       [板]        [板]
   |          |           |
   +----------+-----------+
           相机


侧视图（倾斜角度）：

正面:      左倾:      右倾:      上倾:      下倾:
 [板]      [板]       [板]      [板]       [板]
  ||        /|         |\         --         __
 相机      相机       相机       相机       相机
```

### 4. 操作说明

**实时画面：**
- 绿色 "Detected!" - 检测到棋盘格，可以采集
- 红色 "Not Detected" - 未检测到，调整标定板位置/角度

**按键：**
- `空格键` - 采集当前图像（仅在检测到时有效）
- `h` - 手动切换到下一个水平位置
- `n` - 切换到下一个距离（重置到左侧位置）
- `q` - 退出采集

**自动流程：**
- 采集5个角度后，自动切换到下一个水平位置
- 采集完3个位置后，提示切换距离（需按`n`确认）
- 每次采集后自动刷新缓冲区，确保左右相机同步

### 5. 采集建议

**必须确保：**
1. ✓ 每张图都检测到棋盘格（绿色"Detected!"）
2. ✓ 棋盘格占据画面的30-70%（不要太小或太大）
3. ✓ 左右两个相机都能看到完整棋盘格
4. ✓ 图像清晰不模糊
5. ✓ 不同角度覆盖全面

**避免：**
- ❌ 棋盘格被遮挡
- ❌ 图像过曝或过暗
- ❌ 棋盘格变形严重
- ❌ 只采集正面角度

**质量检查：**
- 严格按照流程采集150张（10距离 × 3位置 × 5角度）
- 确保每张都检测到棋盘格
- 覆盖整个测量范围（0.9m-3.6m）
- 覆盖整个视野范围（左中右）

**水平平移技巧：**
- 保持标定板与相机距离不变
- 平行移动标定板（不要旋转）
- 确保标定板完整在两个相机视野内
- 左侧/右侧30cm是相对于视野中心，不是相机位置

## MATLAB标定步骤

### 1. 打开MATLAB

```matlab
% 启动Camera Calibrator
cameraCalibrator
```

选择 **Stereo Camera Calibrator**

### 2. 加载图像

- Add Images from Folder
- 左相机：`DoubleCameraStereo/calibration_images/left`
- 右相机：`DoubleCameraStereo/calibration_images/right`

### 3. 设置参数

- **Square size**: 70 mm
- **Number of squares**: 10 × 7 (内角点数量)

### 4. 运行标定

1. 点击 "Calibrate"
2. 等待计算完成（可能需要几分钟）
3. 检查结果：
   - Mean Reprojection Error < 0.5 pixels（优秀）
   - Mean Reprojection Error < 1.0 pixels（良好）
   - 如果 > 1.0 pixels，考虑删除误差大的图像重新标定

### 5. 查看结果

检查：
- ✓ Extrinsics（外参）：baseline距离应接近相机实际距离
- ✓ Reprojection Errors（重投影误差）：大部分图像误差应较小
- ✓ 删除误差特别大的图像，重新标定

### 6. 导出参数

**方法1：导出到工作空间**
```matlab
% 在Camera Calibrator界面：Export > Export Camera Parameters
% 变量名：stereoParams
```

**方法2：保存MAT文件**
```matlab
save('stereo_calibration.mat', 'stereoParams');
```

### 7. 转换为YAML格式

创建MATLAB脚本 `export_to_yaml.m`:

```matlab
% 加载标定结果
load('stereo_calibration.mat');

% 提取参数
left_intrinsics = stereoParams.CameraParameters1.IntrinsicMatrix';
right_intrinsics = stereoParams.CameraParameters2.IntrinsicMatrix';
left_distortion = stereoParams.CameraParameters1.RadialDistortion;
right_distortion = stereoParams.CameraParameters2.RadialDistortion;
R = stereoParams.RotationOfCamera2;
T = stereoParams.TranslationOfCamera2;

% 计算基线和焦距
baseline = norm(T) / 1000;  % mm -> m
focal_length = (left_intrinsics(1,1) + right_intrinsics(1,1)) / 2;

% 打印用于YAML的格式
fprintf('baseline: %.6f\n', baseline);
fprintf('focal_length: %.6f\n', focal_length);

% 保存到文件
fid = fopen('stereo_calibration_new.yaml', 'w');
fprintf(fid, 'baseline: %.6f\n', baseline);
fprintf(fid, 'focal_length: %.6f\n', focal_length);
% ... 继续写入其他参数
fclose(fid);
```

### 8. 更新系统配置

将新标定结果复制到：
```
DoubleCameraStereo/data/calibration/stereo_calibration.yaml
```

## 预期改进效果

**重新标定后：**
1. ✓ 覆盖0.9m-3.6m精确测量范围
2. ✓ 测距精度显著提高（误差<5%）
3. ✓ 可能支持更大的视差范围（384甚至448）
4. ✓ 视差图质量大幅提升
5. ✓ 能测到2.4m的椅子！
6. ✓ 覆盖整个视野范围（左中右）

**为什么重新标定很重要：**
- 当前标定可能不是在0.9m-3.6m范围内做的
- 标定距离范围影响测量精度
- 新标定会针对您的实际测量需求优化
- **增加水平平移位置** - 覆盖更多视角，标定更准确

## 采集注意事项

### 光照要求
- 使用自然光或均匀室内光
- 避免强烈阴影
- 避免反光

### 标定板要求
- 平整不弯曲
- 打印清晰
- 黑白对比度高

### 相机要求
- 固定不动
- 对焦清晰
- 曝光适中

### 采集技巧
1. 从近到远采集（0.9m → 3.6m）
2. 每个距离停留1-2分钟，从多角度采集
3. 确保左右相机都能完整看到棋盘格
4. 采集后检查图像质量

## 故障排除

### 问题1：检测不到棋盘格
- 检查光照是否充足
- 调整标定板角度
- 确保标定板平整
- 检查标定板尺寸设置

### 问题2：左右图像不同步
- 脚本已自动刷新缓冲区
- 如果仍有问题，增加刷新帧数（代码中修改）

### 问题3：采集的图像模糊
- 检查相机对焦
- 增加光照
- 采集时保持稳定

### 问题4：MATLAB标定误差大
- 删除误差大的图像
- 增加采集图像数量
- 确保覆盖不同距离和角度

## 完成后

1. ✓ 获得新的高质量标定参数
2. ✓ 更新系统配置文件
3. ✓ 重新测试测距精度
4. ✓ 验证1.2m-3.6m范围的精度

**期待新标定后系统性能大幅提升！** 🎯
