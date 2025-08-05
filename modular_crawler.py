#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GitHub 模块化爬虫系统
支持分步骤执行：基础信息 -> 主页信息 -> Twitter信息
"""

import requests
import pandas as pd
import time
import re
import os
from typing import List, Dict, Optional, Tuple
from tqdm import tqdm
from datetime import datetime
from bs4 import BeautifulSoup
import config
from database_manager import DatabaseManager
from twitter_follower_crawler import TwitterFollowerCrawler


class BaseModule:
    """爬虫基础模块"""
    
    def __init__(self, token: str = None, enable_realtime_insert: bool = None):
        """初始化基础模块"""
        self.token = token or config.GITHUB_TOKEN
        self.headers = {
            'Authorization': f'token {self.token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': config.USER_AGENT
        }
        self.base_url = config.GITHUB_API_BASE_URL
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.timeout = config.REQUEST_TIMEOUT
        
        # 数据库配置
        self.enable_realtime_insert = enable_realtime_insert if enable_realtime_insert is not None else config.REALTIME_INSERT
        self.db_manager = None
        self.batch_buffer = []
        self.batch_size = config.BATCH_SIZE
        
        # 初始化数据库连接
        if self.enable_realtime_insert:
            try:
                self.db_manager = DatabaseManager()
                print(f"✅ 数据库连接已启用")
            except Exception as e:
                print(f"❌ 数据库初始化失败，将禁用实时插入: {e}")
                self.enable_realtime_insert = False
    
    def check_rate_limit(self) -> Dict:
        """检查 API 速率限制"""
        try:
            response = self.session.get(f'{self.base_url}/rate_limit')
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"检查速率限制失败: {e}")
            return {}
    
    def wait_for_rate_limit(self):
        """等待速率限制重置"""
        rate_limit = self.check_rate_limit()
        if rate_limit and 'core' in rate_limit:
            remaining = rate_limit['core']['remaining']
            reset_time = rate_limit['core']['reset']
            
            if remaining < config.RATE_LIMIT_THRESHOLD:
                wait_time = reset_time - int(time.time()) + 5
                if wait_time > 0:
                    print(f"速率限制即将耗尽，等待 {wait_time} 秒...")
                    time.sleep(wait_time)
    
    def _insert_user_to_db(self, user_data: Dict):
        """实时插入用户数据到数据库"""
        if not self.db_manager:
            return
        
        try:
            self.batch_buffer.append(user_data.copy())
            
            if len(self.batch_buffer) >= self.batch_size:
                self._flush_batch_buffer()
                
        except Exception as e:
            print(f"❌ 实时插入数据库失败: {e}")
    
    def _flush_batch_buffer(self):
        """清空批量插入缓冲区"""
        if not self.batch_buffer or not self.db_manager:
            return
        
        try:
            buffer_size = len(self.batch_buffer)
            print(f"🔄 准备批量插入 {buffer_size} 条记录到数据库...")
            
            success_count = self.db_manager.batch_insert_users(self.batch_buffer)
            print(f"💾 批量插入数据库: {success_count}/{buffer_size} 条记录")
            
            self.batch_buffer.clear()
            
        except Exception as e:
            print(f"❌ 批量插入过程中出错: {e}")
    
    def save_to_excel(self, data: List[Dict], filename: str):
        """保存数据到Excel文件"""
        filepath = os.path.join(config.OUTPUT_DIR, filename)
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        
        try:
            df = pd.DataFrame(data)
            df.to_excel(filepath, index=False)
            print(f"✅ 数据已保存到 {filepath}")
            print(f"📊 共保存 {len(data)} 条记录")
        except Exception as e:
            print(f"❌ 保存Excel文件失败: {e}")
    
    def save_to_csv(self, data: List[Dict], filename: str):
        """保存数据到CSV文件"""
        filepath = os.path.join(config.OUTPUT_DIR, filename)
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        
        try:
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, encoding=config.CSV_ENCODING)
            print(f"✅ 数据已保存到 {filepath}")
            print(f"📊 共保存 {len(data)} 条记录")
        except Exception as e:
            print(f"❌ 保存CSV文件失败: {e}")
    
    def close(self):
        """关闭资源"""
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
            if self.db_manager:
                self.db_manager.close()


class BasicInfoCrawler(BaseModule):
    """基础信息爬虫模块 - 仅获取GitHub API数据"""
# =================================================================
# 请将这个新函数添加到 modular_crawler.py 的 BasicInfoCrawler 类中
# =================================================================

    def process_api_details(self, usernames: List[str], repo_name: str, user_type: str) -> List[Dict]:
        """
        【新功能】遍历用户名列表，仅通过API获取每个用户的详细信息。
        这是一个稳定、无网页抓取的版本。
        """
        processed_users = []
        print(f"🚀 [API-Only模式] 开始获取 {len(usernames)} 个用户的详细API信息...")

        with tqdm(total=len(usernames), desc="API获取用户详情") as pbar:
            for username in usernames:
                pbar.set_description(f"处理用户 {username}")
                
                # 调用API获取单个用户的详细信息
                self.wait_for_rate_limit() # 检查API速率
                api_url = f"{self.base_url}/users/{username}"
                try:
                    response = self.session.get(api_url)
                    if response.status_code == 404:
                        print(f"⚠️ 用户 {username} 未找到 (404)，跳过。")
                        pbar.update(1)
                        continue
                    response.raise_for_status()
                    api_info = response.json()
                except Exception as e:
                    print(f"❌ 获取用户 {username} API信息失败: {e}，跳过。")
                    pbar.update(1)
                    continue

                # 组装数据
                detailed_info = {
                    'repo_name': repo_name,
                    'user_type': user_type,
                    'username': api_info.get('login', ''),
                    'display_name': api_info.get('name', ''),
                    'bio': api_info.get('bio', ''),
                    'company': api_info.get('company', ''),
                    'location': api_info.get('location', ''),
                    'email': api_info.get('email', ''),
                    'website': api_info.get('blog', ''),
                    'github_followers': api_info.get('followers', 0),
                    'github_following': api_info.get('following', 0),
                    'public_repos': api_info.get('public_repos', 0),
                    'created_at': api_info.get('created_at', ''),
                    'updated_at': api_info.get('updated_at', ''),
                    'avatar_url': api_info.get('avatar_url', ''),
                    'github_url': api_info.get('html_url', ''),
                    'profile_type': api_info.get('type', ''),
                    'has_detailed_info': True,
                    'has_page_info': True,  # 在此模式下，API信息即为最完整信息
                    'has_twitter_info': False,
                }
                
                processed_users.append(detailed_info)
                
                # 实时插入数据库
                if self.enable_realtime_insert:
                    self._insert_user_to_db(detailed_info)
                
                pbar.update(1)
                # 可选的微小延时，平滑API请求
                # time.sleep(0.1) 

        # 确保所有数据都被写入数据库
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
            
        print(f"✅ [API-Only模式] 成功处理 {len(processed_users)} 个用户。")
        return processed_users
    def extract_repo_from_url(self, repo_url: str) -> Optional[str]:
        """从GitHub URL中提取仓库名称"""
        if not repo_url:
            return None
        
        repo_url = repo_url.strip().rstrip('/')
        
        patterns = [
            r'github\.com/([^/]+/[^/]+)/?$',
            r'github\.com/([^/]+/[^/]+)/.*',
            r'^([^/]+/[^/]+)/?$',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, repo_url, re.IGNORECASE)
            if match:
                repo_name = match.group(1)
                if self.validate_repo_name_format(repo_name):
                    return repo_name
        
        return None
    
    def validate_repo_name_format(self, repo_name: str) -> bool:
        """验证仓库名称格式"""
        if not repo_name or '/' not in repo_name:
            return False
        
        parts = repo_name.split('/')
        if len(parts) != 2:
            return False
        
        owner, repo = parts
        if not owner or not repo:
            return False
        
        if not re.match(r'^[a-zA-Z0-9._-]+$', owner) or not re.match(r'^[a-zA-Z0-9._-]+$', repo):
            return False
        
        return True
    
    def check_repo_exists(self, repo_name: str) -> Tuple[bool, Optional[Dict]]:
        """检查仓库是否存在并获取仓库信息"""
        try:
            self.wait_for_rate_limit()
            
            url = f"{self.base_url}/repos/{repo_name}"
            response = self.session.get(url)
            
            if response.status_code == 200:
                repo_info = response.json()
                return True, repo_info
            elif response.status_code == 404:
                return False, None
            else:
                print(f"检查仓库时出错: HTTP {response.status_code}")
                return False, None
                
        except Exception as e:
            print(f"检查仓库存在性时出错: {e}")
            return False, None
    
    def get_repo_users(self, repo_name: str, user_type: str = 'stargazers', 
                      max_pages: int = 10) -> List[Dict]:
        """获取仓库的star用户或fork用户列表"""
        users = []
        page = 1
        
        if user_type == 'stargazers':
            endpoint = f"{self.base_url}/repos/{repo_name}/stargazers"
            print(f"开始获取 {repo_name} 的star用户列表...")
        elif user_type == 'forks':
            endpoint = f"{self.base_url}/repos/{repo_name}/forks"
            print(f"开始获取 {repo_name} 的fork用户列表...")
        else:
            raise ValueError("user_type 必须是 'stargazers' 或 'forks'")
        
        while page <= max_pages:
            try:
                self.wait_for_rate_limit()
                
                params = {
                    'per_page': 100,
                    'page': page
                }
                
                print(f"正在获取第 {page} 页...")
                response = self.session.get(endpoint, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                if not data:
                    print("没有更多数据")
                    break
                
                if user_type == 'stargazers':
                    page_users = data
                else:
                    page_users = [fork['owner'] for fork in data]
                
                users.extend(page_users)
                print(f"已获取 {len(users)} 个用户")
                
                if len(data) < 100:
                    print("已获取所有数据")
                    break
                
                page += 1
                time.sleep(config.REQUEST_DELAY)
                
            except requests.exceptions.RequestException as e:
                print(f"请求失败: {e}")
                break
            except Exception as e:
                print(f"获取用户列表时出错: {e}")
                break
        
        print(f"总共获取到 {len(users)} 个用户")
        return users
    
    def process_basic_info(self, users: List[Dict], repo_name: str, user_type: str) -> List[Dict]:
        """处理基础用户信息"""
        processed_users = []
        
        print(f"开始处理 {len(users)} 个用户的基础信息...")
        
        # 检查已存在的用户
        existing_users = set()
        if self.enable_realtime_insert and self.db_manager:
            try:
                existing_users = self.db_manager.get_existing_users(repo_name, user_type)
                print(f"📊 数据库中已存在 {len(existing_users)} 个用户")
            except Exception as e:
                print(f"⚠️ 获取已存在用户失败: {e}")
        
        with tqdm(total=len(users), desc="处理基础信息") as pbar:
            for user in users:
                username = user.get('login', '')
                if not username:
                    continue
                
                pbar.set_description(f"处理用户 {username}")
                
                # 如果用户已存在，跳过
                if username in existing_users:
                    pbar.set_description(f"跳过已存在用户 {username}")
                    pbar.update(1)
                    continue
                
                # 构建基础信息
                basic_info = {
                    'repo_name': repo_name,
                    'user_type': user_type,
                    'username': user.get('login', ''),
                    'display_name': user.get('name', ''),
                    'avatar_url': user.get('avatar_url', ''),
                    'github_url': user.get('html_url', ''),
                    'profile_type': user.get('type', ''),
                    'has_detailed_info': False,
                    'has_page_info': False,
                    'has_twitter_info': False
                }
                
                processed_users.append(basic_info)
                
                # 实时插入数据库
                if self.enable_realtime_insert:
                    self._insert_user_to_db(basic_info)
                
                pbar.update(1)
        
        # 清空缓冲区
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
        
        print(f"成功处理 {len(processed_users)} 个用户的基础信息")
        return processed_users


class PageInfoCrawler(BaseModule):
    """主页信息爬虫模块 - 基于已有用户获取主页详细信息"""
    
    def get_users_without_page_info(self, repo_name: str, user_type: str) -> List[Dict]:
        """从数据库获取没有主页信息的用户"""
        if not self.db_manager:
            print("❌ 数据库未连接，无法获取用户列表")
            return []
        
        try:
            print("📊 正在从数据库获取需要补充主页信息的用户...")
            return self.db_manager.get_users_without_page_info(repo_name, user_type)
        except Exception as e:
            print(f"❌ 获取用户列表失败: {e}")
            return []
    
    def scrape_user_profile_page(self, username: str) -> Dict:
        """爬取GitHub用户主页，获取社交媒体信息"""
        profile_info = {
            'website_from_page': '',
            'email_from_page': '',
            'twitter_from_page': '',
            'x_from_page': '',
            'bluesky_from_page': '',
            'linkedin_from_page': '',
            'instagram_from_page': '',
            'organization_from_page': '',
            'location_from_page': ''
        }
        
        try:
            profile_url = f"https://github.com/{username}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Connection': 'keep-alive',
            }
            
            response = requests.get(profile_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'lxml')
            
            # 查找侧边栏信息
            vcard_details = soup.find('ul', class_='vcard-details')
            
            if vcard_details:
                for li in vcard_details.find_all('li', class_='vcard-detail'):
                    try:
                        link = li.find('a')
                        if link and link.get('href'):
                            href = link.get('href')
                            link_text = link.get_text(strip=True)
                            
                            # 识别不同类型的链接
                            if 'mailto:' in href:
                                profile_info['email_from_page'] = href.replace('mailto:', '').strip()
                            elif href.startswith('https://twitter.com/'):
                                profile_info['twitter_from_page'] = self._extract_social_username(href, link_text)
                            elif href.startswith('https://x.com/'):
                                profile_info['x_from_page'] = self._extract_social_username(href, link_text)
                            elif href.startswith('https://bsky.app/'):
                                profile_info['bluesky_from_page'] = self._extract_social_username(href, link_text)
                            elif href.startswith('https://linkedin.com/') or href.startswith('https://www.linkedin.com/'):
                                profile_info['linkedin_from_page'] = self._extract_social_username(href, link_text)
                            elif href.startswith('https://instagram.com/') or href.startswith('https://www.instagram.com/'):
                                profile_info['instagram_from_page'] = self._extract_social_username(href, link_text)
                            elif not any(x in href for x in ['github.com', 'mailto:', 'twitter.com', 'x.com', 'linkedin.com', 'instagram.com', 'bsky.app']):
                                if profile_info['website_from_page'] == '':
                                    profile_info['website_from_page'] = href
                        
                        # 查找组织和位置信息
                        if li.get('itemprop') == 'worksFor':
                            org_text = li.get_text(strip=True)
                            if org_text:
                                profile_info['organization_from_page'] = org_text
                        
                        if li.get('itemprop') == 'homeLocation':
                            location_span = li.find('span', class_='p-label')
                            if location_span:
                                profile_info['location_from_page'] = location_span.get_text(strip=True)
                    
                    except Exception:
                        continue
            
            return profile_info
            
        except Exception as e:
            print(f"⚠️ 爬取 {username} 主页失败: {e}")
            return profile_info
    
    def _extract_social_username(self, href: str, link_text: str) -> str:
        """从社交媒体链接中提取用户名"""
        try:
            if 'bsky.app/profile/' in href:
                username = href.split('/profile/')[-1]
                username = username.split('?')[0].split('#')[0]
                return username.lstrip('@')
            elif 'linkedin.com/in/' in href:
                username = href.split('/in/')[-1]
                username = username.split('?')[0].split('#')[0]
                return f"@{username}" if username and not username.startswith('@') else username
            else:
                parts = href.rstrip('/').split('/')
                if len(parts) > 0:
                    username = parts[-1]
                    username = username.split('?')[0].split('#')[0]
                    return f"@{username}" if username and not username.startswith('@') else username
            
            return link_text or href
        except Exception:
            return link_text or href
    
    def get_user_detailed_api_info(self, username: str) -> Optional[Dict]:
        """获取用户GitHub API详细信息"""
        try:
            self.wait_for_rate_limit()
            
            api_url = f"{self.base_url}/users/{username}"
            response = self.session.get(api_url)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            print(f"获取用户 {username} API信息失败: {e}")
            return None
    
    def process_page_info(self, usernames: List[str], repo_name: str, user_type: str) -> List[Dict]:
        """处理用户主页信息"""
        processed_users = []
        
        print(f"开始获取 {len(usernames)} 个用户的主页详细信息...")
        
        with tqdm(total=len(usernames), desc="获取主页信息") as pbar:
            for username in usernames:
                pbar.set_description(f"处理用户 {username}")
                
                # 1. 获取GitHub API信息
                api_info = self.get_user_detailed_api_info(username)
                if not api_info:
                    pbar.update(1)
                    continue
                
                # 2. 爬取用户主页获取社交媒体信息
                page_info = self.scrape_user_profile_page(username)
                
                # 3. 合并信息
                detailed_info = {
                    # 基础信息
                    'repo_name': repo_name,
                    'user_type': user_type,
                    'username': api_info.get('login', ''),
                    'display_name': api_info.get('name', ''),
                    'bio': api_info.get('bio', ''),
                    'company': page_info.get('organization_from_page', '') or api_info.get('company', ''),
                    'location': page_info.get('location_from_page', '') or api_info.get('location', ''),
                    'email': page_info.get('email_from_page', '') or api_info.get('email', ''),
                    'website': page_info.get('website_from_page', '') or api_info.get('blog', ''),
                    
                    # GitHub统计信息
                    'github_followers': api_info.get('followers', 0),
                    'github_following': api_info.get('following', 0),
                    'public_repos': api_info.get('public_repos', 0),
                    'created_at': api_info.get('created_at', ''),
                    'updated_at': api_info.get('updated_at', ''),
                    
                    # 社交媒体信息
                    'twitter': page_info.get('twitter_from_page', '') or page_info.get('x_from_page', ''),
                    'linkedin': page_info.get('linkedin_from_page', ''),
                    'bluesky': page_info.get('bluesky_from_page', ''),
                    'instagram': page_info.get('instagram_from_page', ''),
                    
                    # 链接信息
                    'avatar_url': api_info.get('avatar_url', ''),
                    'github_url': api_info.get('html_url', ''),
                    'profile_type': api_info.get('type', ''),
                    
                    # 状态标记
                    'has_detailed_info': True,
                    'has_page_info': True,
                    'has_twitter_info': False
                }
                
                processed_users.append(detailed_info)
                
                # 实时插入数据库（更新现有记录）
                if self.enable_realtime_insert:
                    self._insert_user_to_db(detailed_info)
                
                # 添加延迟，避免请求过快
                time.sleep(config.USER_REQUEST_DELAY)
                pbar.update(1)
        
        # 清空缓冲区
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
        
        print(f"成功获取 {len(processed_users)} 个用户的主页详细信息")
        return processed_users


class TwitterInfoCrawler(BaseModule):
    """Twitter信息爬虫模块 - 基于已有主页信息获取Twitter数据"""
    
    def __init__(self, token: str = None, enable_realtime_insert: bool = None):
        """初始化Twitter爬虫模块"""
        super().__init__(token, enable_realtime_insert)
        self.twitter_crawler = None
        self.twitter_enabled = config.TWITTER_ENABLE
    
    def _initialize_twitter_crawler(self) -> bool:
        """初始化Twitter爬虫"""
        if not self.twitter_enabled:
            return False
        
        if self.twitter_crawler and self.twitter_crawler.initialized:
            return True
        
        try:
            print("🐦 正在初始化Twitter粉丝数爬虫...")
            self.twitter_crawler = TwitterFollowerCrawler(
                headless=config.TWITTER_HEADLESS,
                cookie_file=None
            )
            
            if self.twitter_crawler.initialize():
                print("✅ Twitter爬虫初始化成功")
                return True
            else:
                print("⚠️ Twitter爬虫初始化失败，将禁用Twitter粉丝数爬取")
                self.twitter_enabled = False
                return False
                
        except Exception as e:
            print(f"❌ 初始化Twitter爬虫失败: {e}")
            self.twitter_enabled = False
            return False
    
    def get_twitter_followers_count(self, twitter_username: str) -> Optional[int]:
        """获取Twitter用户的粉丝数"""
        if not self.twitter_enabled:
            return None
        
        try:
            # 确保Twitter爬虫已初始化
            if not self._initialize_twitter_crawler():
                return None
            
            # 清理用户名
            username = twitter_username.strip().lstrip('@')
            if not username:
                return None
            
            # 获取粉丝数
            followers_count = self.twitter_crawler.get_user_followers_count(username)
            
            # 添加短暂延迟，避免请求过快
            time.sleep(config.TWITTER_DELAY)
            
            return followers_count
            
        except Exception as e:
            print(f"⚠️ 获取Twitter用户 @{twitter_username} 粉丝数失败: {e}")
            return None
    
    def get_users_with_twitter_links(self, repo_name: str, user_type: str) -> List[Dict]:
        """从数据库获取有Twitter链接但未获取粉丝数的用户"""
        if not self.db_manager:
            print("❌ 数据库未连接，无法获取用户列表")
            return []
        
        try:
            print("📊 正在从数据库获取有Twitter链接的用户...")
            return self.db_manager.get_users_with_twitter_links(repo_name, user_type)
        except Exception as e:
            print(f"❌ 获取Twitter用户列表失败: {e}")
            return []
    
    def process_twitter_info(self, users_with_twitter: List[Dict]) -> List[Dict]:
        """处理Twitter信息"""
        processed_users = []
        
        if not users_with_twitter:
            print("❌ 没有需要处理Twitter信息的用户")
            return processed_users
        
        print(f"开始获取 {len(users_with_twitter)} 个用户的Twitter粉丝数...")
        
        with tqdm(total=len(users_with_twitter), desc="获取Twitter信息") as pbar:
            for user in users_with_twitter:
                username = user.get('username', '')
                twitter_username = user.get('twitter', '').strip()
                
                pbar.set_description(f"处理 {username} 的Twitter")
                
                if not twitter_username:
                    pbar.update(1)
                    continue
                
                # 获取Twitter粉丝数
                followers_count = self.get_twitter_followers_count(twitter_username)
                
                # 更新用户信息
                updated_user = user.copy()
                updated_user['twitter_followers'] = followers_count if followers_count is not None else 0
                updated_user['has_twitter_info'] = True
                
                processed_users.append(updated_user)
                
                # 实时插入数据库（更新现有记录）
                if self.enable_realtime_insert:
                    self._insert_user_to_db(updated_user)
                
                pbar.update(1)
        
        # 清空缓冲区
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
        
        print(f"成功获取 {len(processed_users)} 个用户的Twitter信息")
        return processed_users
    
    def close(self):
        """关闭资源"""
        super().close()
        if self.twitter_crawler:
            self.twitter_crawler.close()


class ModularCrawlerManager:
    """模块化爬虫管理器"""
    
    def __init__(self, enable_realtime_insert: bool = True):
        """初始化管理器"""
        self.enable_realtime_insert = enable_realtime_insert
        self.basic_crawler = None
        self.page_crawler = None
        self.twitter_crawler = None
    
    def get_basic_crawler(self) -> BasicInfoCrawler:
        """获取基础信息爬虫"""
        if not self.basic_crawler:
            self.basic_crawler = BasicInfoCrawler(enable_realtime_insert=self.enable_realtime_insert)
        return self.basic_crawler
    
    def get_page_crawler(self) -> PageInfoCrawler:
        """获取主页信息爬虫"""
        if not self.page_crawler:
            self.page_crawler = PageInfoCrawler(enable_realtime_insert=self.enable_realtime_insert)
        return self.page_crawler
    
    def get_twitter_crawler(self) -> TwitterInfoCrawler:
        """获取Twitter信息爬虫"""
        if not self.twitter_crawler:
            self.twitter_crawler = TwitterInfoCrawler(enable_realtime_insert=self.enable_realtime_insert)
        return self.twitter_crawler
    
    def close_all(self):
        """关闭所有爬虫"""
        if self.basic_crawler:
            self.basic_crawler.close()
        if self.page_crawler:
            self.page_crawler.close()
        if self.twitter_crawler:
            self.twitter_crawler.close() 