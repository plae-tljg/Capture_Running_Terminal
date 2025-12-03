#!/usr/bin/env python3
"""
终端OCR输出捕获工具

通过持续截图终端窗口区域，使用OCR识别文字，并将新出现的文本保存到文件。
适用于程序已经在运行且无法重定向输出的场景。
"""

import time
import argparse
from pathlib import Path
from typing import Optional, Set
from datetime import datetime
import sys

try:
    import pytesseract
    from PIL import Image, ImageGrab, ImageEnhance
except ImportError as e:
    print(f"错误：缺少必要的库。请安装：pip install pytesseract pillow")
    print(f"同时需要安装 tesseract-ocr：sudo apt-get install tesseract-ocr")
    sys.exit(1)


class TerminalOCRCapture:
    """终端OCR捕获器"""
    
    def __init__(
        self,
        output_file: str,
        capture_interval: float = 0.5,
        region: Optional[tuple] = None,
        monitor_index: int = 1,
        lang: str = 'chi_sim+eng'
    ):
        """
        初始化捕获器
        
        Args:
            output_file: 输出文件路径
            capture_interval: 截图间隔（秒）
            region: 截图区域 (x, y, width, height)，None表示全屏
            monitor_index: 显示器索引（1为主显示器）
            lang: OCR语言，默认'chi_sim+eng'（简体中文+英文）
        """
        self.output_file = Path(output_file)
        self.capture_interval = capture_interval
        self.region = region
        self.monitor_index = monitor_index
        self.lang = lang
        
        # 用于去重的已识别文本集合
        self.seen_lines: Set[str] = set()
        
        # 加载已存在的文本（避免重复）
        self._load_existing_text()
        
        print(f"输出文件：{self.output_file}")
        print(f"截图间隔：{self.capture_interval} 秒")
        print(f"OCR语言：{self.lang}")
        if self.region:
            print(f"捕获区域：{self.region}")
        else:
            print(f"捕获整个显示器 {self.monitor_index}")
        print("按 Ctrl+C 停止捕获\n")
    
    def _load_existing_text(self) -> None:
        """加载已存在的文本到seen_lines集合"""
        if self.output_file.exists():
            try:
                with open(self.output_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            self.seen_lines.add(line)
                print(f"已加载 {len(self.seen_lines)} 行现有文本")
            except Exception as e:
                print(f"警告：无法读取现有文件：{e}")
    
    def _capture_screen(self) -> Image.Image:
        """捕获屏幕截图"""
        if self.region:
            # 捕获指定区域
            x, y, width, height = self.region
            bbox = (x, y, x + width, y + height)
            screenshot = ImageGrab.grab(bbox=bbox)
        else:
            # 捕获整个屏幕
            screenshot = ImageGrab.grab()
        
        return screenshot
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """预处理图像以提高OCR识别率"""
        # 转换为灰度图
        if image.mode != 'L':
            image = image.convert('L')
        
        # 放大图像（提高OCR识别率，特别是小字体）
        scale_factor = 2
        new_size = (image.width * scale_factor, image.height * scale_factor)
        # 使用兼容的resize方法
        try:
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        except AttributeError:
            # 旧版本Pillow
            image = image.resize(new_size, Image.LANCZOS)
        
        # 增强对比度
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)  # 增强对比度
        
        # 二值化（黑白化，提高OCR准确率）
        threshold = 128
        image = image.point(lambda p: 255 if p > threshold else 0, mode='1')
        
        return image
    
    def _extract_text(self, image: Image.Image) -> list[str]:
        """从图像中提取文本"""
        # 预处理图像
        processed_image = self._preprocess_image(image)
        
        # 使用pytesseract进行OCR
        # PSM 6: 假设为单一统一文本块（适合终端多行输出）
        # PSM 3: 完全自动页面分割（默认，可能效果更好）
        custom_config = r'--oem 3 --psm 6'
        
        try:
            text = pytesseract.image_to_string(processed_image, config=custom_config, lang=self.lang)
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            # 后处理：合并被错误拆分的行
            lines = self._merge_split_lines(lines)
            return lines
        except Exception as e:
            print(f"OCR错误：{e}")
            # 如果中文语言包不存在，尝试只用英文
            if 'chi_sim' in self.lang:
                try:
                    print("尝试使用英文语言包...")
                    text = pytesseract.image_to_string(processed_image, config=custom_config, lang='eng')
                    lines = [line.strip() for line in text.split('\n') if line.strip()]
                    lines = self._merge_split_lines(lines)
                    return lines
                except Exception as e2:
                    print(f"英文OCR也失败：{e2}")
            return []
    
    def _merge_split_lines(self, lines: list[str]) -> list[str]:
        """合并被错误拆分的行，过滤噪声"""
        if not lines:
            return []
        
        merged = []
        i = 0
        
        while i < len(lines):
            current_line = lines[i]
            
            # 跳过明显的噪声行（单个字符、纯数字等）
            if len(current_line) == 1 and current_line.isdigit():
                i += 1
                continue
            
            # 如果当前行很短（<=3个字符），尝试与下一行合并
            if len(current_line) <= 3 and i + 1 < len(lines):
                next_line = lines[i + 1]
                # 如果下一行也不是很短，合并它们
                if len(next_line) > 3:
                    merged_line = current_line + next_line
                    merged.append(merged_line)
                    i += 2
                    continue
            
            # 检查是否是时间戳的一部分被拆分（如 "2025-12-03" 被拆成 "2025" 和 "-12-03"）
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                # 如果当前行以数字结尾，下一行以 "-" 或 ":" 开头，可能是被拆分的
                if (current_line and current_line[-1].isdigit() and 
                    next_line and next_line[0] in '-: '):
                    merged_line = current_line + next_line
                    merged.append(merged_line)
                    i += 2
                    continue
                
                # 如果当前行以 "[" 结尾，下一行可能是续行
                if current_line.endswith('[') or current_line.endswith('-'):
                    merged_line = current_line + next_line
                    merged.append(merged_line)
                    i += 2
                    continue
            
            # 正常行，直接添加
            merged.append(current_line)
            i += 1
        
        # 再次过滤：移除过短且无意义的行
        filtered = []
        for line in merged:
            # 保留长度>=4的行，或者包含有意义字符的行
            if len(line) >= 4 or any(c.isalnum() for c in line if c not in '[](){}|\\'):
                filtered.append(line)
        
        return filtered
    
    def _save_new_lines(self, lines: list[str]) -> int:
        """保存新出现的行，返回保存的行数"""
        new_lines = []
        for line in lines:
            if line and line not in self.seen_lines:
                self.seen_lines.add(line)
                new_lines.append(line)
        
        if new_lines:
            try:
                with open(self.output_file, 'a', encoding='utf-8') as f:
                    for line in new_lines:
                        f.write(line + '\n')
                    f.flush()
            except Exception as e:
                print(f"写入错误：{e}")
        
        return len(new_lines)
    
    def run(self) -> None:
        """开始捕获循环"""
        try:
            frame_count = 0
            while True:
                frame_count += 1
                
                # 截图
                screenshot = self._capture_screen()
                
                # OCR识别
                lines = self._extract_text(screenshot)
                
                # 保存新行
                new_count = self._save_new_lines(lines)
                
                # 状态输出（可选，避免干扰）
                if frame_count % 10 == 0 or new_count > 0:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{timestamp}] 帧#{frame_count} | 识别到 {len(lines)} 行 | 新增 {new_count} 行", end='\r')
                
                time.sleep(self.capture_interval)
        
        except KeyboardInterrupt:
            print(f"\n\n捕获已停止。共处理 {frame_count} 帧")
            print(f"输出已保存到：{self.output_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='通过OCR捕获终端输出到文本文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  # 捕获整个屏幕
  python terminal_ocr_capture.py -o output.txt
  
  # 捕获指定区域（需要先用鼠标选择区域，或手动指定坐标）
  python terminal_ocr_capture.py -o output.txt -r 100 100 800 600
  
  # 调整捕获间隔（默认0.5秒）
  python terminal_ocr_capture.py -o output.txt -i 1.0
        """
    )
    
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='输出文件路径'
    )
    
    parser.add_argument(
        '-i', '--interval',
        type=float,
        default=0.5,
        help='截图间隔（秒），默认0.5'
    )
    
    parser.add_argument(
        '-r', '--region',
        nargs=4,
        type=int,
        metavar=('X', 'Y', 'WIDTH', 'HEIGHT'),
        help='截图区域：左上角X Y坐标，宽度和高度'
    )
    
    parser.add_argument(
        '-m', '--monitor',
        type=int,
        default=1,
        help='显示器索引（默认1）'
    )
    
    parser.add_argument(
        '-l', '--lang',
        type=str,
        default='chi_sim+eng',
        help='OCR语言，默认chi_sim+eng（简体中文+英文）。可选：eng（仅英文）、chi_sim（仅简体中文）、chi_sim+eng（中英混合）'
    )
    
    args = parser.parse_args()
    
    # 解析区域参数
    region = None
    if args.region:
        region = tuple(args.region)
    
    # 创建捕获器并运行
    capture = TerminalOCRCapture(
        output_file=args.output,
        capture_interval=args.interval,
        region=region,
        monitor_index=args.monitor,
        lang=args.lang
    )
    
    capture.run()


if __name__ == '__main__':
    main()

