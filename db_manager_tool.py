#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据库管理工具
提供数据库查看、导出、清理等功能
"""

from database_manager import DatabaseManager
from datetime import datetime
import os


class DatabaseManagerTool:
    """数据库管理工具类"""
    
    def __init__(self):
        self.db_manager = None
        self._connect_database()
    
    def _connect_database(self):
        """连接数据库"""
        try:
            self.db_manager = DatabaseManager()
            print("✅ 数据库连接成功")
        except Exception as e:
            print(f"❌ 数据库连接失败: {e}")
            return False
        return True
    
    def show_statistics(self):
        """显示数据库统计信息"""
        if not self.db_manager:
            print("❌ 数据库未连接")
            return
        
        try:
            print("\n📊 数据库统计信息")
            print("=" * 50)
            
            # 总用户数
            total_users = self.db_manager.get_user_count()
            print(f"📝 总用户数: {total_users:,}")
            
            if total_users == 0:
                print("📭 数据库为空")
                return
            
            # 按仓库统计
            print(f"\n📋 按仓库统计:")
            # 这里需要扩展DatabaseManager来支持更复杂的查询
            self._show_repo_statistics()
            
            # 按用户类型统计
            print(f"\n👥 按用户类型统计:")
            stars_count = self.db_manager.get_user_count(user_type='stargazers')
            forks_count = self.db_manager.get_user_count(user_type='forks')
            print(f"   ⭐ Star用户: {stars_count:,}")
            print(f"   🍴 Fork用户: {forks_count:,}")
            
        except Exception as e:
            print(f"❌ 获取统计信息失败: {e}")
    
    def _show_repo_statistics(self):
        """显示仓库统计信息"""
        try:
            # 这是一个简化版本，实际应该从数据库查询
            print("   (详细仓库统计需要扩展功能)")
        except Exception as e:
            print(f"❌ 获取仓库统计失败: {e}")
    
    def export_data(self):
        """导出数据"""
        if not self.db_manager:
            print("❌ 数据库未连接")
            return
        
        print("\n📤 数据导出")
        print("=" * 30)
        print("1. 导出所有数据")
        print("2. 按仓库导出")
        print("3. 按用户类型导出")
        
        choice = input("请选择导出方式 (1/2/3): ").strip()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        try:
            if choice == '1':
                # 导出所有数据
                output_file = f"./data/output/all_users_{timestamp}.csv"
                if self.db_manager.export_to_csv(output_file):
                    print(f"✅ 所有数据已导出到: {output_file}")
            
            elif choice == '2':
                # 按仓库导出
                repo_name = input("请输入仓库名称 (格式: owner/repo): ").strip()
                if repo_name:
                    output_file = f"./data/output/{repo_name.replace('/', '_')}_{timestamp}.csv"
                    if self.db_manager.export_to_csv(output_file, repo_name=repo_name):
                        print(f"✅ 仓库 {repo_name} 的数据已导出")
            
            elif choice == '3':
                # 按用户类型导出
                print("请选择用户类型:")
                print("1. Star用户")
                print("2. Fork用户")
                type_choice = input("请选择 (1/2): ").strip()
                
                user_type = 'stargazers' if type_choice == '1' else 'forks'
                output_file = f"./data/output/{user_type}_{timestamp}.csv"
                if self.db_manager.export_to_csv(output_file, user_type=user_type):
                    print(f"✅ {user_type} 用户数据已导出")
            
            else:
                print("❌ 无效选择")
                
        except Exception as e:
            print(f"❌ 导出失败: {e}")
    
    def cleanup_data(self):
        """清理数据"""
        if not self.db_manager:
            print("❌ 数据库未连接")
            return
        
        print("\n🧹 数据清理")
        print("=" * 30)
        print("⚠️  警告：删除操作不可恢复！")
        print("1. 清理指定仓库的数据")
        print("2. 清理指定用户类型的数据")
        print("3. 清空整个数据库")
        
        choice = input("请选择清理方式 (1/2/3): ").strip()
        
        # 二次确认
        confirm = input("⚠️  确认要执行删除操作吗？(yes/NO): ").strip().lower()
        if confirm != 'yes':
            print("❌ 操作已取消")
            return
        
        try:
            if choice == '1':
                repo_name = input("请输入要清理的仓库名称 (格式: owner/repo): ").strip()
                if repo_name:
                    # 这里需要实现删除指定仓库数据的功能
                    print(f"🚧 清理仓库 {repo_name} 的功能正在开发中")
            
            elif choice == '2':
                print("请选择要清理的用户类型:")
                print("1. Star用户")
                print("2. Fork用户")
                type_choice = input("请选择 (1/2): ").strip()
                user_type = 'stargazers' if type_choice == '1' else 'forks'
                print(f"🚧 清理 {user_type} 用户的功能正在开发中")
            
            elif choice == '3':
                print("🚧 清空整个数据库的功能正在开发中")
            
            else:
                print("❌ 无效选择")
                
        except Exception as e:
            print(f"❌ 清理失败: {e}")
    
    def view_recent_data(self):
        """查看最近的数据"""
        if not self.db_manager:
            print("❌ 数据库未连接")
            return
        
        print("\n👀 查看最近数据")
        print("=" * 30)
        print("🚧 此功能正在开发中，将显示最近爬取的数据")
    
    def run(self):
        """运行数据库管理工具"""
        if not self.db_manager:
            return
        
        while True:
            print("\n🗄️  GitHub爬虫数据库管理工具")
            print("=" * 40)
            print("1. 📊 显示统计信息")
            print("2. 📤 导出数据")
            print("3. 👀 查看最近数据")
            print("4. 🧹 清理数据")
            print("5. ❌ 退出")
            
            choice = input("\n请选择操作 (1/2/3/4/5): ").strip()
            
            if choice == '1':
                self.show_statistics()
            elif choice == '2':
                self.export_data()
            elif choice == '3':
                self.view_recent_data()
            elif choice == '4':
                self.cleanup_data()
            elif choice == '5':
                print("👋 再见！")
                break
            else:
                print("❌ 无效选择，请重新输入")
    
    def close(self):
        """关闭数据库连接"""
        if self.db_manager:
            self.db_manager.close()


def main():
    """主函数"""
    tool = DatabaseManagerTool()
    try:
        tool.run()
    except KeyboardInterrupt:
        print("\n\n👋 用户中断，再见！")
    except Exception as e:
        print(f"\n❌ 程序出错: {e}")
    finally:
        tool.close()


if __name__ == "__main__":
    main() 