#!/usr/bin/env python3
"""
测试打印脚本

用于测试OCR捕获工具。持续打印时间戳，模拟正在运行的程序输出。
支持多线程，模拟复杂的程序输出场景。
"""

import threading
import time
import sys
from datetime import datetime


def worker(name: str, delay: float, count: int = None) -> None:
    """
    工作线程：持续打印时间戳
    
    Args:
        name: 线程名称
        delay: 打印间隔（秒）
        count: 打印次数限制，None表示无限
    """
    printed = 0
    while count is None or printed < count:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print(f"[{name}] {now}")
        sys.stdout.flush()  # 确保立即输出
        time.sleep(delay)
        printed += 1


def main():
    """主函数"""
    print("=" * 60)
    print("测试打印程序已启动")
    print("此程序将持续打印时间戳，用于测试OCR捕获工具")
    print("按 Ctrl+C 停止")
    print("=" * 60)
    print()
    
    # 创建多个线程，使用不同的延迟
    threads = []
    delays = [0.5, 0.7, 1.1]
    
    for i, delay in enumerate(delays, start=1):
        t = threading.Thread(
            target=worker,
            args=(f"线程-{i}", delay),
            daemon=True
        )
        threads.append(t)
        t.start()
        print(f"已启动线程 {i}，间隔 {delay} 秒")
    
    print()
    print("开始打印...")
    print()
    
    try:
        # 主线程保持运行
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        print("=" * 60)
        print("程序已停止")
        print("=" * 60)


if __name__ == "__main__":
    main()

