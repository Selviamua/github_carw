#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Twitter 功能诊断工具
帮助检查和解决Chrome浏览器初始化问题
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def print_header(title):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)

def check_python_environment():
    """检查Python环境"""
    print_header("Python 环境检查")
    
    print(f"Python 版本: {sys.version}")
    print(f"Python 路径: {sys.executable}")
    print(f"操作系统: {platform.system()} {platform.release()}")
    print(f"架构: {platform.machine()}")
    
    # 检查必要的包
    required_packages = ['selenium', 'webdriver_manager']
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} 已安装")
        except ImportError:
            print(f"❌ {package} 未安装")
            return False
    
    return True

def check_chrome_browser():
    """检查Chrome浏览器"""
    print_header("Chrome 浏览器检查")
    
    # 常见的Chrome安装路径
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(os.environ.get('USERNAME', '')),
    ]
    
    chrome_found = False
    chrome_version = None
    
    for path in chrome_paths:
        if os.path.exists(path):
            print(f"✅ 找到Chrome浏览器: {path}")
            chrome_found = True
            
            # 尝试获取Chrome版本
            try:
                result = subprocess.run([path, '--version'], capture_output=True, text=True, timeout=10)
                if result.stdout:
                    chrome_version = result.stdout.strip()
                    print(f"Chrome 版本: {chrome_version}")
            except Exception as e:
                print(f"⚠️ 无法获取Chrome版本: {e}")
            break
    
    if not chrome_found:
        print("❌ 未找到Chrome浏览器")
        print("请从以下地址下载并安装Chrome:")
        print("https://www.google.com/chrome/")
        return False, None
    
    return True, chrome_version

def check_chromedriver():
    """检查ChromeDriver"""
    print_header("ChromeDriver 检查")
    
    # 检查PATH中的chromedriver
    try:
        result = subprocess.run(['chromedriver', '--version'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ 系统PATH中的ChromeDriver: {result.stdout.strip()}")
            return True
    except:
        pass
    
    # 检查webdriver-manager缓存
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        
        print("🔍 检查webdriver-manager缓存...")
        driver_path = ChromeDriverManager().install()
        
        if os.path.exists(driver_path):
            print(f"✅ webdriver-manager缓存: {driver_path}")
            
            # 测试ChromeDriver
            try:
                result = subprocess.run([driver_path, '--version'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    print(f"ChromeDriver 版本: {result.stdout.strip()}")
                    return True
                else:
                    print(f"⚠️ ChromeDriver测试失败: {result.stderr}")
            except Exception as e:
                print(f"⚠️ ChromeDriver测试异常: {e}")
        
    except Exception as e:
        print(f"❌ webdriver-manager检查失败: {e}")
    
    print("❌ 未找到可用的ChromeDriver")
    return False

def test_browser_automation():
    """测试浏览器自动化"""
    print_header("浏览器自动化测试")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager
        
        print("🚀 启动浏览器自动化测试...")
        
        # 设置Chrome选项
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # 无头模式测试
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        
        # 尝试创建驱动
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        print("✅ 浏览器启动成功")
        
        # 测试访问网页
        print("🌐 测试访问Google...")
        driver.get('https://www.google.com')
        title = driver.title
        print(f"页面标题: {title}")
        
        # 清理
        driver.quit()
        print("✅ 浏览器自动化测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 浏览器自动化测试失败: {e}")
        return False

def clean_webdriver_cache():
    """清理webdriver缓存"""
    print_header("清理 WebDriver 缓存")
    
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        import shutil
        
        # 获取缓存目录
        manager = ChromeDriverManager()
        cache_dir = Path.home() / '.wdm'
        
        if cache_dir.exists():
            print(f"🗑️ 清理缓存目录: {cache_dir}")
            shutil.rmtree(cache_dir)
            print("✅ 缓存清理完成")
        else:
            print("ℹ️ 未找到webdriver缓存目录")
            
    except Exception as e:
        print(f"⚠️ 清理缓存失败: {e}")

def provide_solutions():
    """提供解决方案"""
    print_header("解决方案建议")
    
    print("如果遇到问题，请尝试以下解决方案：")
    print()
    print("1. 🔄 重新安装Chrome浏览器")
    print("   - 从 https://www.google.com/chrome/ 下载最新版本")
    print("   - 卸载旧版本后重新安装")
    print()
    print("2. 🧹 清理并重新下载ChromeDriver")
    print("   - 运行: python twitter_diagnostic_tool.py --clean")
    print("   - 重启程序让它重新下载驱动")
    print()
    print("3. 🌐 检查网络连接")
    print("   - 确保可以访问Google和GitHub")
    print("   - 检查防火墙和代理设置")
    print()
    print("4. 🔧 手动下载ChromeDriver")
    print("   - 访问: https://chromedriver.chromium.org/")
    print("   - 下载与Chrome版本匹配的驱动")
    print("   - 将chromedriver.exe放入系统PATH")
    print()
    print("5. ⚙️ 临时禁用Twitter功能")
    print("   - 在config.py中设置: TWITTER_ENABLE = False")
    print("   - 程序将跳过Twitter粉丝数爬取")

def main():
    """主函数"""
    print("🔧 Twitter 功能诊断工具")
    print("此工具将帮助诊断和解决Chrome浏览器初始化问题")
    
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == '--clean':
        clean_webdriver_cache()
        return
    
    # 运行诊断
    all_passed = True
    
    # 1. 检查Python环境
    if not check_python_environment():
        all_passed = False
    
    # 2. 检查Chrome浏览器
    chrome_ok, chrome_version = check_chrome_browser()
    if not chrome_ok:
        all_passed = False
    
    # 3. 检查ChromeDriver
    if not check_chromedriver():
        all_passed = False
    
    # 4. 测试浏览器自动化（仅当前面检查都通过时）
    if all_passed:
        if not test_browser_automation():
            all_passed = False
    
    # 显示结果
    print_header("诊断结果")
    
    if all_passed:
        print("🎉 所有检查都通过！Twitter功能应该可以正常工作。")
        print()
        print("如果仍然遇到问题，可能是网络或权限问题。")
        print("建议首次使用时设置 TWITTER_HEADLESS = False 进行调试。")
    else:
        print("❌ 发现问题，Twitter功能可能无法正常工作。")
        provide_solutions()
    
    print()
    print("💡 使用提示:")
    print("- 运行 'python twitter_diagnostic_tool.py --clean' 清理缓存")
    print("- 遇到问题时可以设置 TWITTER_ENABLE = False 禁用Twitter功能")

if __name__ == "__main__":
    main() 