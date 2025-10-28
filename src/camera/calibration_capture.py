import cv2
import numpy as np
import os
import time
from datetime import datetime

class CameraCalibrationCapture:
    def __init__(self, left_camera_url, right_camera_url, output_dir="data/calibration"):
        """
        初始化双目摄像头标定图像采集器

        Args:
            left_camera_url: 左摄像头RTSP URL
            right_camera_url: 右摄像头RTSP URL
            output_dir: 输出目录
        """
        self.left_camera_url = left_camera_url
        self.right_camera_url = right_camera_url
        self.output_dir = output_dir

        # 创建输出目录
        os.makedirs(os.path.join(output_dir, "left"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "right"), exist_ok=True)

        # 摄像头对象
        self.left_cap = None
        self.right_cap = None

        # 标定板参数
        self.board_size = (8, 5)  # 内角点数量 (9x6棋盘的8x5个内角点)
        self.grid_size_mm = 30.0  # 格子尺寸(mm)

    def connect_cameras(self):
        """连接左右摄像头"""
        print("正在连接摄像头...")

        try:
            self.left_cap = cv2.VideoCapture(self.left_camera_url)
            self.right_cap = cv2.VideoCapture(self.right_camera_url)

            # 设置缓冲区大小
            self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            # 测试连接
            if not self.left_cap.isOpened() or not self.right_cap.isOpened():
                print("错误: 无法连接摄像头")
                return False

            print("摄像头连接成功!")
            return True

        except Exception as e:
            print(f"连接摄像头时出错: {e}")
            return False

    def capture_calibration_images(self, num_images=25):
        """
        采集标定图像

        Args:
            num_images: 需要采集的图像数量
        """
        if not self.connect_cameras():
            return

        print(f"开始采集 {num_images} 对标定图像...")
        print("请将标定板放置在不同位置和角度，按空格键采集，按ESC退出")

        image_count = 0

        while image_count < num_images:
            # 读取左右摄像头帧
            left_ret, left_frame = self.left_cap.read()
            right_ret, right_frame = self.right_cap.read()

            if not left_ret or not right_ret:
                print("读取摄像头帧失败")
                continue

            # 检测棋盘格角点
            left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)

            left_found, left_corners = cv2.findChessboardCorners(left_gray, self.board_size, None)
            right_found, right_corners = cv2.findChessboardCorners(right_gray, self.board_size, None)

            # 显示检测结果
            left_display = left_frame.copy()
            right_display = right_frame.copy()

            if left_found:
                cv2.drawChessboardCorners(left_display, self.board_size, left_corners, left_found)
                cv2.putText(left_display, "Board Found", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            else:
                cv2.putText(left_display, "No Board", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            if right_found:
                cv2.drawChessboardCorners(right_display, self.board_size, right_corners, right_found)
                cv2.putText(right_display, "Board Found", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            else:
                cv2.putText(right_display, "No Board", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            # 合并显示
            combined = np.hstack([left_display, right_display])
            cv2.putText(combined, f"Collected: {image_count}/{num_images}", (10, combined.shape[0]-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.imshow("Stereo Camera Calibration", combined)

            key = cv2.waitKey(1) & 0xFF

            if key == 27:  # ESC键退出
                break
            elif key == 32:  # 空格键采集
                if left_found and right_found:
                    # 保存图像
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    left_filename = os.path.join(self.output_dir, "left", f"left_{timestamp}.jpg")
                    right_filename = os.path.join(self.output_dir, "right", f"right_{timestamp}.jpg")

                    cv2.imwrite(left_filename, left_frame)
                    cv2.imwrite(right_filename, right_frame)

                    image_count += 1
                    print(f"采集图像对 {image_count}/{num_images}")

                    # 显示成功提示
                    success_msg = np.zeros((100, combined.shape[1], 3), dtype=np.uint8)
                    cv2.putText(success_msg, f"Image Pair {image_count} Saved!",
                               (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.imshow("Success", success_msg)
                    cv2.waitKey(500)
                    cv2.destroyWindow("Success")
                else:
                    print("未检测到完整的棋盘格，请调整位置")

        # 清理资源
        self.cleanup()
        cv2.destroyAllWindows()
        print(f"采集完成! 共采集 {image_count} 对图像")

    def cleanup(self):
        """清理资源"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()

def main():
    """主函数 - 需要根据实际摄像头URL修改"""
    # 示例摄像头URL，需要根据实际情况修改
    left_camera_url = "rtsp://admin:password@192.168.1.100:554/stream1"
    right_camera_url = "rtsp://admin:password@192.168.1.101:554/stream1"

    # 或者使用本地摄像头（测试用）
    # left_camera_url = 0  # 左摄像头索引
    # right_camera_url = 1  # 右摄像头索引

    capture = CameraCalibrationCapture(left_camera_url, right_camera_url)
    capture.capture_calibration_images(num_images=25)

if __name__ == "__main__":
    main()