import os
import cv2
import numpy as np

def check_calibration_images():
    """检查标定图像文件结构"""

    left_dir = "data/calibration/left"
    right_dir = "data/calibration/right"

    # 检查目录是否存在
    if not os.path.exists(left_dir) or not os.path.exists(right_dir):
        print("错误: 标定图像目录不存在")
        print(f"请确保以下目录存在:")
        print(f"  - {left_dir}")
        print(f"  - {right_dir}")
        return False

    # 获取图像文件
    left_images = [f for f in os.listdir(left_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    right_images = [f for f in os.listdir(right_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

    print(f"左摄像头图像数量: {len(left_images)}")
    print(f"右摄像头图像数量: {len(right_images)}")

    if len(left_images) != len(right_images):
        print("警告: 左右摄像头图像数量不匹配")

    if len(left_images) == 0:
        print("错误: 未找到标定图像")
        return False

    # 检查第一对图像是否能正确读取
    try:
        left_sample = os.path.join(left_dir, left_images[0])
        right_sample = os.path.join(right_dir, right_images[0])

        left_img = cv2.imread(left_sample)
        right_img = cv2.imread(right_sample)

        if left_img is None or right_img is None:
            print("错误: 无法读取图像文件")
            return False

        print(f"图像尺寸: 左={left_img.shape}, 右={right_img.shape}")

        # 检查棋盘格检测
        board_size = (8, 5)  # 8x5内角点
        left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)

        left_found, left_corners = cv2.findChessboardCorners(left_gray, board_size, None)
        right_found, right_corners = cv2.findChessboardCorners(right_gray, board_size, None)

        print(f"棋盘格检测: 左={'成功' if left_found else '失败'}, 右={'成功' if right_found else '失败'}")

        return True

    except Exception as e:
        print(f"检查图像时出错: {e}")
        return False

def organize_images():
    """如果图像不在正确目录，提供组织建议"""
    print("\n=== 图像组织建议 ===")
    print("请将你的15对图像按以下方式组织:")
    print("data/calibration/left/  - 存放左摄像头图像")
    print("data/calibration/right/ - 存放右摄像头图像")
    print("\n图像命名建议:")
    print("  left_001.jpg, left_002.jpg, ...")
    print("  right_001.jpg, right_002.jpg, ...")
    print("\n确保左右图像一一对应")

if __name__ == "__main__":
    print("检查标定图像文件...")

    if check_calibration_images():
        print("\n[SUCCESS] 图像文件检查通过! 可以开始MATLAB标定")
    else:
        print("\n[ERROR] 图像文件检查失败")
        organize_images()