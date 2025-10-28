"""快速测试摄像头连接 - 无GUI版本"""
import cv2
import sys

def test_camera(url, name):
    """测试单个摄像头"""
    print(f"\n测试{name}摄像头: {url}")
    cap = cv2.VideoCapture(url)

    if not cap.isOpened():
        print(f"  ❌ 连接失败")
        return False

    # 尝试读取3帧
    success_count = 0
    for i in range(3):
        ret, frame = cap.read()
        if ret and frame is not None:
            success_count += 1

    cap.release()

    if success_count > 0:
        print(f"  ✓ 连接成功 (成功读取 {success_count}/3 帧)")
        if frame is not None:
            print(f"  分辨率: {frame.shape[1]}x{frame.shape[0]}")
        return True
    else:
        print(f"  ❌ 无法读取图像")
        return False

# 测试摄像头
left_url = "rtsp://admin:gjc200205@169.254.96.47:554/stream1"
right_url = "rtsp://admin:gjc200205@169.254.110.175:554/stream1"

print("=" * 60)
print("快速摄像头连接测试")
print("=" * 60)

left_ok = test_camera(left_url, "左")
right_ok = test_camera(right_url, "右")

print("\n" + "=" * 60)
if left_ok and right_ok:
    print("✓ 两个摄像头都正常工作")
    print("可以运行主程序: python src/main.py")
else:
    print("❌ 摄像头连接存在问题")
    if not left_ok:
        print("  - 左摄像头连接失败")
    if not right_ok:
        print("  - 右摄像头连接失败")
print("=" * 60)

sys.exit(0 if (left_ok and right_ok) else 1)
