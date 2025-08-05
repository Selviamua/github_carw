#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速运行GitHub仓库用户爬虫
"""

from repo_users_crawler import RepoUsersCrawler


def quick_crawl_stars(repo_url: str, max_pages: int = 5, detailed: bool = True, enable_db: bool = True):
    """
    快速爬取仓库的star用户
    
    Args:
        repo_url: 仓库地址或仓库名称
        max_pages: 最大页数 (默认5页，即500个用户)
        detailed: 是否获取详细信息 (包括邮箱、Twitter等)
        enable_db: 是否启用实时数据库插入
    """
    try:
        crawler = RepoUsersCrawler(enable_realtime_insert=enable_db)
        
        # 验证并提取仓库名称
        is_valid, error_msg, repo_name = crawler.validate_repo_url(repo_url)
        if not is_valid:
            print(f"❌ {error_msg}")
            return
        
        print(f"🚀 快速爬取 {repo_name} 的Star用户")
        print(f"📄 详细信息: {'是' if detailed else '否'}")
        print(f"📑 最大页数: {max_pages}")
        print(f"💾 数据库插入: {'是' if enable_db else '否'}")
        print("=" * 50)
        
        # 检查仓库存在性
        print("🔍 检查仓库...")
        exists, repo_info = crawler.check_repo_exists(repo_name)
        if not exists:
            print(f"❌ 仓库 {repo_name} 不存在或无法访问")
            return
        
        print(f"✅ 仓库: {repo_info['full_name']}")
        print(f"⭐ Stars: {repo_info.get('stargazers_count', 0):,}")
        
        # 获取star用户
        users = crawler.get_repo_users(repo_name, 'stargazers', max_pages)
        if not users:
            print("❌ 未获取到用户数据")
            return
        
        # 处理用户数据
        processed_users = crawler.process_users_with_details(users, detailed, repo_name, 'stargazers')
        if not processed_users:
            print("❌ 处理用户数据失败")
            return
        
        # 保存数据到文件
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{repo_name.replace('/', '_')}_stars_{timestamp}"
        
        crawler.save_to_excel(processed_users, f"{filename}.xlsx")
        crawler.save_to_csv(processed_users, f"{filename}.csv")
        
        # 显示数据库统计（如果启用）
        if enable_db and crawler.db_manager:
            total_count = crawler.db_manager.get_user_count(repo_name, 'stargazers')
            print(f"\n📊 数据库统计: 仓库 {repo_name} 的Star用户总数: {total_count}")
        
        print("🎉 爬取完成！")
        
    except Exception as e:
        print(f"❌ 爬取失败: {e}")
    finally:
        # 确保关闭数据库连接
        if 'crawler' in locals() and crawler.enable_realtime_insert:
            crawler._flush_batch_buffer()
            if crawler.db_manager:
                crawler.db_manager.close()


def main():
    """主函数"""
    print("🚀 GitHub仓库用户爬虫 - 快速模式")
    print("=" * 50)
    
    # 一些热门项目示例
    examples = [
        "https://github.com/microsoft/vscode",
        "https://github.com/facebook/react", 
        "https://github.com/vuejs/vue",
        "https://github.com/tensorflow/tensorflow",
        "https://github.com/torvalds/linux",
        "https://github.com/python/cpython"
    ]
    
    print("💡 示例仓库地址:")
    for i, example in enumerate(examples, 1):
        print(f"   {i}. {example}")
    
    print("\n请选择运行模式:")
    print("1. 交互式模式 (完整功能，可详细配置)")
    print("2. 快速模式 (爬取Star用户，包含详细信息 + 数据库)")
    print("3. 快速模式 (爬取Star用户，仅基础信息 + 数据库)")
    print("4. 快速模式 (爬取Star用户，包含详细信息，仅文件)")
    print("5. 快速模式 (爬取Star用户，仅基础信息，仅文件)")
    
    choice = input("请输入选择 (1/2/3/4/5): ").strip()
    
    if choice == '1':
        # 交互式模式
        crawler = RepoUsersCrawler()
        crawler.run_interactive()
    
    elif choice in ['2', '3', '4', '5']:
        # 快速模式
        repo_url = input("请输入仓库地址: ").strip()
        
        if not repo_url:
            print("❌ 仓库地址不能为空")
            print("💡 支持格式：")
            print("   - https://github.com/microsoft/vscode")
            print("   - github.com/facebook/react")
            print("   - microsoft/vscode")
            return
        
        pages_input = input("请输入最大页数 (默认5页): ").strip()
        max_pages = 5
        if pages_input.isdigit():
            max_pages = int(pages_input)
        
        # 根据选择确定参数
        if choice == '2':  # 详细信息 + 数据库
            detailed, enable_db = True, True
        elif choice == '3':  # 基础信息 + 数据库
            detailed, enable_db = False, True
        elif choice == '4':  # 详细信息，仅文件
            detailed, enable_db = True, False
        elif choice == '5':  # 基础信息，仅文件
            detailed, enable_db = False, False
        
        quick_crawl_stars(repo_url, max_pages, detailed, enable_db)
    
    else:
        print("❌ 无效选择")


if __name__ == "__main__":
    main() 