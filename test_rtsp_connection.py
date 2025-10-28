"""
RTSP摄像头连接测试脚本
用于验证双目摄像头连接是否正常
"""

import cv2
import numpy as np
import yaml
import sys
from pathlib import Path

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

def test_single_camera(url, camera_name):
    """测试单个摄像头连接"""
    print(f"\n正在测试{camera_name}摄像头...")
    print(f"RTSP地址: {url}")

    cap = cv2.VideoCapture(url)

    if not cap.isOpened():
        print(f"[ERROR] 无法连接{camera_name}摄像头")
        return False

    # 读取一帧测试
    ret, frame = cap.read()

    if not ret or frame is None:
        print(f"[ERROR] {camera_name}摄像头连接成功但无法读取图像")
        cap.release()
        return False

    print(f"[SUCCESS] {camera_name}摄像头连接成功")
    print(f"   分辨率: {frame.shape[1]} x {frame.shape[0]}")
    print(f"   FPS: {cap.get(cv2.CAP_PROP_FPS)}")

    cap.release()
    return True

def test_stereo_cameras(left_url, right_url):
    """测试双目摄像头同步"""
    print("\n=== 开始测试双目摄像头同步 ===")

    left_cap = cv2.VideoCapture(left_url)
    right_cap = cv2.VideoCapture(right_url)

    if not left_cap.isOpened() or not right_cap.isOpened():
        print("[ERROR] 无法同时打开两个摄像头")
        left_cap.release()
        right_cap.release()
        return False

    print("[SUCCESS] 两个摄像头同时连接成功")
    print("\n按 'q' 或 'ESC' 退出测试")
    print("按 's' 保存当前帧")

    frame_count = 0
    saved_count = 0

    while True:
        ret_left, frame_left = left_cap.read()
        ret_right, frame_right = right_cap.read()

        if not ret_left or not ret_right:
            print("警告: 无法读取图像帧")
            break

        frame_count += 1

        # 在图像上添加标签
        cv2.putText(frame_left, "Left Camera", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame_right, "Right Camera", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.putText(frame_left, f"Frame: {frame_count}", (10, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.putText(frame_right, f"Frame: {frame_count}", (10, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

        # 调整显示大小
        display_width = 640
        display_height = int(frame_left.shape[0] * (display_width / frame_left.shape[1]))

        frame_left_resized = cv2.resize(frame_left, (display_width, display_height))
        frame_right_resized = cv2.resize(frame_right, (display_width, display_height))

        # 并排显示
        combined = np.hstack([frame_left_resized, frame_right_resized])

        cv2.imshow("Stereo Camera Test (Press Q to exit, S to save)", combined)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q') or key == 27:  # 'q' or ESC
            print("\n用户退出测试")
            break
        elif key == ord('s'):  # 's' to save
            # 保存图像对
            save_dir = Path('test_frames')
            save_dir.mkdir(exist_ok=True)

            left_path = save_dir / f'test_left_{saved_count:03d}.jpg'
            right_path = save_dir / f'test_right_{saved_count:03d}.jpg'

            cv2.imwrite(str(left_path), frame_left)
            cv2.imwrite(str(right_path), frame_right)

            saved_count += 1
            print(f"[SUCCESS] 保存图像对 #{saved_count} 到 {save_dir}")

    left_cap.release()
    right_cap.release()
    cv2.destroyAllWindows()

    print(f"\n测试完成:")
    print(f"  总帧数: {frame_count}")
    print(f"  保存图像对: {saved_count}")

    return True

def main():
    print("=" * 60)
    print("双目摄像头连接测试")
    print("=" * 60)

    # 加载配置
    camera_config = load_camera_config()

    if camera_config is None:
        print("\n[ERROR] 无法加载摄像头配置")
        print("请检查 config/settings.yaml 文件")
        sys.exit(1)

    left_url = camera_config['left']['rtsp_url']
    right_url = camera_config['right']['rtsp_url']

    print(f"\n配置信息:")
    print(f"  左摄像头: {left_url}")
    print(f"  右摄像头: {right_url}")

    # 测试单个摄像头
    left_ok = test_single_camera(left_url, "左")
    right_ok = test_single_camera(right_url, "右")

    if not (left_ok and right_ok):
        print("\n[ERROR] 摄像头连接测试失败")
        print("\n故障排查建议:")
        print("1. 检查RTSP地址是否正确")
        print("2. 确保摄像头在同一网络")
        print("3. 使用VLC播放器测试RTSP流")
        print("4. 检查防火墙设置")
        print("5. 如果使用USB摄像头，将RTSP URL改为数字（如 0, 1）")
        sys.exit(1)

    # 测试同步
    print("\n" + "=" * 60)
    test_stereo_cameras(left_url, right_url)

    print("\n" + "=" * 60)
    print("[SUCCESS] 所有测试完成！")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        cv2.destroyAllWindows()
    except Exception as e:
        print(f"\n[ERROR] 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
