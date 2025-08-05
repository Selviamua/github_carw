#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GitHub 仓库用户爬虫
根据项目名称爬取star或fork用户列表，并可选择获取用户详细信息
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


class RepoUsersCrawler:
    """GitHub仓库用户爬虫类"""
    
    def __init__(self, token: str = None, enable_realtime_insert: bool = None):
        """
        初始化爬虫
        
        Args:
            token: GitHub API token (如果不提供则使用配置文件中的token)
            enable_realtime_insert: 是否启用实时插入数据库
        """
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
        
        # 实时插入配置
        self.enable_realtime_insert = enable_realtime_insert if enable_realtime_insert is not None else config.REALTIME_INSERT
        self.db_manager = None
        self.batch_buffer = []  # 批量插入缓冲区
        self.batch_size = config.BATCH_SIZE
        self.session_start_time = None  # 本次会话开始时间，用于追踪新插入的记录
        self.current_session_users = []  # 本次会话实际插入的用户列表
        
        # Twitter爬虫相关
        self.twitter_crawler = None
        self.twitter_enabled = config.TWITTER_ENABLE
        
        # 初始化数据库连接
        if self.enable_realtime_insert:
            try:
                self.db_manager = DatabaseManager()
                print(f"✅ 实时数据库插入已启用")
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
    
    def extract_repo_from_url(self, repo_url: str) -> Optional[str]:
        """从GitHub URL中提取仓库名称"""
        if not repo_url:
            return None
        
        # 清理URL
        repo_url = repo_url.strip().rstrip('/')
        
        # 支持多种URL格式
        patterns = [
            r'github\.com/([^/]+/[^/]+)/?$',  # https://github.com/owner/repo
            r'github\.com/([^/]+/[^/]+)/.*',  # https://github.com/owner/repo/issues等
            r'^([^/]+/[^/]+)/?$',             # 直接的owner/repo格式
        ]
        
        for pattern in patterns:
            match = re.search(pattern, repo_url, re.IGNORECASE)
            if match:
                repo_name = match.group(1)
                # 验证提取的仓库名格式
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
        
        # 检查字符合法性
        if not re.match(r'^[a-zA-Z0-9._-]+$', owner) or not re.match(r'^[a-zA-Z0-9._-]+$', repo):
            return False
        
        return True
    
    def validate_repo_url(self, repo_url: str) -> Tuple[bool, str, Optional[str]]:
        """验证仓库URL并提取仓库名称"""
        if not repo_url:
            return False, "仓库地址不能为空", None
        
        # 提取仓库名称
        repo_name = self.extract_repo_from_url(repo_url)
        
        if not repo_name:
            return False, "无效的GitHub仓库地址。支持格式：\n  - https://github.com/owner/repo\n  - github.com/owner/repo\n  - owner/repo", None
        
        return True, "", repo_name
    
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
        
        # 根据用户类型确定API端点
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
                    'per_page': 100,  # 每页最多100个
                    'page': page
                }
                
                print(f"正在获取第 {page} 页...")
                response = self.session.get(endpoint, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                if not data:
                    print("没有更多数据")
                    break
                
                # 处理不同类型的响应
                if user_type == 'stargazers':
                    # stargazers直接返回用户列表
                    page_users = data
                else:
                    # forks返回fork仓库列表，需要提取owner信息
                    page_users = [fork['owner'] for fork in data]
                
                users.extend(page_users)
                print(f"已获取 {len(users)} 个用户")
                
                # 如果返回的数据少于100，说明已经是最后一页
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
    
    def get_user_detailed_info(self, username: str, repo_name: str = None, user_type: str = None) -> Optional[Dict]:
        """获取用户详细信息（包括GitHub API和网页爬取）"""
        try:
            # 1. 获取GitHub API信息
            self.wait_for_rate_limit()
            
            api_url = f"{self.base_url}/users/{username}"
            response = self.session.get(api_url)
            response.raise_for_status()
            
            api_info = response.json()
            
            # 2. 爬取用户主页获取社交媒体信息
            page_info = self.scrape_user_profile_page(username)
            
            # 3. 合并信息
            detailed_info = {
                # 基础信息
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
                'twitter_followers': 0,  # 默认值，稍后会尝试获取
                'linkedin': page_info.get('linkedin_from_page', ''),
                'bluesky': page_info.get('bluesky_from_page', ''),
                'instagram': page_info.get('instagram_from_page', ''),
                
                # 链接信息
                'avatar_url': api_info.get('avatar_url', ''),
                'github_url': api_info.get('html_url', ''),
                'profile_type': api_info.get('type', ''),  # User 或 Organization
                
                # 数据库相关字段
                'repo_name': repo_name,
                'user_type': user_type,
                'has_detailed_info': True
            }
            
            # 4. 尝试获取Twitter粉丝数
            twitter_username = detailed_info.get('twitter', '').strip()
            if twitter_username and self.twitter_enabled:
                followers_count = self.get_twitter_followers_count(twitter_username)
                if followers_count is not None:
                    detailed_info['twitter_followers'] = followers_count
            
            # 5. 实时插入数据库
            if self.enable_realtime_insert and repo_name and user_type:
                self._insert_user_to_db(detailed_info)
            
            return detailed_info
            
        except Exception as e:
            print(f"获取用户 {username} 详细信息失败: {e}")
            return None
    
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
    
    def _insert_user_to_db(self, user_data: Dict):
        """实时插入用户数据到数据库"""
        if not self.db_manager:
            return
        
        try:
            # 添加到批量缓冲区
            self.batch_buffer.append(user_data.copy())
            
            # 当缓冲区达到批量大小时，执行批量插入
            if len(self.batch_buffer) >= self.batch_size:
                self._flush_batch_buffer()
                
        except Exception as e:
            print(f"❌ 实时插入数据库失败: {e}")
            # 不要因为数据库错误而中断整个程序
            pass
    
    def _flush_batch_buffer(self):
        """清空批量插入缓冲区"""
        if not self.batch_buffer or not self.db_manager:
            return
        
        try:
            # 记录插入前的用户名，用于追踪本次会话插入的用户
            buffer_usernames = [user.get('username', '') for user in self.batch_buffer if user.get('username')]
            buffer_size = len(self.batch_buffer)
            
            print(f"🔄 准备批量插入 {buffer_size} 条记录到数据库...")
            
            success_count = self.db_manager.batch_insert_users(self.batch_buffer)
            print(f"💾 批量插入数据库: {success_count}/{buffer_size} 条记录")
            
            # 只记录成功插入的用户（这里简化处理，假设按顺序插入）
            if success_count > 0:
                # 添加成功插入的用户到会话列表
                successful_usernames = buffer_usernames[:success_count]
                self.current_session_users.extend(successful_usernames)
                print(f"✅ 已记录 {len(successful_usernames)} 个用户到当前会话")
            
            # 如果插入成功率很低，给出警告
            if success_count < buffer_size * 0.5:  # 成功率低于50%
                print(f"⚠️ 数据库插入成功率较低: {success_count}/{buffer_size} ({success_count/buffer_size*100:.1f}%)")
                print("💡 建议检查数据格式或数据库连接状态")
            
            self.batch_buffer.clear()
            
        except Exception as e:
            print(f"❌ 批量插入过程中出错: {e}")
            print(f"⚠️ 数据库插入失败，但爬虫将继续运行")
            print(f"📊 缓冲区中有 {len(self.batch_buffer)} 条数据将在程序结束时尝试保存到文件")
            # 不清空缓冲区，留给中断处理函数保存
            # self.batch_buffer.clear()
    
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
            
            # 尝试初始化，如果失败则禁用Twitter功能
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
        """
        获取Twitter用户的粉丝数
        
        Args:
            twitter_username: Twitter用户名
            
        Returns:
            粉丝数，获取失败返回None
        """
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
    
    def _process_basic_user_for_db(self, user: Dict, repo_name: str, user_type: str) -> Dict:
        """处理基础用户信息用于数据库插入"""
        return {
            'repo_name': repo_name,
            'user_type': user_type,
            'username': user.get('login', ''),
            'display_name': user.get('name', ''),
            'avatar_url': user.get('avatar_url', ''),
            'github_url': user.get('html_url', ''),
            'profile_type': user.get('type', ''),
            'has_detailed_info': False
        }
    
    def process_users_with_details(self, users: List[Dict], get_detailed_info: bool = True, 
                                 repo_name: str = None, user_type: str = None) -> List[Dict]:
        """处理用户列表，可选择获取详细信息"""
        processed_users = []
        
        if not get_detailed_info:
            # 只返回基础信息，但如果启用实时插入则插入到数据库
            for user in users:
                basic_info = {
                    'username': user.get('login', ''),
                    'display_name': user.get('name', ''),
                    'avatar_url': user.get('avatar_url', ''),
                    'github_url': user.get('html_url', ''),
                    'profile_type': user.get('type', '')
                }
                processed_users.append(basic_info)
                
                # 实时插入基础信息到数据库
                if self.enable_realtime_insert and repo_name and user_type:
                    db_data = self._process_basic_user_for_db(user, repo_name, user_type)
                    self._insert_user_to_db(db_data)
            
            # 清空剩余的缓冲区
            if self.enable_realtime_insert:
                self._flush_batch_buffer()
            
            return processed_users
        
        # 获取详细信息
        print(f"开始获取 {len(users)} 个用户的详细信息...")
        
        # 如果启用数据库，检查已存在的用户
        existing_users = set()
        if self.enable_realtime_insert and self.db_manager and repo_name and user_type:
            try:
                existing_users = self.db_manager.get_existing_users(repo_name, user_type)
                print(f"📊 数据库中已存在 {len(existing_users)} 个用户")
            except Exception as e:
                print(f"⚠️ 获取已存在用户失败: {e}")
                existing_users = set()
        
        with tqdm(total=len(users), desc="获取用户详细信息") as pbar:
            for user in users:
                username = user.get('login', '')
                if not username:
                    continue
                
                pbar.set_description(f"处理用户 {username}")
                
                # 如果用户已存在于数据库中，跳过处理
                if username in existing_users:
                    pbar.set_description(f"跳过已存在用户 {username}")
                    pbar.update(1)
                    continue
                
                detailed_info = self.get_user_detailed_info(username, repo_name, user_type)
                if detailed_info:
                    processed_users.append(detailed_info)
                
                # 添加延迟，避免请求过快
                time.sleep(config.USER_REQUEST_DELAY)
                pbar.update(1)
        
        # 清空剩余的缓冲区
        if self.enable_realtime_insert:
            self._flush_batch_buffer()
        
        print(f"成功获取 {len(processed_users)} 个用户的详细信息")
        return processed_users
    
    def save_to_excel(self, data: List[Dict], filename: str = None):
        """保存数据到Excel文件"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"repo_users_{timestamp}.xlsx"
        
        filepath = os.path.join(config.OUTPUT_DIR, filename)
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        
        try:
            df = pd.DataFrame(data)
            df.to_excel(filepath, index=False)
            print(f"✅ 数据已保存到 {filepath}")
            print(f"📊 共保存 {len(data)} 条记录")
        except Exception as e:
            print(f"❌ 保存Excel文件失败: {e}")
    
    def save_to_csv(self, data: List[Dict], filename: str = None):
        """保存数据到CSV文件"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"repo_users_{timestamp}.csv"
        
        filepath = os.path.join(config.OUTPUT_DIR, filename)
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        
        try:
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, encoding=config.CSV_ENCODING)
            print(f"✅ 数据已保存到 {filepath}")
            print(f"📊 共保存 {len(data)} 条记录")
        except Exception as e:
            print(f"❌ 保存CSV文件失败: {e}")
    
    def _auto_export_on_interrupt(self, save_files: bool, format_choice: str, 
                                repo_name: str, user_type: str, user_type_name: str):
        """程序中断时自动导出数据到文件（优先数据库，数据库失败则使用缓冲区数据）"""
        if not save_files:
            return
        
        try:
            # 合并缓冲区中还未插入的用户和已插入的用户
            all_session_users = self.current_session_users.copy()
            if self.batch_buffer:
                buffer_usernames = [user.get('username', '') for user in self.batch_buffer if user.get('username')]
                all_session_users.extend(buffer_usernames)
            
            # 去重
            session_users_set = list(set(all_session_users))
            
            print(f"\n🔄 检测到程序中断，自动导出本次会话的数据...")
            print(f"📊 缓冲区中有 {len(self.batch_buffer)} 条待插入数据")
            print(f"📊 本次会话共处理 {len(session_users_set)} 个用户")
            
            # 方案1: 尝试从数据库导出（如果有成功插入的数据）
            export_success = False
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_filename = f"{repo_name.replace('/', '_')}_{user_type}_recovery_{timestamp}"
            
            if self.enable_realtime_insert and self.db_manager and len(self.current_session_users) > 0:
                print("🔄 尝试从数据库导出已保存的数据...")
                
                try:
                    # 使用会话开始时间过滤数据，确保只导出本次会话的数据
                    if self.session_start_time:
                        session_data_count = self.db_manager.get_user_count_since_time(
                            repo_name, user_type, self.session_start_time
                        )
                        print(f"📊 数据库中本次会话共有 {session_data_count} 条最新 {user_type_name} 数据")
                    else:
                        session_data_count = len(self.current_session_users)
                    
                    if session_data_count > 0:
                        # 根据用户选择的格式导出
                        if format_choice in ['1', '3']:  # Excel
                            excel_filename = f"./data/output/{base_filename}_from_db.xlsx"
                            try:
                                # 导出本次会话的数据
                                temp_csv = f"./data/output/temp_db_{timestamp}.csv"
                                if self.session_start_time:
                                    success = self.db_manager.export_session_data_to_csv(
                                        temp_csv, repo_name, user_type, self.session_start_time
                                    )
                                else:
                                    success = self.db_manager.export_users_to_csv(
                                        temp_csv, repo_name, user_type, self.current_session_users
                                    )
                                
                                if success:
                                    import pandas as pd
                                    df = pd.read_csv(temp_csv)
                                    os.makedirs(os.path.dirname(excel_filename), exist_ok=True)
                                    df.to_excel(excel_filename, index=False)
                                    print(f"✅ 已从数据库导出Excel文件: {excel_filename}")
                                    export_success = True
                                    # 删除临时CSV文件
                                    os.remove(temp_csv)
                            except Exception as e:
                                print(f"❌ 从数据库导出Excel文件失败: {e}")
                        
                        if format_choice in ['2', '3']:  # CSV
                            csv_filename = f"./data/output/{base_filename}_from_db.csv"
                            try:
                                if self.session_start_time:
                                    success = self.db_manager.export_session_data_to_csv(
                                        csv_filename, repo_name, user_type, self.session_start_time
                                    )
                                else:
                                    success = self.db_manager.export_users_to_csv(
                                        csv_filename, repo_name, user_type, self.current_session_users
                                    )
                                
                                if success:
                                    print(f"✅ 已从数据库导出CSV文件: {csv_filename}")
                                    export_success = True
                            except Exception as e:
                                print(f"❌ 从数据库导出CSV文件失败: {e}")
                        
                        if export_success:
                            print(f"🎉 数据库恢复完成！本次会话最新数据已保存，共计 {session_data_count} 条记录")
                
                except Exception as e:
                    print(f"❌ 从数据库导出过程中出错: {e}")
            
            # 方案2: 如果数据库导出失败或没有数据，使用缓冲区数据直接保存
            if not export_success and self.batch_buffer:
                print("🔄 数据库导出失败，使用缓冲区数据直接保存...")
                
                try:
                    buffer_filename_base = f"{repo_name.replace('/', '_')}_{user_type}_buffer_{timestamp}"
                    
                    # 根据用户选择的格式保存缓冲区数据
                    if format_choice in ['1', '3']:  # Excel
                        excel_filename = f"./data/output/{buffer_filename_base}.xlsx"
                        try:
                            os.makedirs(os.path.dirname(excel_filename), exist_ok=True)
                            import pandas as pd
                            df = pd.DataFrame(self.batch_buffer)
                            df.to_excel(excel_filename, index=False)
                            print(f"✅ 已保存缓冲区数据到Excel文件: {excel_filename}")
                            export_success = True
                        except Exception as e:
                            print(f"❌ 保存缓冲区数据到Excel失败: {e}")
                    
                    if format_choice in ['2', '3']:  # CSV
                        csv_filename = f"./data/output/{buffer_filename_base}.csv"
                        try:
                            os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
                            import pandas as pd
                            df = pd.DataFrame(self.batch_buffer)
                            df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
                            print(f"✅ 已保存缓冲区数据到CSV文件: {csv_filename}")
                            export_success = True
                        except Exception as e:
                            print(f"❌ 保存缓冲区数据到CSV失败: {e}")
                    
                    if export_success:
                        print(f"🎉 缓冲区数据恢复完成！共保存 {len(self.batch_buffer)} 条记录")
                
                except Exception as e:
                    print(f"❌ 保存缓冲区数据过程中出错: {e}")
            
            # 方案3: 如果以上都失败，提示用户手动操作
            if not export_success:
                if len(self.batch_buffer) > 0:
                    print("⚠️ 自动导出失败，但缓冲区中仍有数据")
                    print("💡 您可以稍后使用 python db_manager_tool.py 手动导出数据")
                elif len(self.current_session_users) > 0:
                    print("⚠️ 自动导出失败，但数据库中可能有本次会话的数据")
                    print("💡 您可以稍后使用 python db_manager_tool.py 手动导出数据")
                else:
                    print("📝 本次会话没有成功保存任何数据")
                
        except Exception as e:
            print(f"❌ 自动导出过程中出错: {e}")
            print("💡 您可以稍后使用 python db_manager_tool.py 手动导出数据")
    
    def run_interactive(self):
        """交互式运行爬虫"""
        print("🚀 GitHub 仓库用户爬虫")
        print("=" * 50)
        
        # 初始化变量，确保在异常处理中可用
        repo_name = ""
        user_type = ""
        user_type_name = ""
        save_files = False
        format_choice = '1'
        
        # 1. 输入仓库地址
        while True:
            repo_url = input("请输入GitHub仓库地址: ").strip()
            
            # 验证仓库地址格式并提取仓库名称
            is_valid, error_msg, repo_name = self.validate_repo_url(repo_url)
            if not is_valid:
                print(f"❌ {error_msg}")
                print("💡 示例格式：")
                print("   - https://github.com/microsoft/vscode")
                print("   - github.com/facebook/react")
                print("   - microsoft/vscode")
                continue
            
            # 检查仓库是否存在
            print(f"🔍 检查仓库 {repo_name} 是否存在...")
            exists, repo_info = self.check_repo_exists(repo_name)
            
            if not exists:
                print(f"❌ 仓库 {repo_name} 不存在或无法访问")
                continue
            
            print(f"✅ 仓库存在: {repo_info['full_name']}")
            print(f"📄 描述: {repo_info.get('description', '无描述')}")
            print(f"⭐ Stars: {repo_info.get('stargazers_count', 0):,}")
            print(f"🍴 Forks: {repo_info.get('forks_count', 0):,}")
            break
        
        # 2. 选择用户类型
        print("\n请选择要爬取的用户类型:")
        print("1. Star 用户 (点赞该仓库的用户)")
        print("2. Fork 用户 (复制该仓库的用户)")
        
        while True:
            choice = input("请输入选择 (1/2): ").strip()
            if choice == '1':
                user_type = 'stargazers'
                user_type_name = 'Star用户'
                break
            elif choice == '2':
                user_type = 'forks'
                user_type_name = 'Fork用户'
                break
            else:
                print("❌ 请输入 1 或 2")
        
        # 3. 设置爬取页数
        max_pages = 10
        pages_input = input(f"请输入最大爬取页数 (默认10页，每页100个用户): ").strip()
        if pages_input.isdigit():
            max_pages = int(pages_input)
        
        # 4. 选择是否获取详细信息
        print("\n是否获取用户详细信息？")
        print("1. 是 (包括邮箱、Twitter等社交媒体信息，较慢)")
        print("2. 否 (仅基础信息，较快)")
        
        while True:
            detail_choice = input("请输入选择 (1/2): ").strip()
            if detail_choice == '1':
                get_detailed_info = True
                break
            elif detail_choice == '2':
                get_detailed_info = False
                break
            else:
                print("❌ 请输入 1 或 2")
        
        # 5. 选择数据存储方式
        print("\n请选择数据存储方式:")
        print("1. 仅保存文件 (Excel/CSV)")
        print("2. 实时插入数据库 + 保存文件")
        print("3. 仅实时插入数据库")
        
        while True:
            storage_choice = input("请输入选择 (1/2/3): ").strip()
            if storage_choice in ['1', '2', '3']:
                break
            else:
                print("❌ 请输入 1、2 或 3")
        
        # 根据选择设置数据库和文件保存选项
        if storage_choice == '1':
            # 禁用数据库，仅保存文件
            self.enable_realtime_insert = False
            save_files = True
        elif storage_choice == '2':
            # 启用数据库 + 保存文件
            if not self.enable_realtime_insert:
                # 重新初始化数据库连接
                try:
                    self.db_manager = DatabaseManager()
                    self.enable_realtime_insert = True
                    print("✅ 数据库连接已启用")
                except Exception as e:
                    print(f"❌ 数据库连接失败: {e}")
                    print("⚠️ 将使用纯文件模式")
                    self.enable_realtime_insert = False
            save_files = True
        elif storage_choice == '3':
            # 仅数据库，不保存文件
            if not self.enable_realtime_insert:
                try:
                    self.db_manager = DatabaseManager()
                    self.enable_realtime_insert = True
                    print("✅ 数据库连接已启用")
                except Exception as e:
                    print(f"❌ 数据库连接失败，将改为保存到文件: {e}")
                    self.enable_realtime_insert = False
                    save_files = True
            else:
                save_files = False
        
        # 6. 选择输出格式（如果需要保存文件）
        format_choice = '1'  # 默认Excel
        if save_files:
            print("\n请选择输出格式:")
            print("1. Excel (.xlsx)")
            print("2. CSV (.csv)")
            print("3. 两种格式都保存")
            
            while True:
                format_choice = input("请输入选择 (1/2/3): ").strip()
                if format_choice in ['1', '2', '3']:
                    break
                else:
                    print("❌ 请输入 1、2 或 3")
        
        # 7. 确认开始
        print(f"\n📋 配置确认:")
        print(f"  仓库: {repo_name}")
        print(f"  用户类型: {user_type_name}")
        print(f"  最大页数: {max_pages}")
        print(f"  详细信息: {'是' if get_detailed_info else '否'}")
        print(f"  数据库插入: {'是' if self.enable_realtime_insert else '否'}")
        print(f"  保存文件: {'是' if save_files else '否'}")
        if get_detailed_info and config.TWITTER_ENABLE:
            print(f"  Twitter粉丝数: {'启用' if self.twitter_enabled else '禁用'}")
        
        # 8. Twitter登录检查（在确认开始之前）
        if get_detailed_info and config.TWITTER_ENABLE and self.twitter_enabled:
            print(f"\n🐦 Twitter功能预检查:")
            print("开始爬取前需要验证Twitter登录状态...")
            
            try:
                # 预先初始化Twitter爬虫
                if not self._initialize_twitter_crawler():
                    print("⚠️ Twitter爬虫初始化失败")
                    print("🤔 您有以下选择:")
                    print("1. 继续爬取（跳过Twitter粉丝数）")
                    print("2. 取消操作，稍后解决Twitter问题再试")
                    
                    twitter_choice = input("请选择 (1/2): ").strip()
                    if twitter_choice == '1':
                        self.twitter_enabled = False
                        print("✅ 将继续爬取，但跳过Twitter粉丝数")
                    else:
                        print("❌ 用户取消操作")
                        print("💡 提示：您可以稍后在config.py中设置 TWITTER_ENABLE = False 来禁用Twitter功能")
                        return
                else:
                    print("✅ Twitter功能已就绪，可以获取用户粉丝数")
                    
            except Exception as e:
                print(f"⚠️ Twitter功能检查过程中出错: {e}")
                print("🤔 您有以下选择:")
                print("1. 继续爬取（跳过Twitter粉丝数）")
                print("2. 取消操作")
                
                twitter_choice = input("请选择 (1/2): ").strip()
                if twitter_choice == '1':
                    self.twitter_enabled = False
                    print("✅ 将继续爬取，但跳过Twitter粉丝数")
                else:
                    print("❌ 用户取消操作")
                    return
        
        confirm = input("\n确认开始爬取？(y/N): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("❌ 用户取消操作")
            return
        
        try:
            # 7. 开始爬取
            print("\n🚀 开始爬取...")
            
            # 设置本次会话开始时间
            self.session_start_time = datetime.now()
            print(f"📅 会话开始时间: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 检查API速率限制
            print("📊 检查API速率限制...")
            rate_limit = self.check_rate_limit()
            if rate_limit and 'core' in rate_limit:
                print(f"   当前限制: {rate_limit['core']['remaining']}/{rate_limit['core']['limit']}")
            
            # 显示Twitter功能状态
            if get_detailed_info and config.TWITTER_ENABLE:
                print(f"🐦 Twitter粉丝数爬取: {'启用' if self.twitter_enabled else '禁用'}")
                if self.twitter_enabled:
                    print("   (首次使用时需要在浏览器中登录Twitter)")
            
            # 获取用户列表
            users = self.get_repo_users(repo_name, user_type, max_pages)
            
            if not users:
                print("❌ 未获取到任何用户数据")
                return
            
            # 处理用户数据
            processed_users = self.process_users_with_details(users, get_detailed_info, repo_name, user_type)
            
            if not processed_users:
                print("❌ 处理用户数据失败")
                return
            
            # 8. 保存数据
            if save_files and processed_users:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base_filename = f"{repo_name.replace('/', '_')}_{user_type}_{timestamp}"
                
                if format_choice in ['1', '3']:
                    self.save_to_excel(processed_users, f"{base_filename}.xlsx")
                
                if format_choice in ['2', '3']:
                    self.save_to_csv(processed_users, f"{base_filename}.csv")
            
            # 9. 显示数据库统计
            if self.enable_realtime_insert and self.db_manager:
                total_count = self.db_manager.get_user_count(repo_name, user_type)
                print(f"\n📊 数据库统计:")
                print(f"  仓库 {repo_name} 的 {user_type_name} 总数: {total_count}")
                
                # 提供导出选项
                export_choice = input("\n是否导出数据库数据到CSV文件？(y/N): ").strip().lower()
                if export_choice in ['y', 'yes']:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    export_filename = f"./data/output/{repo_name.replace('/', '_')}_{user_type}_from_db_{timestamp}.csv"
                    if self.db_manager.export_to_csv(export_filename, repo_name, user_type):
                        print(f"✅ 数据库数据已导出")
            
            print("\n🎉 爬取完成！")
            
        except KeyboardInterrupt:
            print("\n❌ 用户中断操作")
            # 先清空缓冲区，确保数据被插入到数据库
            if self.enable_realtime_insert:
                self._flush_batch_buffer()
            # 然后导出数据库中的数据
            self._auto_export_on_interrupt(save_files, format_choice, repo_name, user_type, user_type_name)
        except Exception as e:
            print(f"\n❌ 爬取过程中出错: {e}")
            # 先清空缓冲区，确保数据被插入到数据库
            if self.enable_realtime_insert:
                self._flush_batch_buffer()
            # 然后导出数据库中的数据
            self._auto_export_on_interrupt(save_files, format_choice, repo_name, user_type, user_type_name)
        finally:
            # 关闭Twitter爬虫
            if self.twitter_crawler:
                self.twitter_crawler.close()
            # 关闭数据库连接
            if self.enable_realtime_insert and self.db_manager:
                self.db_manager.close()


def main():
    """主函数"""
    try:
        crawler = RepoUsersCrawler()
        crawler.run_interactive()
    except Exception as e:
        print(f"❌ 程序运行出错: {e}")


if __name__ == "__main__":
    main() 