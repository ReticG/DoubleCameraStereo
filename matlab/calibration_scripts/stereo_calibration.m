% 双目摄像头标定脚本
% 用于MATLAB摄像头标定工具箱

%% 清理工作区
clear; close all; clc;

%% 设置项目根目录
projectRoot = 'C:\Users\Retic\Project\DoubleCameraStereo'; % 直接指定项目根目录

%% 设置标定参数
boardSize = [8, 5];     % 内角点数量 (9x6棋盘的8x5个内角点)
squareSize = 30;        % 格子尺寸 (mm)

%% 加载左右摄像头图像并筛选有效图像对
fprintf('加载左右摄像头图像...\n');
leftImageDir = fullfile(projectRoot, 'calibration_images', 'left');
rightImageDir = fullfile(projectRoot, 'calibration_images', 'right');

leftImages = imageDatastore(leftImageDir);
rightImages = imageDatastore(rightImageDir);

% 检测棋盘格角点
fprintf('检测棋盘格角点...\n');
[leftImagePoints, leftBoardSize] = detectCheckerboardPoints(leftImages.Files);
[rightImagePoints, rightBoardSize] = detectCheckerboardPoints(rightImages.Files);

% 筛选有效图像对（左右都检测到棋盘格的图像）
validLeftIndices = ~cellfun(@isempty, leftImagePoints);
validRightIndices = ~cellfun(@isempty, rightImagePoints);
validIndices = validLeftIndices & validRightIndices;

fprintf('总图像对数: %d\n', numel(leftImages.Files));
fprintf('有效图像对数: %d\n', sum(validIndices));

if sum(validIndices) < 3
    error('有效图像对数量不足，需要至少3对有效图像进行标定');
end

% 只保留有效图像对
leftImagePoints = leftImagePoints(validIndices);
rightImagePoints = rightImagePoints(validIndices);

%% 生成世界坐标点
worldPoints = generateCheckerboardPoints(boardSize, squareSize);

%% 单目标定 - 左摄像头
fprintf('进行左摄像头单目标定...\n');
[leftParams, leftImagesUsed, leftEstimationErrors] = estimateCameraParameters(leftImagePoints, worldPoints, ...
    'EstimateSkew', false, 'EstimateTangentialDistortion', false, ...
    'NumRadialDistortionCoefficients', 2, 'WorldUnits', 'millimeters', ...
    'InitialIntrinsicMatrix', [], 'InitialRadialDistortion', []);

%% 单目标定 - 右摄像头
fprintf('进行右摄像头单目标定...\n');
[rightParams, rightImagesUsed, rightEstimationErrors] = estimateCameraParameters(rightImagePoints, worldPoints, ...
    'EstimateSkew', false, 'EstimateTangentialDistortion', false, ...
    'NumRadialDistortionCoefficients', 2, 'WorldUnits', 'millimeters', ...
    'InitialIntrinsicMatrix', [], 'InitialRadialDistortion', []);

%% 立体标定
fprintf('进行立体标定...\n');
[stereoParams, stereoErrors] = estimateStereoBaseline(leftImagePoints, rightImagePoints, worldPoints, ...
    leftParams, rightParams);

%% 显示标定结果
fprintf('\n=== 标定结果 ===\n');

% 左摄像头内参
fprintf('左摄像头内参矩阵:\n');
disp(leftParams.IntrinsicMatrix);

% 右摄像头内参
fprintf('右摄像头内参矩阵:\n');
disp(rightParams.IntrinsicMatrix);

% 立体参数
fprintf('旋转矩阵:\n');
disp(stereoParams.RotationOfCamera2);

fprintf('平移向量 (mm):\n');
disp(stereoParams.TranslationOfCamera2);

% 重投影误差
fprintf('左摄像头平均重投影误差: %.4f 像素\n', mean(leftEstimationErrors.ReprojectionErrors(:)));
fprintf('右摄像头平均重投影误差: %.4f 像素\n', mean(rightEstimationErrors.ReprojectionErrors(:)));

%% 可视化标定结果
figure;
showReprojectionErrors(leftParams);
title('左摄像头重投影误差');

figure;
showReprojectionErrors(rightParams);
title('右摄像头重投影误差');

figure;
showExtrinsics(stereoParams);
title('立体摄像头外参');

%% 保存标定结果
fprintf('保存标定结果...\n');

% 创建输出目录
outputDir = fullfile(projectRoot, 'matlab', 'calibration_scripts');
if ~exist(outputDir, 'dir')
    mkdir(outputDir);
end

% 保存为MAT文件
save(fullfile(outputDir, 'stereo_calibration_results.mat'), ...
     'leftParams', 'rightParams', 'stereoParams', ...
     'leftEstimationErrors', 'rightEstimationErrors', 'stereoErrors');

% 导出为文本文件供Python使用
fid = fopen(fullfile(outputDir, 'calibration_parameters.txt'), 'w');

fprintf(fid, '=== 双目摄像头标定参数 ===\n\n');

% 左摄像头参数
fprintf(fid, '左摄像头内参矩阵:\n');
fprintf(fid, '%.8f %.8f %.8f\n', leftParams.IntrinsicMatrix');
fprintf(fid, '\n左摄像头畸变系数: [k1 k2 p1 p2 k3]\n');
fprintf(fid, '%.8f %.8f %.8f %.8f %.8f\n', leftParams.RadialDistortion, leftParams.TangentialDistortion);

% 右摄像头参数
fprintf(fid, '\n右摄像头内参矩阵:\n');
fprintf(fid, '%.8f %.8f %.8f\n', rightParams.IntrinsicMatrix');
fprintf(fid, '\n右摄像头畸变系数: [k1 k2 p1 p2 k3]\n');
fprintf(fid, '%.8f %.8f %.8f %.8f %.8f\n', rightParams.RadialDistortion, rightParams.TangentialDistortion);

% 立体参数
fprintf(fid, '\n旋转矩阵:\n');
fprintf(fid, '%.8f %.8f %.8f\n', stereoParams.RotationOfCamera2');

fprintf(fid, '\n平移向量 (mm):\n');
fprintf(fid, '%.8f %.8f %.8f\n', stereoParams.TranslationOfCamera2);

fclose(fid);

fprintf('标定完成!\n');
fprintf('结果已保存到: stereo_calibration_results.mat 和 calibration_parameters.txt\n');