#!/usr/bin/env python3
"""
双目相机标定图像采集脚本
- 标定板：10×7格子，70mm格长
- 采集范围：0.9m起，步长30cm
"""

import cv2
import numpy as np
import yaml
import os
import time
from pathlib import Path

# 添加项目路径
import sys
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir / 'src'))

from camera.rtsp_reader import RTSPCameraReader

class CalibrationCapture:
    def __init__(self):
        # 加载配置
        with open('config/settings.yaml', 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # 创建输出目录
        self.left_dir = Path('calibration_images/left')
        self.right_dir = Path('calibration_images/right')
        self.left_dir.mkdir(parents=True, exist_ok=True)
        self.right_dir.mkdir(parents=True, exist_ok=True)

        # 标定板参数
        # 10×7格子 = 9×6内角点
        self.chessboard_size = (9, 6)  # 内角点数量（格子数-1）
        self.square_size = 70  # mm

        # 采集参数
        self.start_distance = 0.9  # 起始距离（米）
        self.distance_step = 0.3   # 距离步长（米）
        self.horizontal_step = 0.3 # 水平平移步长（米）

        # 水平位置：左(-30cm)、中心(0)、右(+30cm)
        self.horizontal_positions = ['left', 'center', 'right']
        self.horizontal_labels = {'left': '左-30cm', 'center': '中心', 'right': '右+30cm'}

        # 每个位置采集5个角度
        self.angles_per_position = 5
        self.angle_labels = ['正面', '左倾', '右倾', '上倾', '下倾']

        self.current_image_count = 0
        self.distance_index = 0
        self.horizontal_index = 1  # 从中心位置开始（近距离只用中心）
        self.angle_index = 0

        print("="*60)
        print("双目相机标定图像采集")
        print("="*60)
        print(f"标定板：10×7 格子 = {self.chessboard_size[0]}×{self.chessboard_size[1]} 内角点")
        print(f"格子大小：{self.square_size}mm")
        print(f"起始距离：{self.start_distance}m")
        print(f"距离步长：{self.distance_step}m")
        print(f"水平平移：左、中心、右（步长{self.horizontal_step}m）")
        print(f"每个位置采集：{self.angles_per_position}个角度")
        print(f"注意：0.9m和1.2m只采集中心位置（视野限制）")
        print(f"预计总数：2×1×5 + 8×3×5 = 130张")
        print("="*60)

    def initialize_camera(self):
        """初始化相机"""
        camera_config = self.config['camera']
        self.camera_reader = RTSPCameraReader(
            camera_config['left']['rtsp_url'],
            camera_config['right']['rtsp_url'],
            buffer_size=1
        )

        if not self.camera_reader.start():
            print("❌ 相机启动失败！")
            return False

        print("✓ 相机启动成功")
        time.sleep(2)  # 等待相机稳定
        return True

    def _need_horizontal_shift(self, distance_idx):
        """判断当前距离是否需要水平平移

        Args:
            distance_idx: 距离索引（0=0.9m, 1=1.2m, 2=1.5m, ...）

        Returns:
            bool: True表示需要左右平移，False表示只用中心位置
        """
        # 0.9m和1.2m（索引0和1）视野太窄，只用中心位置
        return distance_idx >= 2

    def detect_chessboard(self, image):
        """检测棋盘格"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 寻找棋盘格角点
        ret, corners = cv2.findChessboardCorners(
            gray,
            self.chessboard_size,
            cv2.CALIB_CB_ADAPTIVE_THRESH +
            cv2.CALIB_CB_NORMALIZE_IMAGE +
            cv2.CALIB_CB_FAST_CHECK
        )

        if ret:
            # 精细化角点位置
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)

        return ret, corners

    def draw_chessboard(self, image, ret, corners):
        """在图像上绘制检测结果"""
        display = image.copy()
        if ret:
            cv2.drawChessboardCorners(display, self.chessboard_size, corners, ret)
            cv2.putText(display, "Detected!", (50, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        else:
            cv2.putText(display, "Not Detected", (50, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        return display

    def capture_and_save(self, left, right, distance_idx, horizontal_idx, angle_idx):
        """保存图像"""
        # 生成文件名：distance_horizontal_angle_timestamp
        # 例如：d03_hC_a2_t1234567890.png = 距离3(1.5m)_中心_角度2(右倾)
        timestamp = int(time.time() * 1000)
        h_code = ['L', 'C', 'R'][horizontal_idx]  # L=左, C=中心, R=右
        filename = f"d{distance_idx:02d}_h{h_code}_a{angle_idx}_t{timestamp}.png"

        left_path = self.left_dir / filename
        right_path = self.right_dir / filename

        cv2.imwrite(str(left_path), left)
        cv2.imwrite(str(right_path), right)

        self.current_image_count += 1

        # 详细信息
        distance_m = self.start_distance + distance_idx * self.distance_step
        h_pos = self.horizontal_labels[self.horizontal_positions[horizontal_idx]]
        angle = self.angle_labels[angle_idx]
        print(f"✓ [{self.current_image_count:3d}] {distance_m:.1f}m | {h_pos} | {angle} -> {filename}")

    def run(self):
        """运行采集"""
        if not self.initialize_camera():
            return

        print("\n" + "="*60)
        print("采集指南：")
        print("="*60)
        print("1. 将标定板放在指定距离和水平位置")
        print(f"2. 距离：{self.start_distance}m 起，步长 {self.distance_step}m")
        print(f"3. 水平位置：左(-30cm)、中心、右(+30cm)")
        print("4. 每个位置采集5个角度：")
        print("   ① 正面")
        print("   ② 向左倾斜 (~15度)")
        print("   ③ 向右倾斜 (~15度)")
        print("   ④ 向上倾斜 (~15度)")
        print("   ⑤ 向下倾斜 (~15度)")
        print("\n采集顺序示例：")
        print("  距离0.9m (只中心):")
        print("    → 中心: 5个角度")
        print("  距离1.2m (只中心):")
        print("    → 中心: 5个角度")
        print("  距离1.5m (3位置):")
        print("    → 左侧(-30cm): 5个角度")
        print("    → 中心: 5个角度")
        print("    → 右侧(+30cm): 5个角度")
        print("  距离1.8m-3.6m:")
        print("    → 同样3位置×5角度")
        print("\n操作说明：")
        print("  [空格键] - 采集当前图像")
        print("  [h] - 切换到下一个水平位置")
        print("  [n] - 切换到下一个距离")
        print("  [s] - 保存当前图像（调试用）")
        print("  [1-9] - 调整内角点数量（调试）")
        print("  [q] - 退出")
        print("="*60)
        print("\n如果一直检测不到，可能原因：")
        print(f"  1. 棋盘格参数设置错误（当前 {self.chessboard_size[0]}×{self.chessboard_size[1]} 内角点）")
        print("  2. 标定板太小或太远（建议0.9m-1.5m距离测试）")
        print("  3. 光照不足")
        print("  4. 图像模糊或标定板不平整")
        print("\n按 's' 可保存当前图像到 debug/ 文件夹进行分析")
        print("="*60)

        cv2.namedWindow('Left Camera', cv2.WINDOW_NORMAL)
        cv2.namedWindow('Right Camera', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('Left Camera', 640, 480)
        cv2.resizeWindow('Right Camera', 640, 480)

        while True:
            # 读取图像
            left, right = self.camera_reader.get_frames()
            if left is None or right is None:
                time.sleep(0.01)
                continue

            # 使用原始分辨率检测（不缩放），提高检测率
            # left_small = cv2.resize(left, (640, 360))
            # right_small = cv2.resize(right, (640, 360))

            # 检测棋盘格（使用原始图像）
            left_ret, left_corners = self.detect_chessboard(left)
            right_ret, right_corners = self.detect_chessboard(right)

            # 绘制检测结果
            left_display = self.draw_chessboard(left, left_ret, left_corners)
            right_display = self.draw_chessboard(right, right_ret, right_corners)

            # 缩小显示尺寸（原始图像太大）
            display_size = (960, 540)
            left_display = cv2.resize(left_display, display_size)
            right_display = cv2.resize(right_display, display_size)

            # 显示当前状态
            current_distance_m = self.start_distance + self.distance_index * self.distance_step
            current_h_pos = self.horizontal_labels[self.horizontal_positions[self.horizontal_index]]
            current_angle = self.angle_labels[self.angle_index]

            # 第一行：距离 | 水平位置 | 角度
            status_line1 = f"{current_distance_m:.1f}m | {current_h_pos} | {current_angle}({self.angle_index+1}/5)"
            cv2.putText(left_display, status_line1, (30, 100),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # 第二行：总进度
            # 0.9m和1.2m只有中心: 2×1×5=10
            # 1.5m-3.6m有3位置: 8×3×5=120
            # 总计: 130张
            total_images_needed = 130
            progress_pct = (self.current_image_count / total_images_needed) * 100
            status_line2 = f"Progress: {self.current_image_count}/{total_images_needed} ({progress_pct:.1f}%)"
            cv2.putText(left_display, status_line2, (30, 140),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # 显示是否可以采集
            if left_ret and right_ret:
                cv2.putText(left_display, "Ready! Press SPACE", (30, 180),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(right_display, "Ready! Press SPACE", (30, 180),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

            cv2.imshow('Left Camera', left_display)
            cv2.imshow('Right Camera', right_display)

            # 按键处理
            key = cv2.waitKey(1) & 0xFF

            if key == ord(' '):  # 空格键：采集
                if left_ret and right_ret:
                    self.capture_and_save(left, right, self.distance_index,
                                         self.horizontal_index, self.angle_index)

                    # 采集后刷新RTSP缓冲区，避免延迟导致不同步
                    print("  刷新缓冲区...")
                    for _ in range(5):  # 丢弃5帧旧数据
                        self.camera_reader.get_frames()
                        time.sleep(0.05)
                    print("  ✓ 缓冲区已刷新")

                    # 进入下一个角度
                    self.angle_index += 1

                    if self.angle_index >= self.angles_per_position:
                        # 当前位置的所有角度采集完成
                        current_h_pos = self.horizontal_labels[self.horizontal_positions[self.horizontal_index]]
                        print(f"\n✓ 当前位置({current_h_pos})的5个角度采集完成！")

                        # 判断是否需要水平平移
                        need_shift = self._need_horizontal_shift(self.distance_index)

                        # 自动进入下一个水平位置
                        self.angle_index = 0

                        if need_shift:
                            # 需要左右平移：中心 -> 右侧 -> 完成
                            self.horizontal_index += 1
                            if self.horizontal_index >= len(self.horizontal_positions):
                                # 当前距离的所有位置采集完成
                                current_distance_m = self.start_distance + self.distance_index * self.distance_step
                                next_distance_m = current_distance_m + self.distance_step
                                print(f"✓✓ 距离 {current_distance_m:.1f}m 全部采集完成（3位置）！")
                                print(f"→ 请将标定板移动到 {next_distance_m:.1f}m，按 [n] 继续\n")
                                # 重置为下一距离的起始位置（取决于下一距离是否需要平移）
                                next_need_shift = self._need_horizontal_shift(self.distance_index + 1)
                                self.horizontal_index = 0 if next_need_shift else 1
                            else:
                                # 切换到下一个水平位置
                                next_h_pos = self.horizontal_labels[self.horizontal_positions[self.horizontal_index]]
                                print(f"→ 请将标定板移动到 {next_h_pos}，然后继续采集5个角度\n")
                        else:
                            # 近距离只用中心位置，直接完成
                            current_distance_m = self.start_distance + self.distance_index * self.distance_step
                            next_distance_m = current_distance_m + self.distance_step
                            print(f"✓✓ 距离 {current_distance_m:.1f}m 全部采集完成（仅中心位置）！")
                            print(f"→ 请将标定板移动到 {next_distance_m:.1f}m，按 [n] 继续\n")
                            # 保持horizontal_index=1（中心），除非下一距离需要平移
                            next_need_shift = self._need_horizontal_shift(self.distance_index + 1)
                            self.horizontal_index = 0 if next_need_shift else 1

                else:
                    print("❌ 未检测到棋盘格，无法采集！")

            elif key == ord('h'):  # h键：手动切换水平位置
                self.angle_index = 0
                self.horizontal_index = (self.horizontal_index + 1) % len(self.horizontal_positions)
                h_pos = self.horizontal_labels[self.horizontal_positions[self.horizontal_index]]
                print(f"\n→ 切换到水平位置: {h_pos}")

            elif key == ord('n'):  # n键：切换到下一个距离
                self.angle_index = 0
                self.distance_index += 1
                current_distance_m = self.start_distance + self.distance_index * self.distance_step

                # 根据新距离决定起始位置
                need_shift = self._need_horizontal_shift(self.distance_index)
                self.horizontal_index = 0 if need_shift else 1

                if need_shift:
                    print(f"\n→ 切换到距离 {current_distance_m:.1f}m，从左侧位置开始")
                else:
                    print(f"\n→ 切换到距离 {current_distance_m:.1f}m，只采集中心位置")

            elif key == ord('q'):  # q键：退出
                break

        # 清理
        self.camera_reader.stop()
        cv2.destroyAllWindows()

        print("\n" + "="*60)
        print("采集完成！")
        print("="*60)
        print(f"总共采集：{self.current_image_count} 组图像")
        print(f"左相机图像：{self.left_dir}")
        print(f"右相机图像：{self.right_dir}")
        print("\n下一步：")
        print("1. 在MATLAB中打开Camera Calibrator")
        print("2. 选择 Stereo Camera Calibrator")
        print("3. 加载 calibration_images/left 和 calibration_images/right")
        print(f"4. 设置棋盘格参数：{self.chessboard_size[0]}×{self.chessboard_size[1]}, {self.square_size}mm")
        print("5. 运行标定并导出参数")
        print("="*60)

if __name__ == "__main__":
    capture = CalibrationCapture()
    capture.run()
