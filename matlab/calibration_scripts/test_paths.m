% MATLAB路径测试脚本
% 用于验证MATLAB是否能正确找到图像文件

clear; close all; clc;

fprintf('=== MATLAB路径测试 ===\n');

% 测试当前工作目录
currentDir = pwd;
fprintf('当前工作目录: %s\n', currentDir);

% 直接指定项目根目录
projectRoot = 'C:\Users\Retic\Project\DoubleCameraStereo';
fprintf('项目根目录: %s\n', projectRoot);

% 测试图像目录
leftImageDir = fullfile(projectRoot, 'calibration_images', 'left');
rightImageDir = fullfile(projectRoot, 'calibration_images', 'right');

fprintf('左图像目录: %s\n', leftImageDir);
fprintf('右图像目录: %s\n', rightImageDir);

% 检查目录是否存在
if exist(leftImageDir, 'dir')
    fprintf('✅ 左图像目录存在\n');
    leftFiles = dir(fullfile(leftImageDir, '*.jpg'));
    fprintf('   找到 %d 个JPG文件\n', length(leftFiles));
else
    fprintf('❌ 左图像目录不存在\n');
end

if exist(rightImageDir, 'dir')
    fprintf('✅ 右图像目录存在\n');
    rightFiles = dir(fullfile(rightImageDir, '*.jpg'));
    fprintf('   找到 %d 个JPG文件\n', length(rightFiles));
else
    fprintf('❌ 右图像目录不存在\n');
end

% 测试imageDatastore
if exist(leftImageDir, 'dir') && exist(rightImageDir, 'dir')
    try
        leftImages = imageDatastore(leftImageDir);
        rightImages = imageDatastore(rightImageDir);
        fprintf('✅ imageDatastore创建成功\n');
        fprintf('   左图像数量: %d\n', numel(leftImages.Files));
        fprintf('   右图像数量: %d\n', numel(rightImages.Files));
    catch ME
        fprintf('❌ imageDatastore创建失败: %s\n', ME.message);
    end
end

fprintf('\n=== 测试完成 ===\n');