#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Twitter 粉丝数爬取模块
整合自Twitter爬虫项目，用于爬取Twitter用户的粉丝数量
"""

import json
import re
import time
from pathlib import Path
from typing import Optional, Dict, Any
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import config


class TwitterFollowerCrawler:
    """Twitter 粉丝数爬取器"""
    
    def __init__(self, headless: bool = True, cookie_file: str = None):
        """
        初始化Twitter粉丝数爬取器
        
        Args:
            headless: 是否无头模式运行浏览器
            cookie_file: Cookie文件路径
        """
        self.driver = None
        self.headless = headless
        self.cookie_file = cookie_file or os.path.join(config.OUTPUT_DIR, 'twitter_cookie.json')
        self.wait_timeout = 30
        self.initialized = False
        
        # 确保输出目录存在
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    def _get_chrome_version(self):
        """获取Chrome浏览器版本"""
        try:
            import subprocess
            import re
            
            # 常见的Chrome安装路径
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(os.environ.get('USERNAME', '')),
            ]
            
            for chrome_path in chrome_paths:
                if os.path.exists(chrome_path):
                    try:
                        # 获取版本信息
                        result = subprocess.run([chrome_path, '--version'], 
                                              capture_output=True, text=True, timeout=5)
                        if result.stdout:
                            # 提取版本号 (例如: Google Chrome 120.0.6099.109)
                            version_match = re.search(r'(\d+)\.(\d+)\.(\d+)\.(\d+)', result.stdout)
                            if version_match:
                                major_version = version_match.group(1)
                                return major_version
                    except:
                        continue
            
            # 如果无法通过命令行获取，尝试从注册表
            try:
                import winreg
                reg_path = r"SOFTWARE\Google\Chrome\BLBeacon"
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path)
                version, _ = winreg.QueryValueEx(key, "version")
                winreg.CloseKey(key)
                if version:
                    major_version = version.split('.')[0]
                    return major_version
            except:
                pass
                
        except Exception as e:
            print(f"获取Chrome版本失败: {e}")
        
        return None
    
    def _download_chromedriver_manually(self, chrome_version):
        """手动下载ChromeDriver"""
        try:
            import requests
            import zipfile
            import tempfile
            
            print(f"为Chrome {chrome_version}手动下载ChromeDriver...")
            
            # ChromeDriver下载URL
            base_url = "https://chromedriver.storage.googleapis.com"
            
            # 获取版本映射
            version_url = f"{base_url}/LATEST_RELEASE_{chrome_version}"
            
            try:
                response = requests.get(version_url, timeout=10)
                if response.status_code == 200:
                    driver_version = response.text.strip()
                    print(f"找到匹配的ChromeDriver版本: {driver_version}")
                else:
                    # 如果找不到精确版本，尝试使用最新版本
                    print("未找到精确版本，尝试使用最新版本...")
                    response = requests.get(f"{base_url}/LATEST_RELEASE", timeout=10)
                    if response.status_code == 200:
                        driver_version = response.text.strip()
                    else:
                        raise Exception("无法获取ChromeDriver版本信息")
            except Exception as e:
                print(f"获取版本信息失败: {e}")
                return None
            
            # 下载ChromeDriver
            download_url = f"{base_url}/{driver_version}/chromedriver_win32.zip"
            print(f"下载地址: {download_url}")
            
            response = requests.get(download_url, timeout=30)
            response.raise_for_status()
            
            # 创建临时目录
            temp_dir = tempfile.mkdtemp()
            zip_path = os.path.join(temp_dir, "chromedriver.zip")
            
            # 保存zip文件
            with open(zip_path, 'wb') as f:
                f.write(response.content)
            
            # 解压
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            # 查找chromedriver.exe
            driver_path = os.path.join(temp_dir, "chromedriver.exe")
            if os.path.exists(driver_path):
                # 移动到工作目录
                final_path = os.path.join(config.OUTPUT_DIR, "chromedriver.exe")
                os.makedirs(config.OUTPUT_DIR, exist_ok=True)
                
                import shutil
                shutil.move(driver_path, final_path)
                
                print(f"✅ ChromeDriver下载成功: {final_path}")
                return final_path
            else:
                raise Exception("解压后未找到chromedriver.exe")
                
        except Exception as e:
            print(f"手动下载ChromeDriver失败: {e}")
            return None
    
    def _setup_driver(self):
        """设置Chrome浏览器"""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless')
            
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # 设置用户代理
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            print("🔍 正在检测Chrome浏览器和驱动...")
            
            # 方法1: 使用webdriver-manager自动管理ChromeDriver
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                
                print("📥 尝试使用webdriver-manager自动下载ChromeDriver...")
                
                # 强制重新下载，避免缓存问题
                driver_path = ChromeDriverManager().install()
                print(f"ChromeDriver路径: {driver_path}")
                
                # 验证下载的驱动文件
                if not os.path.exists(driver_path):
                    raise Exception(f"ChromeDriver文件不存在: {driver_path}")
                
                if not driver_path.endswith('.exe') and os.name == 'nt':
                    raise Exception(f"下载的驱动文件格式不正确: {driver_path}")
                
                service = Service(driver_path)
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                
            except Exception as e:
                print(f"⚠️ webdriver-manager方法失败: {e}")
                print("🔄 尝试备选方法...")
                
                # 方法2: 尝试使用系统PATH中的chromedriver
                try:
                    print("📍 尝试使用系统PATH中的ChromeDriver...")
                    self.driver = webdriver.Chrome(options=chrome_options)
                    
                except Exception as e2:
                    print(f"⚠️ 系统PATH方法也失败: {e2}")
                    
                    # 方法3: 手动下载ChromeDriver
                    try:
                        print("🎯 尝试手动下载ChromeDriver...")
                        
                        # 获取Chrome版本
                        chrome_version = self._get_chrome_version()
                        if not chrome_version:
                            raise Exception("无法获取Chrome版本")
                        
                        print(f"检测到Chrome版本: {chrome_version}")
                        
                        # 手动下载ChromeDriver
                        driver_path = self._download_chromedriver_manually(chrome_version)
                        if not driver_path:
                            raise Exception("手动下载ChromeDriver失败")
                        
                        service = Service(driver_path)
                        self.driver = webdriver.Chrome(service=service, options=chrome_options)
                             
                    except Exception as e3:
                        print(f"❌ 手动下载方法也失败: {e3}")
                        raise Exception(f"所有Chrome初始化方法都失败了。请确保:\n1. Chrome浏览器已正确安装\n2. 网络连接正常\n3. 防火墙允许程序访问网络\n最后错误: {e3}")
            
            # 隐藏webdriver特征
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Chrome浏览器初始化成功")
            
            # 测试浏览器是否正常工作
            print("🧪 测试浏览器功能...")
            self.driver.get('https://www.google.com')
            print("✅ 浏览器功能测试通过")
            
            return True
            
        except Exception as e:
            print(f"❌ Chrome浏览器初始化失败: {e}")
            print("\n🔧 故障排除建议:")
            print("1. 确保Chrome浏览器已安装并可正常运行")
            print("2. 尝试手动下载ChromeDriver: https://chromedriver.chromium.org/")
            print("3. 检查网络连接是否正常")
            print("4. 重启程序或重启电脑")
            print("5. 如果问题持续，可以暂时禁用Twitter功能 (设置 TWITTER_ENABLE = False)")
            return False
    
    def _load_cookies(self):
        """加载保存的cookies"""
        if os.path.exists(self.cookie_file):
            try:
                with open(self.cookie_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                    for cookie in cookies:
                        self.driver.add_cookie(cookie)
                print("✅ Twitter cookies加载成功")
                return True
            except Exception as e:
                print(f"⚠️ 加载Twitter cookies失败: {e}")
                return False
        return False
    
    def _save_cookies(self):
        """保存当前cookies"""
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookie_file, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)
            print("✅ Twitter cookies保存成功")
            return True
        except Exception as e:
            print(f"⚠️ 保存Twitter cookies失败: {e}")
            return False
    
    def initialize(self, force_login: bool = False) -> bool:
        """
        初始化Twitter爬虫
        
        Args:
            force_login: 是否强制重新登录
            
        Returns:
            是否初始化成功
        """
        if self.initialized and self.driver:
            return True
        
        try:
            # 设置浏览器
            if not self._setup_driver():
                return False
            
            # 访问Twitter主页
            self.driver.get('https://twitter.com')
            time.sleep(3)
            
            # 尝试加载cookies
            if not force_login and self._load_cookies():
                # 刷新页面验证cookies有效性
                self.driver.refresh()
                time.sleep(3)
                
                # 检查是否成功登录
                if self._check_login_status():
                    print("✅ 使用保存的cookies登录成功")
                    self.initialized = True
                    return True
                else:
                    print("⚠️ 保存的cookies已失效")
            
            # 如果cookies无效或强制登录
            if not self.headless:
                print("\n" + "="*60)
                print("🔑 需要手动登录Twitter")
                print("="*60)
                print("📋 登录步骤:")
                print("1. 在打开的浏览器中登录您的Twitter账号")
                print("2. 确保能够正常访问Twitter主页")
                print("3. 登录完成后回到此处按回车键继续")
                print("4. 程序将自动保存登录信息，以后无需重复登录")
                print("="*60)
                
                # 等待用户完成登录
                try:
                    input("✅ 请在浏览器中完成登录，然后按回车键继续...")
                except KeyboardInterrupt:
                    print("\n❌ 用户取消了登录过程")
                    return False
                
                # 验证登录状态
                print("🔍 正在验证登录状态...")
                if self._check_login_status():
                    print("✅ 登录验证成功")
                    self._save_cookies()
                    print("💾 登录信息已保存，以后将自动登录")
                    self.initialized = True
                    return True
                else:
                    print("❌ 登录验证失败，请确保已正确登录Twitter")
                    retry = input("是否重试登录验证？(y/N): ").strip().lower()
                    if retry in ['y', 'yes']:
                        return self.initialize(force_login=True)
                    return False
            else:
                print("❌ 无头模式下无法进行手动登录")
                print("💡 解决方案:")
                print("1. 在config.py中设置 TWITTER_HEADLESS = False")
                print("2. 重新运行程序完成登录")
                print("3. 登录后可以改回 TWITTER_HEADLESS = True")
                return False
                
        except Exception as e:
            print(f"❌ 初始化Twitter爬虫失败: {e}")
            return False
    
    def _check_login_status(self) -> bool:
        """检查是否已登录"""
        try:
            # 查找登录状态的标识元素
            wait = WebDriverWait(self.driver, 10)
            
            # 尝试查找用户菜单或个人资料链接
            login_indicators = [
                "//div[@data-testid='SideNav_AccountSwitcher_Button']",
                "//a[@data-testid='AppTabBar_Profile_Link']",
                "//div[@data-testid='primaryColumn']",
                "//nav[@role='navigation']"
            ]
            
            for indicator in login_indicators:
                try:
                    element = wait.until(EC.presence_of_element_located((By.XPATH, indicator)))
                    if element:
                        return True
                except TimeoutException:
                    continue
            
            return False
            
        except Exception as e:
            print(f"⚠️ 检查登录状态失败: {e}")
            return False
    
    def get_user_followers_count(self, username: str) -> Optional[int]:
        """
        获取指定用户的粉丝数量
        
        Args:
            username: Twitter用户名（可包含或不包含@符号）
            
        Returns:
            粉丝数量，如果获取失败返回None
        """
        if not self.initialized:
            print("❌ Twitter爬虫未初始化，请先调用initialize()方法")
            return None
        
        try:
            # 清理用户名
            username = username.strip().lstrip('@')
            if not username:
                print("❌ 用户名为空")
                return None
            
            # 访问用户主页
            url = f"https://twitter.com/{username}"
            print(f"🔍 正在访问用户主页: {url}")
            self.driver.get(url)
            
            # 等待页面加载
            wait = WebDriverWait(self.driver, self.wait_timeout)
            time.sleep(3)
            
            # 检查账户是否存在
            if self._check_account_not_exist():
                print(f"❌ 账户 @{username} 不存在")
                return None
            
            # 尝试获取粉丝数
            followers_count = self._extract_followers_count()
            
            if followers_count is not None:
                print(f"✅ @{username} 的粉丝数: {followers_count:,}")
                return followers_count
            else:
                print(f"⚠️ 无法获取用户 @{username} 的粉丝数")
                return None
                
        except Exception as e:
            print(f"❌ 获取用户 @{username} 粉丝数时出错: {e}")
            return None
    
    def _check_account_not_exist(self) -> bool:
        """检查账户是否不存在"""
        try:
            # 检查"此账户不存在"或"用户不存在"的提示
            not_exist_indicators = [
                "//span[contains(text(), '此帐户不存在')]",
                "//span[contains(text(), 'This account doesn')]",
                "//span[contains(text(), '该帐户不存在')]",
                "//span[contains(text(), 'Account suspended')]",
                "//span[contains(text(), '账户已被暂停')]"
            ]
            
            for indicator in not_exist_indicators:
                elements = self.driver.find_elements(By.XPATH, indicator)
                if elements:
                    return True
            
            return False
            
        except Exception:
            return False
    
    def _extract_followers_count(self) -> Optional[int]:
        """提取粉丝数量"""
        try:
            # 等待页面加载完成
            wait = WebDriverWait(self.driver, self.wait_timeout)
            
            # 尝试等待用户名或个人资料相关元素加载
            profile_indicators = [
                "//div[@data-testid='UserName']",
                "//div[@data-testid='primaryColumn']",
                "//h2[@role='heading']",
                "//div[contains(@class, 'profile')]"
            ]
            
            profile_loaded = False
            for indicator in profile_indicators:
                try:
                    wait.until(EC.presence_of_element_located((By.XPATH, indicator)))
                    profile_loaded = True
                    break
                except TimeoutException:
                    continue
            
            if not profile_loaded:
                print("⚠️ 页面加载超时")
                
            # 额外等待确保所有内容加载
            time.sleep(2)
            
            print("🔍 开始分析页面结构...")
            
            # 方法1: 新版Twitter/X的选择器 (2024更新)
            modern_selectors = [
                # 新版本的followers链接和数据
                "//a[contains(@href, '/verified_followers') or contains(@href, '/followers')]//span[contains(@class, 'css') or @dir]",
                "//a[contains(@href, '/followers')]//span[1]",
                "//a[contains(@href, '/followers')]//span",
                
                # 通过aria-label属性
                "//a[@aria-label and contains(@href, '/followers')]",
                "//span[@aria-label and contains(text(), 'Followers')]",
                
                # 通过文本内容查找
                "//span[contains(text(), 'Followers')]/preceding-sibling::span",
                "//span[contains(text(), 'Followers')]/..//span[1]",
                "//div[contains(text(), 'Followers')]/preceding-sibling::span",
                
                # 通过数字模式查找（粉丝数通常在followers文本附近）
                "//span[contains(text(), 'Followers')]/parent::*/preceding-sibling::*//span",
            ]
            
            print("🎯 尝试现代选择器...")
            for i, selector in enumerate(modern_selectors):
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    print(f"   选择器{i+1}: 找到 {len(elements)} 个元素")
                    
                    for j, element in enumerate(elements):
                        try:
                            text = element.text.strip()
                            aria_label = element.get_attribute('aria-label') or ''
                            
                            print(f"     元素{j+1}: '{text}' (aria-label: '{aria_label}')")
                            
                            # 优先检查aria-label中的粉丝数
                            if aria_label and ('follower' in aria_label.lower() or 'following' in aria_label.lower()):
                                count = self._parse_follower_count(aria_label)
                                if count is not None and count > 0:
                                    print(f"✅ 从aria-label找到粉丝数: {count}")
                                    return count
                            
                            # 检查文本内容
                            if text and len(text) < 20:  # 粉丝数不应该太长
                                count = self._parse_follower_count(text)
                                if count is not None and count >= 0:
                                    print(f"✅ 从文本找到粉丝数: {count}")
                                    return count
                                    
                        except Exception as e:
                            print(f"     元素{j+1}处理失败: {e}")
                            continue
                            
                except Exception as e:
                    print(f"   选择器{i+1}失败: {e}")
                    continue
            
            # 方法2: 更广泛的数字搜索
            print("🔍 尝试广泛数字搜索...")
            return self._extract_with_broad_search()
            
        except Exception as e:
            print(f"⚠️ 提取粉丝数失败: {e}")
            return None
    
    def _extract_with_broad_search(self) -> Optional[int]:
        """使用更广泛的搜索策略提取粉丝数"""
        try:
            # 获取页面上所有包含数字的元素
            print("🔍 搜索页面中的所有数字...")
            
            # 查找所有可能包含粉丝数的元素
            number_elements = self.driver.find_elements(By.XPATH, "//span[contains(text(), '0') or contains(text(), '1') or contains(text(), '2') or contains(text(), '3') or contains(text(), '4') or contains(text(), '5') or contains(text(), '6') or contains(text(), '7') or contains(text(), '8') or contains(text(), '9')]")
            
            followers_candidates = []
            
            for element in number_elements:
                try:
                    text = element.text.strip()
                    if not text:
                        continue
                    
                    # 检查是否是数字格式
                    if re.match(r'^[\d,]+[KMB]?$', text.replace('.', '')):
                        # 检查附近是否有followers相关的文本
                        parent = element.find_element(By.XPATH, "./..")
                        grandparent = parent.find_element(By.XPATH, "./..")
                        
                        context_text = ""
                        for context_element in [element, parent, grandparent]:
                            try:
                                siblings = context_element.find_elements(By.XPATH, "./following-sibling::* | ./preceding-sibling::*")
                                for sibling in siblings:
                                    context_text += " " + sibling.text.lower()
                            except:
                                pass
                        
                        context_text += " " + parent.text.lower()
                        context_text += " " + grandparent.text.lower()
                        
                        # 检查上下文是否包含followers相关词汇
                        if any(keyword in context_text for keyword in ['follower', 'following', '关注者', '粉丝']):
                            count = self._parse_follower_count(text)
                            if count is not None:
                                followers_candidates.append((count, text, context_text[:100]))
                                print(f"   候选: {text} -> {count} (上下文: {context_text[:50]}...)")
                
                except:
                    continue
            
            # 如果找到候选数字，返回最可能的一个
            if followers_candidates:
                # 优先选择不为0的数字
                non_zero_candidates = [c for c in followers_candidates if c[0] > 0]
                if non_zero_candidates:
                    best_candidate = non_zero_candidates[0]
                    print(f"✅ 选择非零候选: {best_candidate[1]} -> {best_candidate[0]}")
                    return best_candidate[0]
                else:
                    # 如果都是0，返回第一个
                    best_candidate = followers_candidates[0]
                    print(f"✅ 选择候选(可能为0): {best_candidate[1]} -> {best_candidate[0]}")
                    return best_candidate[0]
            
            # 方法3: 从页面源码提取
            print("🔍 尝试从页面源码提取...")
            return self._extract_from_page_source()
            
        except Exception as e:
            print(f"⚠️ 广泛搜索失败: {e}")
            return None
    
    def _extract_from_page_source(self) -> Optional[int]:
        """从页面源码中提取粉丝数"""
        try:
            page_source = self.driver.page_source
            print("🔍 分析页面源码...")
            
            # 更新的正则表达式模式 (2024版本)
            patterns = [
                # 新版Twitter/X的JSON数据模式
                r'"followers_count":(\d+)',
                r'"follower_count":(\d+)', 
                r'"public_metrics":[^}]*"followers_count":(\d+)',
                r'"legacy":[^}]*"followers_count":(\d+)',
                
                # 文本模式 - followers相关
                r'(\d{1,3}(?:,\d{3})*[KMB]?)\s*(?:Followers|followers|关注者|粉丝)',
                r'(?:Followers|followers|关注者|粉丝)["\s]*[:\->]*\s*(\d{1,3}(?:,\d{3})*[KMB]?)',
                
                # aria-label模式
                r'aria-label="[^"]*(\d{1,3}(?:,\d{3})*[KMB]?)[^"]*(?:Followers|followers)',
                r'aria-label="[^"]*(?:Followers|followers)[^"]*(\d{1,3}(?:,\d{3})*[KMB]?)',
                
                # JavaScript变量模式
                r'followers["\']?\s*[:=]\s*["\']?(\d{1,3}(?:,\d{3})*[KMB]?)',
                
                # 通用数字模式（在followers上下文中）
                r'(\d{1,3}(?:,\d{3})*[KMB]?)[^0-9]*(?:Followers|followers)',
            ]
            
            followers_candidates = []
            
            for i, pattern in enumerate(patterns):
                try:
                    matches = re.findall(pattern, page_source, re.IGNORECASE)
                    print(f"   模式{i+1}: 找到 {len(matches)} 个匹配")
                    
                    for match in matches:
                        if isinstance(match, tuple):
                            match = match[0] if match else ''
                        
                        count = self._parse_follower_count(str(match))
                        if count is not None:
                            followers_candidates.append((count, str(match), f"模式{i+1}"))
                            print(f"     候选: {match} -> {count}")
                            
                except Exception as e:
                    print(f"   模式{i+1}失败: {e}")
                    continue
            
            # 选择最佳候选
            if followers_candidates:
                # 优先选择非零值
                non_zero_candidates = [c for c in followers_candidates if c[0] > 0]
                if non_zero_candidates:
                    best_candidate = non_zero_candidates[0]
                    print(f"✅ 从页面源码找到粉丝数: {best_candidate[1]} -> {best_candidate[0]} ({best_candidate[2]})")
                    return best_candidate[0]
                else:
                    # 如果都是0，返回第一个
                    best_candidate = followers_candidates[0]
                    print(f"✅ 从页面源码找到粉丝数(可能为0): {best_candidate[1]} -> {best_candidate[0]} ({best_candidate[2]})")
                    return best_candidate[0]
            
            # 最后尝试：查找页面中所有的数字
            print("🔍 最后尝试：搜索所有数字...")
            all_numbers = re.findall(r'\b(\d{1,3}(?:,\d{3})*[KMB]?)\b', page_source)
            print(f"   找到 {len(all_numbers)} 个数字")
            
            # 寻找看起来像粉丝数的数字（通常比较大）
            likely_followers = []
            for num_str in all_numbers:
                count = self._parse_follower_count(num_str)
                if count is not None and count >= 0:
                    # 检查这个数字在页面中的上下文
                    context_start = page_source.find(num_str)
                    if context_start != -1:
                        context = page_source[max(0, context_start-100):context_start+100].lower()
                        if any(keyword in context for keyword in ['follower', 'following', '关注者', '粉丝']):
                            likely_followers.append((count, num_str))
            
            if likely_followers:
                # 按粉丝数排序，选择一个合理的值
                likely_followers.sort(key=lambda x: x[0])
                best_candidate = likely_followers[0] if likely_followers[0][0] < 1000000 else likely_followers[-1]
                print(f"✅ 从上下文推断粉丝数: {best_candidate[1]} -> {best_candidate[0]}")
                return best_candidate[0]
            
            print("⚠️ 未能从页面源码中提取到粉丝数")
            return None
            
        except Exception as e:
            print(f"⚠️ 从页面源码提取粉丝数失败: {e}")
            return None
    
    def _parse_follower_count(self, text: str) -> Optional[int]:
        """
        解析粉丝数字符串，支持K、M、B等单位
        
        Args:
            text: 包含数字的字符串
            
        Returns:
            解析后的数字，失败返回None
        """
        if not text:
            return None
        
        try:
            # 清理文本
            text = str(text).strip()
            
            # 移除非数字字符，但保留小数点、逗号和单位
            clean_text = re.sub(r'[^\d.,KMB万千万亿kmbFollowersfollowers关注者粉丝]', '', text, flags=re.IGNORECASE)
            
            # 如果文本中包含followers等词汇，尝试提取前面的数字
            if any(keyword in clean_text.lower() for keyword in ['followers', 'following', '关注者', '粉丝']):
                # 提取followers前面的数字
                number_match = re.search(r'(\d+(?:[.,]\d+)*[KMB万千万亿]?)', clean_text, re.IGNORECASE)
                if number_match:
                    clean_text = number_match.group(1)
            
            # 标准化逗号为点号（对于小数）
            if clean_text.count(',') == 1 and clean_text.count('.') == 0:
                # 如果只有一个逗号且没有点号，可能是小数
                parts = clean_text.split(',')
                if len(parts) == 2 and len(parts[1]) <= 2:  # 小数部分不超过2位
                    clean_text = clean_text.replace(',', '.')
            else:
                # 移除千位分隔符
                clean_text = clean_text.replace(',', '')
            
            # 提取数字和单位
            pattern = r'(\d+(?:\.\d+)?)\s*([KMBkmbKMB万千万亿]?)'
            match = re.search(pattern, clean_text, re.IGNORECASE)
            
            if not match:
                # 尝试纯数字
                number_only = re.search(r'(\d+)', clean_text)
                if number_only:
                    return int(number_only.group(1))
                return None
            
            number_str, unit = match.groups()
            number = float(number_str)
            
            # 转换单位
            unit = unit.upper() if unit else ''
            
            if unit in ['K', '千']:
                number *= 1000
            elif unit in ['M']:
                number *= 1000000
            elif unit in ['万']:
                number *= 10000
            elif unit in ['B', '亿']:
                if unit == '亿':
                    number *= 100000000
                else:
                    number *= 1000000000
            elif unit in ['千万']:
                number *= 10000000
            
            result = int(number)
            
            # 合理性检查：Twitter粉丝数应该在合理范围内
            if result < 0:
                return None
            if result > 1000000000:  # 超过10亿的粉丝数不太可能
                print(f"⚠️ 粉丝数可能过大: {result}")
                return None
                
            return result
            
        except Exception as e:
            # 静默处理小错误，只在调试时显示
            # print(f"⚠️ 解析粉丝数失败: {text} -> {e}")
            return None
    
    def batch_get_followers_count(self, usernames: list, delay: float = 3.0) -> Dict[str, Optional[int]]:
        """
        批量获取多个用户的粉丝数
        
        Args:
            usernames: 用户名列表
            delay: 每次请求间隔时间（秒）
            
        Returns:
            用户名到粉丝数的映射字典
        """
        results = {}
        
        if not self.initialized:
            print("❌ Twitter爬虫未初始化，请先调用initialize()方法")
            return results
        
        for i, username in enumerate(usernames):
            try:
                count = self.get_user_followers_count(username)
                results[username] = count
                
                # 添加延迟，避免请求过快
                if i < len(usernames) - 1:
                    time.sleep(delay)
                    
            except Exception as e:
                print(f"❌ 批量获取用户 {username} 粉丝数失败: {e}")
                results[username] = None
        
        return results
    
    def close(self):
        """关闭浏览器"""
        try:
            if self.driver:
                self.driver.quit()
                print("✅ 浏览器已关闭")
        except Exception as e:
            print(f"⚠️ 关闭浏览器时出错: {e}")
        finally:
            self.driver = None
            self.initialized = False
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()


# 使用示例
if __name__ == "__main__":
    # 创建爬虫实例
    with TwitterFollowerCrawler(headless=False) as crawler:
        # 初始化
        if crawler.initialize():
            # 获取粉丝数
            followers = crawler.get_user_followers_count("elonmusk")
            print(f"粉丝数: {followers}")
        else:
            print("初始化失败") 