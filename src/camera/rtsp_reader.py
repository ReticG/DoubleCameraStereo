import cv2
import numpy as np
import threading
import time

class RTSPCameraReader:
    """
    双目摄像头RTSP流读取器（优化版，低延迟）
    """

    def __init__(self, left_camera_url, right_camera_url, buffer_size=1):
        """
        初始化双目摄像头读取器

        Args:
            left_camera_url: 左摄像头RTSP地址
            right_camera_url: 右摄像头RTSP地址
            buffer_size: 缓冲区大小（设为1以减少延迟）
        """
        self.left_url = left_camera_url
        self.right_url = right_camera_url
        self.buffer_size = buffer_size
        self.left_cap = None
        self.right_cap = None
        self.left_frame = None
        self.right_frame = None
        self.is_running = False
        self.left_thread = None
        self.right_thread = None
        self.frame_lock = threading.Lock()

    def connect(self):
        """连接摄像头（低延迟配置）"""
        try:
            # 使用CAP_FFMPEG后端，支持更多参数
            # 连接左摄像头
            self.left_cap = cv2.VideoCapture(self.left_url, cv2.CAP_FFMPEG)

            # 设置低延迟参数
            self.left_cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)  # 最小缓冲
            self.left_cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'H264'))  # H264编码

            if not self.left_cap.isOpened():
                raise Exception(f"无法连接左摄像头: {self.left_url}")

            # 连接右摄像头
            self.right_cap = cv2.VideoCapture(self.right_url, cv2.CAP_FFMPEG)

            # 设置低延迟参数
            self.right_cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)  # 最小缓冲
            self.right_cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'H264'))  # H264编码

            if not self.right_cap.isOpened():
                raise Exception(f"无法连接右摄像头: {self.right_url}")

            print("双目摄像头连接成功（低延迟模式）")
            return True

        except Exception as e:
            print(f"摄像头连接失败: {e}")
            return False

    def _read_left_camera(self):
        """读取左摄像头帧（优化版：连续读取最新帧）"""
        while self.is_running:
            # 连续读取丢弃旧帧，只保留最新帧
            ret = False
            for _ in range(2):  # 跳过旧帧
                ret, frame = self.left_cap.read()

            if ret and frame is not None:
                with self.frame_lock:
                    self.left_frame = frame

    def _read_right_camera(self):
        """读取右摄像头帧（优化版：连续读取最新帧）"""
        while self.is_running:
            # 连续读取丢弃旧帧，只保留最新帧
            ret = False
            for _ in range(2):  # 跳过旧帧
                ret, frame = self.right_cap.read()

            if ret and frame is not None:
                with self.frame_lock:
                    self.right_frame = frame

    def start(self):
        """开始读取摄像头"""
        if not self.connect():
            return False

        self.is_running = True

        # 启动读取线程
        self.left_thread = threading.Thread(target=self._read_left_camera)
        self.right_thread = threading.Thread(target=self._read_right_camera)

        self.left_thread.daemon = True
        self.right_thread.daemon = True

        self.left_thread.start()
        self.right_thread.start()

        print("摄像头读取线程已启动")
        return True

    def get_frames(self):
        """获取当前帧（线程安全）"""
        with self.frame_lock:
            return self.left_frame, self.right_frame

    def stop(self):
        """停止读取"""
        self.is_running = False

        if self.left_thread:
            self.left_thread.join(timeout=1.0)
        if self.right_thread:
            self.right_thread.join(timeout=1.0)

        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()

        print("摄像头已停止")

# 使用示例
if __name__ == "__main__":
    # RTSP URL示例
    left_url = "rtsp://192.168.1.100:554/stream1"
    right_url = "rtsp://192.168.1.101:554/stream1"

    camera_reader = RTSPCameraReader(left_url, right_url)

    if camera_reader.start():
        try:
            while True:
                left_frame, right_frame = camera_reader.get_frames()

                if left_frame is not None and right_frame is not None:
                    # 显示图像
                    cv2.imshow('Left Camera', left_frame)
                    cv2.imshow('Right Camera', right_frame)

                    # 按'q'退出
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break

                time.sleep(0.03)  # 控制显示频率

        except KeyboardInterrupt:
            print("程序被用户中断")
        finally:
            camera_reader.stop()
            cv2.destroyAllWindows()