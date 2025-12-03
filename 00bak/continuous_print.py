#!/usr/bin/env python3
import threading
import time
from datetime import datetime


def worker(name: str, delay: float) -> None:
    while True:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        print(f"[{name}] {now}")
        time.sleep(delay)


def main() -> None:
    threads = []
    for i, delay in enumerate((0.5, 0.7, 1.1), start=1):
        t = threading.Thread(target=worker, args=(f"thread-{i}", delay), daemon=True)
        threads.append(t)
        t.start()

    while True:
        time.sleep(10)


if __name__ == "__main__":
    main()

