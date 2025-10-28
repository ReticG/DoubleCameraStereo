"""
优化的RTSP摄像头测试脚本（低延迟版本）
"""

import cv2
import numpy as np
import yaml
import sys
import time
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from camera.rtsp_reader import RTSPCameraReader

def load_camera_config():
    """加载摄像头配置"""
    try:
        config_path = Path(__file__).parent / 'config' / 'settings.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config['camera']
    except Exception as e:
        print(f"加载配置文件失败: {e}")
        return None

def test_optimized_rtsp():
    """测试优化的RTSP连接"""
    print("=" * 70)
    print(" " * 20 + "优化的双目摄像头测试")
    print("=" * 70)

    # 加载配置
    camera_config = load_camera_config()
    if camera_config is None:
        print("\n无法加载配置")
        sys.exit(1)

    left_url = camera_config['left']['rtsp_url']
    right_url = camera_config['right']['rtsp_url']
    buffer_size = camera_config.get('buffer_size', 1)

    print(f"\n配置信息:")
    print(f"  左摄像头: {left_url}")
    print(f"  右摄像头: {right_url}")
    print(f"  缓冲区大小: {buffer_size}")
    print(f"\n优化措施:")
    print(f"  ✓ 最小缓冲区 (buffer_size={buffer_size})")
    print(f"  ✓ 帧跳过机制 (丢弃旧帧)")
    print(f"  ✓ 线程安全锁")
    print(f"  ✓ H264解码优化")

    # 创建优化的读取器
    print(f"\n正在连接摄像头...")
    camera_reader = RTSPCameraReader(left_url, right_url, buffer_size=buffer_size)

    if not camera_reader.start():
        print("\n摄像头连接失败")
        sys.exit(1)

    print("\n摄像头连接成功！")
    print("\n控制键:")
    print("  q 或 ESC - 退出")
    print("  s - 保存当前帧")
    print("  d - 显示FPS")
    print("\n" + "=" * 70)

    # 等待摄像头预热
    time.sleep(1)

    # FPS计算
    fps_start_time = time.time()
    fps_frame_count = 0
    current_fps = 0
    show_fps = False
    saved_count = 0

    try:
        while True:
            left_frame, right_frame = camera_reader.get_frames()

            if left_frame is None or right_frame is None:
                continue

            # FPS计算
            fps_frame_count += 1
            elapsed = time.time() - fps_start_time
            if elapsed >= 1.0:
                current_fps = fps_frame_count / elapsed
                fps_frame_count = 0
                fps_start_time = time.time()

            # 添加信息标签
            display_left = left_frame.copy()
            display_right = right_frame.copy()

            cv2.putText(display_left, "Left Camera", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(display_right, "Right Camera", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            if show_fps:
                cv2.putText(display_left, f"FPS: {current_fps:.1f}", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.putText(display_right, f"FPS: {current_fps:.1f}", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            # 调整显示大小（降低显示分辨率以提高性能）
            display_width = 640
            display_height = int(display_left.shape[0] * (display_width / display_left.shape[1]))

            display_left_resized = cv2.resize(display_left, (display_width, display_height))
            display_right_resized = cv2.resize(display_right, (display_width, display_height))

            # 并排显示
            combined = np.hstack([display_left_resized, display_right_resized])
            cv2.imshow("Optimized Stereo Camera (Press Q to exit, S to save, D for FPS)", combined)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q') or key == 27:  # 'q' or ESC
                print("\n用户退出")
                break
            elif key == ord('s'):  # 's' to save
                save_dir = Path('test_frames')
                save_dir.mkdir(exist_ok=True)

                timestamp = time.strftime("%Y%m%d_%H%M%S")
                left_path = save_dir / f'optimized_left_{timestamp}.jpg'
                right_path = save_dir / f'optimized_right_{timestamp}.jpg'

                cv2.imwrite(str(left_path), left_frame)
                cv2.imwrite(str(right_path), right_frame)

                saved_count += 1
                print(f"✓ 保存图像对 #{saved_count} (FPS: {current_fps:.1f})")
            elif key == ord('d'):  # 'd' to toggle FPS display
                show_fps = not show_fps
                status = "显示" if show_fps else "隐藏"
                print(f"FPS显示: {status}")

    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    finally:
        camera_reader.stop()
        cv2.destroyAllWindows()

        print(f"\n测试完成:")
        print(f"  最终FPS: {current_fps:.1f}")
        print(f"  保存图像对: {saved_count}")
        print("=" * 70)

if __name__ == "__main__":
    test_optimized_rtsp()
