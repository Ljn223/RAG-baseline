#!/usr/bin/env python
"""
监控测试集生成进度
"""
import os
import time
import json
from datetime import datetime

def monitor_progress():
    """监控测试集生成进度"""
    test_set_path = "data/test_set/test_set.json"
    log_path = "logs/test_set_generation.log"

    print("=" * 60)
    print("测试集生成进度监控")
    print("=" * 60)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("")

    while True:
        # 检查测试集文件
        if os.path.exists(test_set_path):
            try:
                with open(test_set_path, 'r', encoding='utf-8') as f:
                    test_set = json.load(f)
                    count = len(test_set)
                    print(f"\r✅ 已生成 {count}/100 个问题", end="", flush=True)

                    if count >= 100:
                        print("\n")
                        print("=" * 60)
                        print("✅ 测试集生成完成！")
                        print("=" * 60)
                        break
            except:
                pass

        # 检查日志
        if os.path.exists(log_path):
            try:
                with open(log_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if lines:
                        last_line = lines[-1].strip()
                        if "Generating" in last_line or "processing" in last_line.lower():
                            print(f"\r⏳ 正在处理: {last_line[:60]}...", end="", flush=True)
            except:
                pass

        time.sleep(5)

if __name__ == "__main__":
    try:
        monitor_progress()
    except KeyboardInterrupt:
        print("\n\n监控已停止")
