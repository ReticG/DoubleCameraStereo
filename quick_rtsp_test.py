"""
快速RTSP连接测试（无GUI）
仅测试摄像头连接性，不显示视频窗口
"""

import cv2
import yaml
import sys
import io
from pathlib import Path

# 设置UTF-8编码输出
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def load_camera_config():
    """加载摄像头配置"""
    try:
        config_path = Path('config/settings.yaml')
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config['camera']
    except Exception as e:
        print(f"[ERROR] 加载配置文件失败: {e}")
        return None

def test_camera_quick(url, name, timeout=10):
    """快速测试摄像头连接（无GUI）"""
    print(f"\n正在测试{name}摄像头...")
    print(f"   RTSP地址: {url[:30]}...")

    cap = cv2.VideoCapture(url)

    # 设置超时
    cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout * 1000)
    cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout * 1000)

    if not cap.isOpened():
        print(f"   [ERROR] 无法连接{name}摄像头")
        return False

    # 读取几帧测试
    success_count = 0
    for i in range(5):
        ret, frame = cap.read()
        if ret and frame is not None:
            success_count += 1

    cap.release()

    if success_count == 0:
        print(f"   [ERROR] {name}摄像头连接成功但无法读取图像")
        return False

    print(f"   [SUCCESS] {name}摄像头连接成功（成功读取 {success_count}/5 帧）")
    return True

def main():
    print("=" * 70)
    print(" " * 20 + "快速RTSP连接测试")
    print("=" * 70)

    # 加载配置
    camera_config = load_camera_config()
    if camera_config is None:
        sys.exit(1)

    left_url = camera_config['left']['rtsp_url']
    right_url = camera_config['right']['rtsp_url']

    print("\n正在测试摄像头连接...")
    print("注意: 这可能需要几秒钟时间")

    # 测试左摄像头
    left_ok = test_camera_quick(left_url, "左", timeout=10)

    # 测试右摄像头
    right_ok = test_camera_quick(right_url, "右", timeout=10)

    print("\n" + "=" * 70)
    print(" " * 25 + "测试结果")
    print("=" * 70)

    if left_ok and right_ok:
        print("[SUCCESS] 两个摄像头都连接成功！")
        print("\n建议:")
        print("  运行完整GUI测试: python test_rtsp_connection.py")
        print("  运行主程序: python src/main.py")
        return 0
    else:
        print("[ERROR] 摄像头连接失败")
        print("\n故障排查:")
        print("  1. 检查摄像头是否在线（ping IP地址）")
        print("  2. 检查RTSP端口是否开放（通常是554）")
        print("  3. 验证用户名和密码")
        print("  4. 使用VLC播放器测试RTSP地址")
        print("  5. 检查防火墙设置")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
