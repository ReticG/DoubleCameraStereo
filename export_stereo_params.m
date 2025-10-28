% 导出双目标定参数到YAML格式
% 使用方法：
% 1. 在Stereo Camera Calibrator中标定完成
% 2. Export Camera Parameters -> 变量名: stereoParams
% 3. 运行此脚本

% 检查stereoParams是否存在
if ~exist('stereoParams', 'var')
    error('请先从Stereo Camera Calibrator导出stereoParams变量');
end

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

% 获取图像尺寸
image_size = stereoParams.CameraParameters1.ImageSize;

% 打印关键参数
fprintf('\n=== 标定结果 ===\n');
fprintf('基线距离 (baseline): %.6f m (%.1f mm)\n', baseline, baseline*1000);
fprintf('平均焦距 (focal_length): %.2f pixels\n', focal_length);
fprintf('图像尺寸: %d x %d\n', image_size(2), image_size(1));
fprintf('左相机焦距: fx=%.2f, fy=%.2f\n', left_intrinsics(1,1), left_intrinsics(2,2));
fprintf('右相机焦距: fx=%.2f, fy=%.2f\n', right_intrinsics(1,1), right_intrinsics(2,2));

% 保存为YAML格式（与旧格式兼容）
yaml_file = 'data/calibration/stereo_calibration_new.yaml';
fid = fopen(yaml_file, 'w');

fprintf(fid, '# Stereo Camera Calibration Parameters\n');
fprintf(fid, '# Generated from MATLAB stereo calibration\n');
fprintf(fid, '# Date: %s\n', datestr(now));
fprintf(fid, '\n');

% 基线和焦距
fprintf(fid, 'baseline: %.6f  # meters\n', baseline);
fprintf(fid, 'focal_length: %.6f  # pixels (average)\n', focal_length);
fprintf(fid, '\n');

% 图像尺寸
fprintf(fid, 'image_size:\n');
fprintf(fid, '  width: %d\n', image_size(2));
fprintf(fid, '  height: %d\n', image_size(1));
fprintf(fid, '\n');

% 左相机内参（使用camera_matrix格式）
fprintf(fid, 'left_camera:\n');
fprintf(fid, '  camera_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', left_intrinsics(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', left_intrinsics(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', left_intrinsics(3,:));
fprintf(fid, '  distortion_coefficients:\n');
fprintf(fid, '    k1: %.6f\n', left_distortion(1));
fprintf(fid, '    k2: %.6f\n', left_distortion(2));
if length(left_distortion) >= 3
    fprintf(fid, '    k3: %.6f\n', left_distortion(3));
else
    fprintf(fid, '    k3: 0.0\n');
end
fprintf(fid, '    p1: 0.000000\n');
fprintf(fid, '    p2: 0.000000\n');
fprintf(fid, '\n');

% 右相机内参（使用camera_matrix格式）
fprintf(fid, 'right_camera:\n');
fprintf(fid, '  camera_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', right_intrinsics(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', right_intrinsics(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', right_intrinsics(3,:));
fprintf(fid, '  distortion_coefficients:\n');
fprintf(fid, '    k1: %.6f\n', right_distortion(1));
fprintf(fid, '    k2: %.6f\n', right_distortion(2));
if length(right_distortion) >= 3
    fprintf(fid, '    k3: %.6f\n', right_distortion(3));
else
    fprintf(fid, '    k3: 0.0\n');
end
fprintf(fid, '    p1: 0.000000\n');
fprintf(fid, '    p2: 0.000000\n');
fprintf(fid, '\n');

% 双目外参
fprintf(fid, 'stereo:\n');
fprintf(fid, '  rotation_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', R(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', R(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', R(3,:));
fprintf(fid, '  translation_vector:\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f]  # millimeters\n', T);
fprintf(fid, '\n');

% 重投影误差
fprintf(fid, 'calibration_quality:\n');
fprintf(fid, '  mean_reprojection_error: %.6f  # pixels\n', stereoParams.MeanReprojectionError);

fclose(fid);

fprintf('\n=== 参数已保存 ===\n');
fprintf('文件位置: %s\n', yaml_file);
fprintf('重投影误差: %.4f pixels\n', stereoParams.MeanReprojectionError);

% 验证深度计算
fprintf('\n=== 深度计算验证 ===\n');
fprintf('在1m处的理论视差: %.2f pixels\n', focal_length * baseline / 1.0);
fprintf('在2m处的理论视差: %.2f pixels\n', focal_length * baseline / 2.0);
fprintf('在3m处的理论视差: %.2f pixels\n', focal_length * baseline / 3.0);
fprintf('在5m处的理论视差: %.2f pixels\n', focal_length * baseline / 5.0);

fprintf('\n完成！\n');
