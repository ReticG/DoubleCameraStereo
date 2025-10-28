% Export Stereo Calibration Parameters to YAML
% This script exports the stereoParams from calibration to a YAML file
% that can be used in Python

% Make sure stereoParams is loaded in your workspace
% If not, run calibration_1.m first

% Check if stereoParams exists
if ~exist('stereoParams', 'var')
    error('stereoParams not found in workspace. Please run calibration_1.m first.');
end

% Extract parameters
% Left camera intrinsics
K1 = stereoParams.CameraParameters1.IntrinsicMatrix';  % Transpose for row-major format
distCoeffs1 = stereoParams.CameraParameters1.RadialDistortion;
tangDist1 = stereoParams.CameraParameters1.TangentialDistortion;

% Right camera intrinsics
K2 = stereoParams.CameraParameters2.IntrinsicMatrix';
distCoeffs2 = stereoParams.CameraParameters2.RadialDistortion;
tangDist2 = stereoParams.CameraParameters2.TangentialDistortion;

% Stereo parameters
R = stereoParams.RotationOfCamera2;  % Rotation matrix
T = stereoParams.TranslationOfCamera2';  % Translation vector (convert to column)
E = stereoParams.EssentialMatrix;
F = stereoParams.FundamentalMatrix;

% Image size
imageSize = stereoParams.CameraParameters1.ImageSize;

% Calculate baseline (distance between cameras)
baseline = norm(T) / 1000;  % Convert from mm to meters

% Calculate average focal length
fx_left = K1(1,1);
fy_left = K1(2,2);
fx_right = K2(1,1);
fy_right = K2(2,2);
focal_length_avg = (fx_left + fy_left + fx_right + fy_right) / 4;

% Output file path
output_file = fullfile(pwd, '..', '..', 'data', 'calibration', 'stereo_calibration.yaml');

% Create YAML content
fid = fopen(output_file, 'w');

fprintf(fid, '# Stereo Camera Calibration Parameters\n');
fprintf(fid, '# Generated from MATLAB stereo calibration\n');
fprintf(fid, '# Date: %s\n\n', datestr(now));

% Basic stereo parameters
fprintf(fid, 'baseline: %.6f  # meters\n', baseline);
fprintf(fid, 'focal_length: %.6f  # pixels (average)\n\n', focal_length_avg);

% Image size
fprintf(fid, 'image_size:\n');
fprintf(fid, '  width: %d\n', imageSize(2));
fprintf(fid, '  height: %d\n\n', imageSize(1));

% Left camera parameters
fprintf(fid, 'left_camera:\n');
fprintf(fid, '  camera_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', K1(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', K1(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', K1(3,:));
fprintf(fid, '  distortion_coefficients:\n');
fprintf(fid, '    k1: %.6f\n', distCoeffs1(1));
fprintf(fid, '    k2: %.6f\n', distCoeffs1(2));
if length(distCoeffs1) >= 3
    fprintf(fid, '    k3: %.6f\n', distCoeffs1(3));
else
    fprintf(fid, '    k3: 0.0\n');
end
fprintf(fid, '    p1: %.6f\n', tangDist1(1));
fprintf(fid, '    p2: %.6f\n\n', tangDist1(2));

% Right camera parameters
fprintf(fid, 'right_camera:\n');
fprintf(fid, '  camera_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', K2(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', K2(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', K2(3,:));
fprintf(fid, '  distortion_coefficients:\n');
fprintf(fid, '    k1: %.6f\n', distCoeffs2(1));
fprintf(fid, '    k2: %.6f\n', distCoeffs2(2));
if length(distCoeffs2) >= 3
    fprintf(fid, '    k3: %.6f\n', distCoeffs2(3));
else
    fprintf(fid, '    k3: 0.0\n');
end
fprintf(fid, '    p1: %.6f\n', tangDist2(1));
fprintf(fid, '    p2: %.6f\n\n', tangDist2(2));

% Stereo relationship
fprintf(fid, 'stereo:\n');
fprintf(fid, '  rotation_matrix:\n');
fprintf(fid, '    rows: 3\n');
fprintf(fid, '    cols: 3\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f,\n', R(1,:));
fprintf(fid, '           %.6f, %.6f, %.6f,\n', R(2,:));
fprintf(fid, '           %.6f, %.6f, %.6f]\n', R(3,:));
fprintf(fid, '  translation_vector:\n');
fprintf(fid, '    data: [%.6f, %.6f, %.6f]  # millimeters\n\n', T);

% Reprojection error
fprintf(fid, 'calibration_quality:\n');
fprintf(fid, '  mean_reprojection_error: %.6f  # pixels\n', stereoParams.MeanReprojectionError);

fclose(fid);

% Display success message
fprintf('\n=================================================\n');
fprintf('Stereo calibration parameters exported successfully!\n');
fprintf('Output file: %s\n', output_file);
fprintf('=================================================\n\n');

% Display summary
fprintf('Summary:\n');
fprintf('  Baseline: %.3f m\n', baseline);
fprintf('  Average focal length: %.2f pixels\n', focal_length_avg);
fprintf('  Image size: %d x %d\n', imageSize(2), imageSize(1));
fprintf('  Mean reprojection error: %.4f pixels\n', stereoParams.MeanReprojectionError);
fprintf('\n');
