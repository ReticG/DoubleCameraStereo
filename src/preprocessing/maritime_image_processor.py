"""
海上场景图像预处理模块
处理海上环境的特殊挑战：雾气、水面反射、光照变化等
"""

import cv2
import numpy as np


class MaritimeImageProcessor:
    """
    海上场景图像预处理器
    包括去雾、对比度增强、眩光减少等功能
    """

    def __init__(self, config=None):
        """
        初始化图像处理器

        Args:
            config: 配置字典，包含预处理参数
        """
        if config is None:
            config = {}

        # 去雾参数
        self.enable_dehazing = config.get('enable_dehazing', True)
        self.omega = config.get('dehazing_omega', 0.85)
        self.t0 = config.get('dehazing_t0', 0.1)

        # 对比度增强参数
        self.enable_contrast = config.get('enable_contrast_enhancement', True)
        self.clahe_clip_limit = config.get('clahe_clip_limit', 3.0)
        self.clahe_grid_size = config.get('clahe_grid_size', 8)

        # 眩光减少参数
        self.enable_glare_reduction = config.get('enable_glare_reduction', True)

        # 创建CLAHE对象
        self.clahe = cv2.createCLAHE(
            clipLimit=self.clahe_clip_limit,
            tileGridSize=(self.clahe_grid_size, self.clahe_grid_size)
        )

        print(f"[MaritimeImageProcessor] 初始化完成")
        print(f"  去雾: {'启用' if self.enable_dehazing else '禁用'}")
        print(f"  对比度增强: {'启用' if self.enable_contrast else '禁用'}")
        print(f"  眩光减少: {'启用' if self.enable_glare_reduction else '禁用'}")

    def process(self, image):
        """
        处理图像

        Args:
            image: 输入图像（BGR格式）

        Returns:
            processed_image: 处理后的图像
        """
        if image is None:
            return None

        processed = image.copy()

        # 1. 去雾处理（如果启用）
        if self.enable_dehazing:
            processed = self._dehaze(processed)

        # 2. 眩光减少（如果启用）
        if self.enable_glare_reduction:
            processed = self._reduce_glare(processed)

        # 3. 对比度增强（如果启用）
        if self.enable_contrast:
            processed = self._enhance_contrast(processed)

        return processed

    def _dehaze(self, image):
        """
        去雾处理 - 使用暗通道先验方法的简化版本

        Args:
            image: 输入图像

        Returns:
            dehazed: 去雾后的图像
        """
        # 转换为float32
        img = image.astype(np.float32) / 255.0

        # 计算暗通道
        dark_channel = self._get_dark_channel(img, 15)

        # 估计大气光
        atmospheric_light = self._estimate_atmospheric_light(img, dark_channel)

        # 估计透射率
        transmission = self._estimate_transmission(img, atmospheric_light, dark_channel)

        # 保持最小透射率
        transmission = np.maximum(transmission, self.t0)

        # 恢复场景辐射度
        dehazed = np.zeros_like(img)
        for i in range(3):
            dehazed[:, :, i] = (img[:, :, i] - atmospheric_light[i]) / transmission + atmospheric_light[i]

        # 裁剪到有效范围
        dehazed = np.clip(dehazed, 0, 1)

        # 转换回uint8
        return (dehazed * 255).astype(np.uint8)

    def _get_dark_channel(self, image, patch_size=15):
        """
        计算图像的暗通道

        Args:
            image: 输入图像（float32, 0-1）
            patch_size: 局部patch大小

        Returns:
            dark_channel: 暗通道
        """
        # 取RGB三个通道的最小值
        min_channel = np.min(image, axis=2)

        # 局部最小值滤波
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (patch_size, patch_size))
        dark_channel = cv2.erode(min_channel, kernel)

        return dark_channel

    def _estimate_atmospheric_light(self, image, dark_channel):
        """
        估计大气光值

        Args:
            image: 输入图像
            dark_channel: 暗通道

        Returns:
            atmospheric_light: 大气光值（3通道）
        """
        # 取暗通道最亮的0.1%像素
        num_pixels = dark_channel.size
        num_brightest = int(max(num_pixels * 0.001, 1))

        # 展平并排序
        dark_vec = dark_channel.ravel()
        indices = np.argpartition(dark_vec, -num_brightest)[-num_brightest:]

        # 在原图中找到对应位置，取最大值
        atmospheric_light = np.zeros(3)
        for i in range(3):
            channel = image[:, :, i].ravel()
            atmospheric_light[i] = np.max(channel[indices])

        return atmospheric_light

    def _estimate_transmission(self, image, atmospheric_light, dark_channel):
        """
        估计透射率

        Args:
            image: 输入图像
            atmospheric_light: 大气光值
            dark_channel: 暗通道

        Returns:
            transmission: 透射率图
        """
        # 归一化图像
        normalized = np.zeros_like(image)
        for i in range(3):
            normalized[:, :, i] = image[:, :, i] / atmospheric_light[i]

        # 计算归一化图像的暗通道
        transmission = 1 - self.omega * self._get_dark_channel(normalized, 15)

        # 引导滤波平滑透射率（简化版，使用双边滤波代替）
        transmission = cv2.bilateralFilter(
            transmission.astype(np.float32), 9, 75, 75
        )

        return transmission

    def _reduce_glare(self, image):
        """
        减少水面反射眩光

        Args:
            image: 输入图像

        Returns:
            reduced: 减少眩光后的图像
        """
        # 转换到HSV空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # 检测高亮区域（高V值，低S值）
        _, _, v = cv2.split(hsv)

        # 创建眩光掩码
        glare_mask = cv2.threshold(v, 200, 255, cv2.THRESH_BINARY)[1]

        # 膨胀掩码以覆盖周边
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        glare_mask = cv2.dilate(glare_mask, kernel, iterations=1)

        # 使用修复算法填充眩光区域
        result = cv2.inpaint(image, glare_mask, 3, cv2.INPAINT_TELEA)

        # 混合原图和修复图
        alpha = 0.7
        result = cv2.addWeighted(result, alpha, image, 1 - alpha, 0)

        return result

    def _enhance_contrast(self, image):
        """
        增强对比度 - 使用CLAHE（对比度受限的自适应直方图均衡化）

        Args:
            image: 输入图像

        Returns:
            enhanced: 增强后的图像
        """
        # 转换到LAB色彩空间
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)

        # 对L通道应用CLAHE
        l_enhanced = self.clahe.apply(l)

        # 合并通道
        lab_enhanced = cv2.merge([l_enhanced, a, b])

        # 转换回BGR
        enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)

        return enhanced

    def adjust_brightness_dynamically(self, image):
        """
        动态调整亮度以应对光照变化

        Args:
            image: 输入图像

        Returns:
            adjusted: 调整后的图像
        """
        # 计算图像平均亮度
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        avg_brightness = np.mean(gray)

        # 目标亮度
        target_brightness = 128

        # 计算调整系数
        adjustment = target_brightness / (avg_brightness + 1e-6)

        # 限制调整范围
        adjustment = np.clip(adjustment, 0.5, 2.0)

        # 调整图像
        adjusted = cv2.convertScaleAbs(image, alpha=adjustment, beta=0)

        return adjusted


class AdaptiveThresholdManager:
    """
    自适应阈值管理器
    根据环境条件动态调整检测阈值
    """

    def __init__(self, base_threshold=0.25, min_threshold=0.15, max_threshold=0.5):
        """
        初始化阈值管理器

        Args:
            base_threshold: 基础阈值
            min_threshold: 最小阈值
            max_threshold: 最大阈值
        """
        self.base_threshold = base_threshold
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
        self.current_threshold = base_threshold

        # 环境状态历史
        self.brightness_history = []
        self.contrast_history = []
        self.history_size = 30

        print(f"[AdaptiveThresholdManager] 初始化完成")
        print(f"  基础阈值: {base_threshold}")
        print(f"  范围: [{min_threshold}, {max_threshold}]")

    def update(self, image):
        """
        根据图像条件更新阈值

        Args:
            image: 输入图像

        Returns:
            threshold: 当前阈值
        """
        # 计算图像特征
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 亮度
        brightness = np.mean(gray)
        self.brightness_history.append(brightness)

        # 对比度（标准差）
        contrast = np.std(gray)
        self.contrast_history.append(contrast)

        # 保持历史记录大小
        if len(self.brightness_history) > self.history_size:
            self.brightness_history.pop(0)
            self.contrast_history.pop(0)

        # 计算平均亮度和对比度
        avg_brightness = np.mean(self.brightness_history)
        avg_contrast = np.mean(self.contrast_history)

        # 根据条件调整阈值
        threshold = self.base_threshold

        # 低亮度或低对比度时降低阈值
        if avg_brightness < 80:
            threshold -= 0.05
        elif avg_brightness > 180:
            threshold += 0.05

        if avg_contrast < 30:
            threshold -= 0.05
        elif avg_contrast > 70:
            threshold += 0.05

        # 限制范围
        threshold = np.clip(threshold, self.min_threshold, self.max_threshold)

        # 平滑更新
        self.current_threshold = 0.8 * self.current_threshold + 0.2 * threshold

        return self.current_threshold

    def get_threshold(self):
        """获取当前阈值"""
        return self.current_threshold


# 测试代码
if __name__ == "__main__":
    # 创建处理器
    config = {
        'enable_dehazing': True,
        'enable_contrast_enhancement': True,
        'enable_glare_reduction': True,
        'clahe_clip_limit': 3.0,
        'clahe_grid_size': 8
    }

    processor = MaritimeImageProcessor(config)

    # 测试图像（需要实际的海上图像）
    # image = cv2.imread("maritime_test.jpg")
    # if image is not None:
    #     processed = processor.process(image)
    #     cv2.imshow("Original", image)
    #     cv2.imshow("Processed", processed)
    #     cv2.waitKey(0)
    #     cv2.destroyAllWindows()

    print("MaritimeImageProcessor 模块已准备就绪")
