#!/usr/bin/env python3
"""
快速测试脚本 - 验证应用能否正常启动
"""

import sys
import os

# 设置工作目录
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 设置标准输出编码为 UTF-8 (Windows 兼容)
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def test_imports():
    """测试依赖导入"""
    print("测试依赖导入...")
    try:
        import pystray
        print("  ✓ pystray 已安装")
    except ImportError:
        print("  ✗ pystray 未安装")
        return False
    
    try:
        from PIL import Image
        print("  ✓ Pillow 已安装")
    except ImportError:
        print("  ✗ Pillow 未安装")
        return False
    
    try:
        import psutil
        print("  ✓ psutil 已安装")
    except ImportError:
        print("  ✗ psutil 未安装")
        return False
    
    return True

def test_config():
    """测试配置文件"""
    print("\n测试配置文件...")
    try:
        import json
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        print("  ✓ config.json 加载成功")
        print(f"    - 刷新间隔: {config.get('refresh_interval', 5)}秒")
        print(f"    - 思考超时: {config.get('thinking_timeout', 300)}秒")
        print(f"    - 监控路径: {len(config.get('session_paths', []))}个")
        return True
    except Exception as e:
        print(f"  ✗ 配置文件错误: {e}")
        return False

def test_monitor():
    """测试监控器"""
    print("\n测试监控器...")
    try:
        from main import SessionMonitor
        monitor = SessionMonitor()
        sessions = monitor.update()
        summary = monitor.get_status_summary()
        
        print(f"  ✓ 监控器初始化成功")
        print(f"    - 检测到 session: {summary['total']}个")
        print(f"    - 思考中: {summary['thinking']}个")
        print(f"    - 空闲: {summary['idle']}个")
        return True
    except Exception as e:
        print(f"  ✗ 监控器错误: {e}")
        return False

def test_icon():
    """测试图标生成"""
    print("\n测试图标生成...")
    try:
        from main import TrayIcon, SessionMonitor
        monitor = SessionMonitor()
        tray = TrayIcon(monitor)
        
        # 测试图标创建
        img = tray.create_icon_image('idle', 64)
        print(f"  ✓ 图标创建成功 (64x64)")
        
        img = tray.create_icon_image('thinking', 128)
        print(f"  ✓ 图标创建成功 (128x128)")
        
        return True
    except Exception as e:
        print(f"  ✗ 图标创建错误: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 50)
    print("Reasonix Agent Monitor - 环境测试")
    print("=" * 50)
    
    results = []
    
    # 测试导入
    results.append(("依赖导入", test_imports()))
    
    # 测试配置
    results.append(("配置文件", test_config()))
    
    # 测试监控器
    results.append(("监控器", test_monitor()))
    
    # 测试图标
    results.append(("图标生成", test_icon()))
    
    # 显示结果
    print("\n" + "=" * 50)
    print("测试结果汇总:")
    print("=" * 50)
    
    all_passed = True
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("所有测试通过！应用可以正常运行。")
        print("\n启动方式:")
        print("  1. 双击 start.bat")
        print("  2. 或运行: python main.py")
    else:
        print("部分测试失败，请检查:")
        print("  1. 运行 install.bat 安装依赖")
        print("  2. 或手动运行: pip install -r requirements.txt")
    print("=" * 50)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
