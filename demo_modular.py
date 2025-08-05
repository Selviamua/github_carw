#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GitHub 模块化爬虫演示脚本
展示如何分阶段使用爬虫功能
"""

from modular_crawler import ModularCrawlerManager
from database_manager import DatabaseManager


def demo_stage_1_basic_info():
    """演示阶段1：获取基础信息"""
    print("=" * 60)
    print("演示阶段1：获取基础信息")
    print("=" * 60)
    
    # 初始化管理器
    manager = ModularCrawlerManager(enable_realtime_insert=True)
    basic_crawler = manager.get_basic_crawler()
    
    try:
        # 示例仓库
        repo_name = "microsoft/vscode"  # 可以改为其他仓库
        user_type = "stargazers"
        max_pages = 1  # 演示用，只获取1页
        
        print(f"目标仓库: {repo_name}")
        print(f"用户类型: {user_type}")
        print(f"页数限制: {max_pages}")
        
        # 验证仓库
        exists, repo_info = basic_crawler.check_repo_exists(repo_name)
        if not exists:
            print(f"❌ 仓库 {repo_name} 不存在")
            return
        
        print(f"✅ 仓库验证成功: {repo_info['full_name']}")
        
        # 获取用户列表
        users = basic_crawler.get_repo_users(repo_name, user_type, max_pages)
        if not users:
            print("❌ 未获取到用户数据")
            return
        
        # 处理基础信息
        processed_users = basic_crawler.process_basic_info(users, repo_name, user_type)
        
        print(f"✅ 阶段1完成！获取了 {len(processed_users)} 个用户的基础信息")
        
        # 显示前3个用户的示例
        if processed_users:
            print("\n📋 示例用户数据:")
            for i, user in enumerate(processed_users[:3]):
                print(f"  {i+1}. {user['username']} - {user['profile_type']}")
        
    except Exception as e:
        print(f"❌ 阶段1演示失败: {e}")
    finally:
        manager.close_all()


def demo_stage_2_page_info():
    """演示阶段2：获取主页信息"""
    print("=" * 60)
    print("演示阶段2：获取主页信息")
    print("=" * 60)
    
    # 初始化管理器
    manager = ModularCrawlerManager(enable_realtime_insert=True)
    page_crawler = manager.get_page_crawler()
    
    try:
        repo_name = "microsoft/vscode"
        user_type = "stargazers"
        
        # 从数据库获取需要补充主页信息的用户
        users_without_page = page_crawler.get_users_without_page_info(repo_name, user_type)
        
        if not users_without_page:
            print("✅ 所有用户都已有主页信息，或者没有基础数据")
            print("💡 请先运行阶段1获取基础信息")
            return
        
        print(f"📊 找到 {len(users_without_page)} 个需要补充主页信息的用户")
        
        # 为演示目的，只处理前3个用户
        demo_usernames = [user['username'] for user in users_without_page[:3]]
        
        if not demo_usernames:
            print("❌ 没有可处理的用户")
            return
        
        print(f"🎯 演示处理用户: {', '.join(demo_usernames)}")
        
        # 处理主页信息
        processed_users = page_crawler.process_page_info(demo_usernames, repo_name, user_type)
        
        print(f"✅ 阶段2完成！获取了 {len(processed_users)} 个用户的主页详细信息")
        
        # 显示获取到的社交媒体信息
        if processed_users:
            print("\n📋 获取到的社交媒体信息:")
            for user in processed_users:
                social_info = []
                if user.get('email'):
                    social_info.append(f"Email: {user['email']}")
                if user.get('twitter'):
                    social_info.append(f"Twitter: {user['twitter']}")
                if user.get('linkedin'):
                    social_info.append(f"LinkedIn: {user['linkedin']}")
                
                if social_info:
                    print(f"  {user['username']}: {', '.join(social_info)}")
                else:
                    print(f"  {user['username']}: 无社交媒体信息")
    
    except Exception as e:
        print(f"❌ 阶段2演示失败: {e}")
    finally:
        manager.close_all()


def demo_stage_3_twitter_info():
    """演示阶段3：获取Twitter信息"""
    print("=" * 60)
    print("演示阶段3：获取Twitter信息")
    print("=" * 60)
    
    # 初始化管理器
    manager = ModularCrawlerManager(enable_realtime_insert=True)
    twitter_crawler = manager.get_twitter_crawler()
    
    try:
        repo_name = "microsoft/vscode"
        user_type = "stargazers"
        
        # 从数据库获取有Twitter链接的用户
        users_with_twitter = twitter_crawler.get_users_with_twitter_links(repo_name, user_type)
        
        if not users_with_twitter:
            print("❌ 没有找到有Twitter链接的用户")
            print("💡 请先运行阶段2获取用户主页信息")
            return
        
        print(f"📊 找到 {len(users_with_twitter)} 个有Twitter链接的用户")
        
        # 提示Twitter功能需要登录
        print("🐦 注意：Twitter功能需要登录，可能会弹出浏览器")
        print("💡 如果不希望获取Twitter信息，可以跳过此演示")
        
        choice = input("是否继续Twitter信息获取演示？(y/N): ").strip().lower()
        if choice not in ['y', 'yes']:
            print("⏭️ 跳过Twitter演示")
            return
        
        # 为演示目的，只处理前2个用户
        demo_users = users_with_twitter[:2]
        
        print(f"🎯 演示处理 {len(demo_users)} 个有Twitter链接的用户")
        
        # 处理Twitter信息
        processed_users = twitter_crawler.process_twitter_info(demo_users)
        
        print(f"✅ 阶段3完成！获取了 {len(processed_users)} 个用户的Twitter信息")
        
        # 显示Twitter粉丝数信息
        if processed_users:
            print("\n📋 Twitter粉丝数信息:")
            for user in processed_users:
                twitter_name = user.get('twitter', 'N/A')
                followers = user.get('twitter_followers', 0)
                print(f"  {user['username']} (@{twitter_name}): {followers:,} 粉丝")
    
    except Exception as e:
        print(f"❌ 阶段3演示失败: {e}")
    finally:
        manager.close_all()


def demo_database_status():
    """演示数据库状态查询"""
    print("=" * 60)
    print("演示数据库状态查询")
    print("=" * 60)
    
    try:
        db_manager = DatabaseManager()
        
        repo_name = "microsoft/vscode"
        user_type = "stargazers"
        
        # 获取状态统计
        stats = db_manager.get_users_count_by_status(repo_name, user_type)
        
        print(f"📊 项目状态统计 - {repo_name} ({user_type})")
        print("-" * 40)
        print(f"总用户数:        {stats['total']:,}")
        print(f"仅基础信息:      {stats['basic_only']:,}")
        print(f"已有主页信息:    {stats['has_page_info']:,}")
        print(f"已有Twitter信息: {stats['has_twitter_info']:,}")
        
        if stats['total'] > 0:
            page_rate = stats['has_page_info'] / stats['total'] * 100
            twitter_rate = stats['has_twitter_info'] / stats['total'] * 100
            print(f"\n完成度统计:")
            print(f"主页信息完成度:  {page_rate:.1f}%")
            print(f"Twitter信息完成度: {twitter_rate:.1f}%")
        
        db_manager.close()
        
    except Exception as e:
        print(f"❌ 状态查询失败: {e}")


def main():
    """主演示函数"""
    print("🚀 GitHub 模块化爬虫系统演示")
    print("=" * 60)
    print("本演示将展示如何分阶段使用爬虫功能")
    print()
    
    while True:
        print("\n请选择要演示的功能:")
        print("1. 阶段1演示 - 获取基础信息")
        print("2. 阶段2演示 - 获取主页信息") 
        print("3. 阶段3演示 - 获取Twitter信息")
        print("4. 数据库状态查询")
        print("5. 完整流程演示")
        print("0. 退出")
        
        choice = input("\n请输入选择 (0-5): ").strip()
        
        if choice == '1':
            demo_stage_1_basic_info()
        elif choice == '2':
            demo_stage_2_page_info()
        elif choice == '3':
            demo_stage_3_twitter_info()
        elif choice == '4':
            demo_database_status()
        elif choice == '5':
            print("\n🔄 开始完整流程演示...")
            demo_stage_1_basic_info()
            input("\n按回车键继续下一阶段...")
            demo_stage_2_page_info()
            input("\n按回车键继续下一阶段...")
            demo_stage_3_twitter_info()
            demo_database_status()
            print("\n🎉 完整流程演示结束！")
        elif choice == '0':
            print("👋 演示结束，再见！")
            break
        else:
            print("❌ 无效选择，请重试")


if __name__ == "__main__":
    main() 