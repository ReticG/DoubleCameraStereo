"""
YOLO模型下载脚本
用于下载更强大的YOLOv8模型以提高远距离检测能力
"""

from ultralytics import YOLO
import os


def download_model(model_name):
    """
    下载YOLO模型

    Args:
        model_name: 模型名称（如 'yolov8m.pt'）
    """
    print(f"\n正在下载 {model_name}...")
    print(f"这可能需要几分钟，请耐心等待...")

    try:
        # 创建模型对象会自动下载
        model = YOLO(model_name)

        # 检查文件是否存在
        if os.path.exists(model_name):
            file_size = os.path.getsize(model_name) / (1024 * 1024)  # MB
            print(f"✓ {model_name} 下载成功！")
            print(f"  文件大小: {file_size:.1f} MB")
            print(f"  位置: {os.path.abspath(model_name)}")
            return True
        else:
            print(f"× {model_name} 下载失败")
            return False

    except Exception as e:
        print(f"× 下载出错: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("          YOLOv8 模型下载工具")
    print("=" * 60)
    print()
    print("可用模型:")
    print("  1. yolov8n.pt - 6MB   (轻量级，速度最快)")
    print("  2. yolov8s.pt - 22MB  (小型，速度快)")
    print("  3. yolov8m.pt - 52MB  (中等，推荐海上使用) ⭐推荐")
    print("  4. yolov8l.pt - 88MB  (大型，精度高)")
    print("  5. yolov8x.pt - 136MB (超大，精度最高)")
    print()

    choice = input("请选择要下载的模型 (输入数字 1-5，默认3): ").strip()

    models = {
        '1': 'yolov8n.pt',
        '2': 'yolov8s.pt',
        '3': 'yolov8m.pt',
        '4': 'yolov8l.pt',
        '5': 'yolov8x.pt',
        '': 'yolov8m.pt'  # 默认
    }

    if choice not in models:
        print(f"无效选择，使用默认模型: yolov8m.pt")
        choice = '3'

    model_name = models[choice]

    # 下载模型
    success = download_model(model_name)

    if success:
        print()
        print("=" * 60)
        print("下一步操作:")
        print(f"1. 编辑 config/maritime_settings.yaml")
        print(f"2. 修改 model_path: \"{model_name}\"")
        print(f"3. 运行 python start_maritime.py")
        print("=" * 60)
    else:
        print()
        print("下载失败，请检查网络连接或手动下载")
        print("手动下载地址: https://github.com/ultralytics/assets/releases")


if __name__ == "__main__":
    main()
