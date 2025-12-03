#!/usr/bin/env python3
"""
交互式区域选择工具

帮助用户选择终端窗口区域，输出坐标供 terminal_ocr_capture.py 使用。
"""

import tkinter as tk
import sys


class RegionSelector:
    """区域选择器"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("选择终端区域 - 点击并拖拽选择")
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-alpha', 0.3)
        self.root.configure(bg='black')
        
        self.canvas = tk.Canvas(self.root, highlightthickness=0, cursor="cross")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect = None
        
        self.canvas.bind('<Button-1>', self.on_button_press)
        self.canvas.bind('<B1-Motion>', self.on_move_press)
        self.canvas.bind('<ButtonRelease-1>', self.on_button_release)
        
        self.root.bind('<Escape>', self.cancel)
        self.root.bind('<Return>', self.confirm)
        
        # 显示提示
        self.canvas.create_text(
            self.root.winfo_screenwidth() // 2,
            50,
            text="点击并拖拽选择终端区域，按 Enter 确认，按 Esc 取消",
            fill='white',
            font=('Arial', 16)
        )
        
        self.selected_region = None
    
    def on_button_press(self, event):
        """鼠标按下"""
        self.start_x = event.x
        self.start_y = event.y
        
        if self.rect:
            self.canvas.delete(self.rect)
    
    def on_move_press(self, event):
        """鼠标拖拽"""
        if self.start_x and self.start_y:
            if self.rect:
                self.canvas.delete(self.rect)
            
            self.rect = self.canvas.create_rectangle(
                self.start_x, self.start_y, event.x, event.y,
                outline='red', width=2
            )
    
    def on_button_release(self, event):
        """鼠标释放"""
        if self.start_x and self.start_y:
            x1, y1 = self.start_x, self.start_y
            x2, y2 = event.x, event.y
            
            # 确保坐标顺序正确
            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            self.selected_region = (left, top, width, height)
    
    def cancel(self, event=None):
        """取消选择"""
        self.root.quit()
        sys.exit(1)
    
    def confirm(self, _event=None):
        """确认选择"""
        if self.selected_region:
            self.root.quit()
        else:
            print("请先选择一个区域", file=sys.stderr)
    
    def run(self) -> tuple:
        """运行选择器，返回 (x, y, width, height)"""
        self.root.mainloop()
        return self.selected_region


def main():
    """主函数"""
    print("正在启动区域选择工具...")
    print("提示：窗口会全屏显示，点击并拖拽选择终端区域")
    
    selector = RegionSelector()
    region = selector.run()
    
    if region:
        x, y, width, height = region
        print(f"\n选择的区域：")
        print(f"  X: {x}, Y: {y}, 宽度: {width}, 高度: {height}")
        print(f"\n使用以下命令运行OCR捕获：")
        print(f"python terminal_ocr_capture.py -o output.txt -r {x} {y} {width} {height}")
    else:
        print("未选择区域", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

