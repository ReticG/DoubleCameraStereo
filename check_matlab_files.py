import os
import sys

def check_matlab_calibration_files():
    """检查MATLAB标定文件是否存在"""

    print("=== 检查MATLAB标定文件 ===")

    # 检查MATLAB脚本
    matlab_script = "matlab/calibration_scripts/calibration_1.m"
    if os.path.exists(matlab_script):
        print("MATLAB calibration script exists:", matlab_script)
    else:
        print("MATLAB calibration script not found:", matlab_script)
        return False

    # 检查MAT文件（标定参数）
    mat_file = "matlab/calibration_scripts/stereoParams.mat"
    if os.path.exists(mat_file):
        print("MATLAB calibration parameters exist:", mat_file)
        print("Now you can run the Python calibration loader!")
        return True
    else:
        print("MATLAB calibration parameters not found:", mat_file)
        print("\nNext steps:")
        print("1. Open MATLAB")
        print("2. Change to directory: C:\\Users\\Retic\\Project\\DoubleCameraStereo\\matlab\\calibration_scripts")
        print("3. Run: run('calibration_1.m')")
        print("4. Wait for calibration to complete and generate 'stereoParams.mat' file")
        return False

def main():
    if check_matlab_calibration_files():
        print("\nNow you can run the Python calibration loader:")
        print("python src/camera/stereo_calibration_loader.py")
    else:
        print("\nPlease run the MATLAB calibration script first")

if __name__ == "__main__":
    main()