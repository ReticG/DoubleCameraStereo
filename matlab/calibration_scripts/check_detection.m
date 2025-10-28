% 棋盘格检测诊断脚本
% 用于检查哪些图像没有正确检测到棋盘格

clear; close all; clc;

fprintf('=== 棋盘格检测诊断 ===\n');

% 设置项目根目录
projectRoot = 'C:\Users\Retic\Project\DoubleCameraStereo';

% 设置标定参数
boardSize = [8, 5];     % 内角点数量 (9x6棋盘的8x5个内角点)

% 加载左右摄像头图像
leftImageDir = fullfile(projectRoot, 'calibration_images', 'left');
rightImageDir = fullfile(projectRoot, 'calibration_images', 'right');

leftImages = imageDatastore(leftImageDir);
rightImages = imageDatastore(rightImageDir);

fprintf('总图像对数: %d\n', numel(leftImages.Files));

% 检测棋盘格角点
fprintf('检测棋盘格角点...\n');
[leftImagePoints, leftBoardSize] = detectCheckerboardPoints(leftImages.Files);
[rightImagePoints, rightBoardSize] = detectCheckerboardPoints(rightImages.Files);

% 分析检测结果
leftDetection = ~cellfun(@isempty, leftImagePoints);
rightDetection = ~cellfun(@isempty, rightImagePoints);

fprintf('左摄像头检测成功: %d/%d\n', sum(leftDetection), numel(leftDetection));
fprintf('右摄像头检测成功: %d/%d\n', sum(rightDetection), numel(rightDetection));

% 找出检测失败的图像
failedLeft = find(~leftDetection);
failedRight = find(~rightDetection);

if ~isempty(failedLeft)
    fprintf('\n左摄像头检测失败的图像:\n');
    for i = 1:min(5, length(failedLeft))
        fprintf('  %s\n', leftImages.Files{failedLeft(i)});
    end
end

if ~isempty(failedRight)
    fprintf('\n右摄像头检测失败的图像:\n');
    for i = 1:min(5, length(failedRight))
        fprintf('  %s\n', rightImages.Files{failedRight(i)});
    end
end

% 检查有效图像对
validIndices = leftDetection & rightDetection;
fprintf('\n有效图像对数量: %d/%d\n', sum(validIndices), numel(validIndices));

if sum(validIndices) < 3
    fprintf('❌ 有效图像对数量不足，需要至少3对\n');
else
    fprintf('✅ 有效图像对数量足够\n');
end

% 显示一些成功检测的图像
if sum(validIndices) > 0
    fprintf('\n=== 成功检测示例 ===\n');
    for i = 1:min(3, sum(validIndices))
        validIdx = find(validIndices, i);
        idx = validIdx(i);

        % 读取并显示图像
        leftImg = imread(leftImages.Files{idx});
        rightImg = imread(rightImages.Files{idx});

        % 绘制角点
        leftImgWithCorners = insertMarker(leftImg, leftImagePoints{idx}, 'x', 'Color', 'red', 'Size', 5);
        rightImgWithCorners = insertMarker(rightImg, rightImagePoints{idx}, 'x', 'Color', 'red', 'Size', 5);

        combinedImg = [leftImgWithCorners, rightImgWithCorners];

        figure;
        imshow(combinedImg);
        title(sprintf('图像对 %d - 成功检测到棋盘格', idx));
    end
end

fprintf('\n=== 诊断完成 ===\n');