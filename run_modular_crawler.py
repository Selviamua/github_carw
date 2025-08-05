#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GitHub 模块化爬虫运行器
支持分阶段执行：基础信息 -> 主页信息 -> Twitter信息
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional
import config
from database_manager import DatabaseManager
from modular_crawler import (
    BasicInfoCrawler, 
    PageInfoCrawler, 
    TwitterInfoCrawler, 
    ModularCrawlerManager
)


class ModularCrawlerRunner:
    """模块化爬虫运行器"""
    
    def __init__(self):
        """初始化运行器"""
        self.manager = ModularCrawlerManager(enable_realtime_insert=True)
        self.db_manager = None
        try:
            self.db_manager = DatabaseManager()
            print("✅ 数据库连接成功")
        except Exception as e:
            print(f"❌ 数据库连接失败: {e}")
            print("⚠️ 部分功能将不可用")
    
    def show_project_status(self, repo_name: str, user_type: str):
        """显示项目当前状态"""
        if not self.db_manager:
            print("❌ 数据库未连接，无法显示状态")
            return
        
        try:
            stats = self.db_manager.get_users_count_by_status(repo_name, user_type)
            
            print(f"\n📊 项目状态统计 - {repo_name} ({user_type})")
            print("=" * 60)
            print(f"总用户数:        {stats['total']:,}")
            print(f"仅基础信息:      {stats['basic_only']:,}")
            print(f"已有主页信息:    {stats['has_page_info']:,}")
            print(f"已有Twitter信息: {stats['has_twitter_info']:,}")
            print()
            
            if stats['total'] > 0:
                page_rate = stats['has_page_info'] / stats['total'] * 100
                twitter_rate = stats['has_twitter_info'] / stats['total'] * 100
                print(f"主页信息完成度:  {page_rate:.1f}%")
                print(f"Twitter信息完成度: {twitter_rate:.1f}%")
        
        except Exception as e:
            print(f"❌ 获取状态统计失败: {e}")
    
    # def stage_1_basic_info(self, repo_name: str, user_type: str, max_pages: int = 10) -> bool:
    #     """阶段1：获取基础信息"""
    #     print("\n🚀 阶段1：获取用户基础信息")
    #     print("=" * 50)
        
    #     try:
    #         basic_crawler = self.manager.get_basic_crawler()
            
    #         # 验证仓库
    #         exists, repo_info = basic_crawler.check_repo_exists(repo_name)
    #         if not exists:
    #             print(f"❌ 仓库 {repo_name} 不存在或无法访问")
    #             return False
            
    #         print(f"✅ 仓库: {repo_info['full_name']}")
    #         print(f"⭐ Stars: {repo_info.get('stargazers_count', 0):,}")
    #         print(f"🍴 Forks: {repo_info.get('forks_count', 0):,}")
            
    #         # 获取用户列表
    #         users = basic_crawler.get_repo_users(repo_name, user_type, max_pages)
    #         if not users:
    #             print("❌ 未获取到用户数据")
    #             return False
            
    #         # 处理基础信息
    #         processed_users = basic_crawler.process_basic_info(users, repo_name, user_type)
            
    #         # 保存到文件
    #         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    #         filename = f"{repo_name.replace('/', '_')}_{user_type}_basic_{timestamp}"
    #         basic_crawler.save_to_excel(processed_users, f"{filename}.xlsx")
    #         basic_crawler.save_to_csv(processed_users, f"{filename}.csv")
            
    #         print(f"\n✅ 阶段1完成！获取了 {len(processed_users)} 个用户的基础信息")
    #         return True
            
    #     except Exception as e:
    #         print(f"❌ 阶段1执行失败: {e}")
    #         return False
    #     finally:
    #         # 不关闭爬虫，可能还会用到
    #         pass
    
# ===================================================================
# 请用这个新函数替换 run_modular_crawler.py 中旧的 stage_1_basic_info
# ===================================================================

    def stage_1_basic_info(self, repo_name: str, user_type: str, max_pages: int = 10) -> bool:
        """
        【已改造】阶段1 Plus：获取基础用户列表，并直接通过API获取所有详细信息。
        这是一个稳定、无网页抓取的版本。
        """
        print("\n🚀 阶段1 Plus：获取基础列表并获取详细API信息")
        print("=" * 50)
        
        try:
            basic_crawler = self.manager.get_basic_crawler()
            
            # 验证仓库
            exists, repo_info = basic_crawler.check_repo_exists(repo_name)
            if not exists:
                print(f"❌ 仓库 {repo_name} 不存在或无法访问")
                return False
            
            print(f"✅ 仓库: {repo_info['full_name']}")
            
            # 1. 先获取所有需要处理的用户名
            print("\n--- 步骤 1/2: 获取用户ID列表 ---")
            users = basic_crawler.get_repo_users(repo_name, user_type, max_pages)
            if not users:
                print("❌ 未获取到用户数据")
                return False
            
            usernames = [user.get('login') for user in users if user.get('login')]
            
            # 2. 调用我们新增的稳定方法来处理这些用户
            print("\n--- 步骤 2/2: 遍历列表，通过API获取每个用户的详细信息 ---")
            # 调用在 modular_crawler.py 中新增的函数
            processed_users = basic_crawler.process_api_details(usernames, repo_name, user_type)
            
            # 3. 保存最终的详细信息到文件
            if processed_users:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{repo_name.replace('/', '_')}_{user_type}_api_details_{timestamp}"
                basic_crawler.save_to_excel(processed_users, f"{filename}.xlsx")
                basic_crawler.save_to_csv(processed_users, f"{filename}.csv")
            
            print(f"\n✅ 阶段1 Plus 完成！获取了 {len(processed_users)} 个用户的详细API信息")
            return True
            
        except Exception as e:
            print(f"❌ 阶段1 Plus 执行失败: {e}")
            return False
    def stage_2_page_info(self, repo_name: str, user_type: str, 
                         usernames: List[str] = None, batch_size: int = 50) -> bool:
        """阶段2：获取主页详细信息"""
        print("\n🚀 阶段2：获取用户主页详细信息")
        print("=" * 50)
        
        try:
            page_crawler = self.manager.get_page_crawler()
            
            # 确定要处理的用户列表
            if usernames:
                print(f"📝 使用提供的用户名列表 ({len(usernames)} 个用户)")
                target_usernames = usernames
            else:
                # 从数据库获取没有主页信息的用户
                users_without_page = page_crawler.get_users_without_page_info(repo_name, user_type)
                if not users_without_page:
                    print("✅ 所有用户都已有主页信息")
                    return True
                
                target_usernames = [user['username'] for user in users_without_page]
                print(f"📊 从数据库找到 {len(target_usernames)} 个需要补充主页信息的用户")
            
            # 批量处理
            if len(target_usernames) > batch_size:
                print(f"📦 用户数量较多，将分 {batch_size} 个一批进行处理")
                
                batch_choice = input(f"继续处理全部 {len(target_usernames)} 个用户？(y/N): ").strip().lower()
                if batch_choice not in ['y', 'yes']:
                    print("❌ 用户取消操作")
                    return False
            
            # 处理主页信息
            processed_users = page_crawler.process_page_info(target_usernames, repo_name, user_type)
            
            # 保存到文件
            if processed_users:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{repo_name.replace('/', '_')}_{user_type}_detailed_{timestamp}"
                page_crawler.save_to_excel(processed_users, f"{filename}.xlsx")
                page_crawler.save_to_csv(processed_users, f"{filename}.csv")
            
            print(f"\n✅ 阶段2完成！获取了 {len(processed_users)} 个用户的主页详细信息")
            return True
            
        except Exception as e:
            print(f"❌ 阶段2执行失败: {e}")
            return False
    
    def stage_3_twitter_info(self, repo_name: str, user_type: str) -> bool:
        """阶段3：获取Twitter信息"""
        print("\n🚀 阶段3：获取Twitter粉丝数信息")
        print("=" * 50)
        
        try:
            twitter_crawler = self.manager.get_twitter_crawler()
            
            # 从数据库获取有Twitter链接的用户
            users_with_twitter = twitter_crawler.get_users_with_twitter_links(repo_name, user_type)
            if not users_with_twitter:
                print("❌ 没有找到有Twitter链接的用户")
                print("💡 请先运行阶段2获取用户主页信息")
                return False
            
            print(f"📊 找到 {len(users_with_twitter)} 个有Twitter链接的用户")
            
            # Twitter初始化确认
            if not config.TWITTER_ENABLE:
                print("⚠️ Twitter功能已禁用")
                enable_choice = input("是否启用Twitter功能？(y/N): ").strip().lower()
                if enable_choice not in ['y', 'yes']:
                    print("❌ 跳过Twitter信息获取")
                    return False
                # 临时启用
                config.TWITTER_ENABLE = True
                twitter_crawler.twitter_enabled = True
            
            print("🐦 即将启动Twitter爬虫，可能需要在浏览器中登录...")
            start_choice = input("确认开始？(y/N): ").strip().lower()
            if start_choice not in ['y', 'yes']:
                print("❌ 用户取消操作")
                return False
            
            # 处理Twitter信息
            processed_users = twitter_crawler.process_twitter_info(users_with_twitter)
            
            # 保存到文件
            if processed_users:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{repo_name.replace('/', '_')}_{user_type}_twitter_{timestamp}"
                twitter_crawler.save_to_excel(processed_users, f"{filename}.xlsx")
                twitter_crawler.save_to_csv(processed_users, f"{filename}.csv")
            
            print(f"\n✅ 阶段3完成！获取了 {len(processed_users)} 个用户的Twitter粉丝数信息")
            return True
            
        except Exception as e:
            print(f"❌ 阶段3执行失败: {e}")
            return False
    
    def run_interactive(self):
        """交互式运行"""
        print("🚀 GitHub 模块化爬虫系统")
        print("=" * 60)
        print("支持分阶段执行：")
        print("  阶段1: 基础信息 (GitHub API数据)")
        print("  阶段2: 主页信息 (社交媒体链接、详细信息)")
        print("  阶段3: Twitter信息 (粉丝数等)")
        print()
        
        # 1. 获取仓库信息
        while True:
            repo_input = input("请输入GitHub仓库地址或名称: ").strip()
            if not repo_input:
                print("❌ 仓库地址不能为空")
                continue
            
            # 提取仓库名称
            basic_crawler = self.manager.get_basic_crawler()
            repo_name = basic_crawler.extract_repo_from_url(repo_input)
            if not repo_name:
                print("❌ 无效的仓库地址格式")
                print("💡 支持格式：")
                print("   - https://github.com/microsoft/vscode")
                print("   - microsoft/vscode")
                continue
            
            # 验证仓库存在性
            exists, repo_info = basic_crawler.check_repo_exists(repo_name)
            if not exists:
                print(f"❌ 仓库 {repo_name} 不存在或无法访问")
                continue
            
            print(f"\n✅ 仓库验证成功: {repo_info['full_name']}")
            break
        
        # 2. 选择用户类型
        print("\n请选择用户类型:")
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
        
        # 3. 显示项目状态
        self.show_project_status(repo_name, user_type)
        
        # 4. 主循环
        while True:
            print(f"\n🎯 当前项目: {repo_name} - {user_type_name}")
            print("\n请选择要执行的操作:")
            print("1. 阶段1: 获取基础信息 (从GitHub API)")
            print("2. 阶段2: 获取主页信息 (基于已有用户)")
            print("3. 阶段3: 获取Twitter信息 (基于已有主页信息)")
            print("4. 显示项目状态")
            print("5. 导出数据库数据")
            print("6. 切换项目")
            print("0. 退出")
            
            choice = input("请输入选择 (0-6): ").strip()
            
            if choice == '1':
                # 阶段1：基础信息
                max_pages = 10
                pages_input = input(f"请输入最大爬取页数 (默认{max_pages}页): ").strip()
                if pages_input.isdigit():
                    max_pages = int(pages_input)
                
                self.stage_1_basic_info(repo_name, user_type, max_pages)
                
            elif choice == '2':
                # 阶段2：主页信息
                print("\n选择处理模式:")
                print("1. 处理所有缺少主页信息的用户")
                print("2. 手动指定用户名列表")
                
                mode_choice = input("请选择 (1/2): ").strip()
                
                if mode_choice == '1':
                    self.stage_2_page_info(repo_name, user_type)
                elif mode_choice == '2':
                    usernames_input = input("请输入用户名列表 (用逗号分隔): ").strip()
                    if usernames_input:
                        usernames = [name.strip() for name in usernames_input.split(',') if name.strip()]
                        self.stage_2_page_info(repo_name, user_type, usernames)
                    else:
                        print("❌ 用户名列表不能为空")
                else:
                    print("❌ 无效选择")
                
            elif choice == '3':
                # 阶段3：Twitter信息
                self.stage_3_twitter_info(repo_name, user_type)
                
            elif choice == '4':
                # 显示状态
                self.show_project_status(repo_name, user_type)
                
            elif choice == '5':
                # 导出数据
                if self.db_manager:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    export_filename = f"./data/output/{repo_name.replace('/', '_')}_{user_type}_export_{timestamp}.csv"
                    if self.db_manager.export_to_csv(export_filename, repo_name, user_type):
                        print(f"✅ 数据已导出到: {export_filename}")
                    else:
                        print("❌ 导出失败")
                else:
                    print("❌ 数据库未连接")
                
            elif choice == '6':
                # 切换项目
                break
                
            elif choice == '0':
                # 退出
                print("👋 再见！")
                return
                
            else:
                print("❌ 无效选择，请重试")
    
    def close(self):
        """关闭资源"""
        try:
            self.manager.close_all()
            if self.db_manager:
                self.db_manager.close()
        except Exception as e:
            print(f"⚠️ 关闭资源时出错: {e}")


def main():
    """主函数"""
    try:
        runner = ModularCrawlerRunner()
        runner.run_interactive()
    except KeyboardInterrupt:
        print("\n❌ 用户中断操作")
    except Exception as e:
        print(f"❌ 程序运行出错: {e}")
    finally:
        if 'runner' in locals():
            runner.close()


if __name__ == "__main__":
    main() 