#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据库管理模块
支持SQLite和MySQL数据库的实时数据插入
"""

import sqlite3
import os
from typing import List, Dict, Optional, Any
from datetime import datetime
import json
import config

try:
    from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.dialects.mysql import LONGTEXT
    from sqlalchemy.exc import SQLAlchemyError
    HAS_SQLALCHEMY = True
except ImportError:
    HAS_SQLALCHEMY = False
    print("⚠️ SQLAlchemy未安装，将使用SQLite原生连接")

Base = declarative_base() if HAS_SQLALCHEMY else None


class RepoUser(Base if HAS_SQLALCHEMY else object):
    """仓库用户数据模型"""
    if HAS_SQLALCHEMY:
        __tablename__ = 'repo_users'
        
        id = Column(Integer, primary_key=True, autoincrement=True)
        repo_name = Column(String(255), nullable=False, index=True)
        user_type = Column(String(50), nullable=False)  # 'stargazers' or 'forks'
        username = Column(String(255), nullable=False, index=True)
        display_name = Column(String(255))
        bio = Column(Text)
        company = Column(String(255))
        location = Column(String(255))
        email = Column(String(255))
        website = Column(String(500))
        github_followers = Column(Integer, default=0)
        github_following = Column(Integer, default=0)
        public_repos = Column(Integer, default=0)
        twitter = Column(String(255))
        twitter_followers = Column(Integer, default=0)
        linkedin = Column(String(255))
        bluesky = Column(String(255))
        instagram = Column(String(255))
        avatar_url = Column(String(500))
        github_url = Column(String(500))
        profile_type = Column(String(50))
        created_at = Column(DateTime)
        updated_at = Column(DateTime)
        crawled_at = Column(DateTime, default=datetime.now)
        has_detailed_info = Column(Boolean, default=False)
        has_page_info = Column(Boolean, default=False)
        has_twitter_info = Column(Boolean, default=False)


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_config: Dict = None):
        """
        初始化数据库管理器
        
        Args:
            db_config: 数据库配置，如果为None则使用config中的配置
        """
        self.config = db_config or config.DATABASE_CONFIG
        self.db_type = self.config['type']
        self.engine = None
        self.session = None
        self.connection = None  # 用于SQLite原生连接
        
        self._connect()
        if config.AUTO_CREATE_TABLES:
            self._create_tables()
    
    def _connect(self):
        """连接数据库"""
        try:
            if self.db_type == 'sqlite':
                self._connect_sqlite()
            elif self.db_type == 'mysql':
                self._connect_mysql()
            else:
                raise ValueError(f"不支持的数据库类型: {self.db_type}")
        except Exception as e:
            print(f"❌ 数据库连接失败: {e}")
            raise
    
    def _connect_sqlite(self):
        """连接SQLite数据库"""
        db_path = self.config['sqlite']['path']
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        if HAS_SQLALCHEMY:
            # 使用SQLAlchemy
            self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
            Session = sessionmaker(bind=self.engine)
            self.session = Session()
            print(f"✅ SQLite数据库连接成功 (SQLAlchemy): {db_path}")
        else:
            # 使用原生sqlite3
            self.connection = sqlite3.connect(db_path)
            self.connection.row_factory = sqlite3.Row  # 支持字典式访问
            print(f"✅ SQLite数据库连接成功 (原生): {db_path}")
    
    def _connect_mysql(self):
        """连接MySQL数据库"""
        if not HAS_SQLALCHEMY:
            raise ImportError("MySQL连接需要安装SQLAlchemy和PyMySQL")
        
        mysql_config = self.config['mysql']
        connection_string = (
            f"mysql+pymysql://{mysql_config['username']}:{mysql_config['password']}"
            f"@{mysql_config['host']}:{mysql_config['port']}/{mysql_config['database']}"
            f"?charset=utf8mb4"
        )
        
        self.engine = create_engine(connection_string, echo=False)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
        print(f"✅ MySQL数据库连接成功: {mysql_config['host']}:{mysql_config['port']}")
    
    def _create_tables(self):
        """创建数据库表"""
        try:
            if HAS_SQLALCHEMY and self.engine:
                # 使用SQLAlchemy创建表
                Base.metadata.create_all(self.engine)
                print("✅ 数据库表创建/验证完成 (SQLAlchemy)")
            elif self.connection:
                # 使用原生SQLite创建表
                self._create_sqlite_tables()
                print("✅ SQLite表创建/验证完成 (原生)")
        except Exception as e:
            print(f"⚠️ 创建数据库表时出错: {e}")
    
    def _create_sqlite_tables(self):
        """使用原生SQLite创建表"""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS repo_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_name TEXT NOT NULL,
            user_type TEXT NOT NULL,
            username TEXT NOT NULL,
            display_name TEXT,
            bio TEXT,
            company TEXT,
            location TEXT,
            email TEXT,
            website TEXT,
            github_followers INTEGER DEFAULT 0,
            github_following INTEGER DEFAULT 0,
            public_repos INTEGER DEFAULT 0,
            twitter TEXT,
            twitter_followers INTEGER DEFAULT 0,
            linkedin TEXT,
            bluesky TEXT,
            instagram TEXT,
            avatar_url TEXT,
            github_url TEXT,
            profile_type TEXT,
            created_at TEXT,
            updated_at TEXT,
            crawled_at TEXT DEFAULT CURRENT_TIMESTAMP,
            has_detailed_info BOOLEAN DEFAULT 0,
            has_page_info BOOLEAN DEFAULT 0,
            has_twitter_info BOOLEAN DEFAULT 0
        )
        """
        
        # 创建索引
        index_sqls = [
            "CREATE INDEX IF NOT EXISTS idx_repo_name ON repo_users(repo_name)",
            "CREATE INDEX IF NOT EXISTS idx_username ON repo_users(username)",
            "CREATE INDEX IF NOT EXISTS idx_user_type ON repo_users(user_type)",
            "CREATE INDEX IF NOT EXISTS idx_crawled_at ON repo_users(crawled_at)"
        ]
        
        cursor = self.connection.cursor()
        cursor.execute(create_table_sql)
        
        for index_sql in index_sqls:
            cursor.execute(index_sql)
        
        self.connection.commit()
    
    def _process_datetime_fields(self, data: Dict) -> Dict:
        """处理日期时间字段，将字符串转换为datetime对象"""
        datetime_fields = ['created_at', 'updated_at', 'crawled_at']
        
        for field in datetime_fields:
            if field in data and data[field]:
                try:
                    if isinstance(data[field], str):
                        # 尝试解析ISO格式的日期时间字符串
                        if 'T' in data[field]:
                            # GitHub API格式: 2023-10-15T12:30:45Z
                            data[field] = datetime.fromisoformat(data[field].replace('Z', '+00:00'))
                        else:
                            # 其他格式尝试解析
                            from dateutil.parser import parse
                            data[field] = parse(data[field])
                    elif not isinstance(data[field], datetime):
                        # 如果不是字符串也不是datetime对象，设为None
                        data[field] = None
                except Exception as e:
                    print(f"⚠️ 解析日期时间字段 {field} 失败: {e}")
                    data[field] = None
        
        return data
    
    def _process_datetime_fields_for_sqlite(self, data: Dict) -> Dict:
        """处理SQLite的日期时间字段，将datetime对象或字符串统一为ISO格式字符串"""
        datetime_fields = ['created_at', 'updated_at', 'crawled_at']
        
        for field in datetime_fields:
            if field in data and data[field]:
                try:
                    if isinstance(data[field], datetime):
                        # datetime对象转换为ISO格式字符串
                        data[field] = data[field].isoformat()
                    elif isinstance(data[field], str):
                        # 字符串格式化为标准ISO格式
                        if 'T' in data[field]:
                            # GitHub API格式: 2023-10-15T12:30:45Z -> 2023-10-15T12:30:45
                            data[field] = data[field].replace('Z', '')
                        # 其他字符串格式保持不变
                    else:
                        # 其他类型设为None
                        data[field] = None
                except Exception as e:
                    print(f"⚠️ 处理SQLite日期时间字段 {field} 失败: {e}")
                    data[field] = None
        
        return data
    
    def insert_user_data(self, user_data: Dict) -> bool:
        """
        插入单个用户数据
        
        Args:
            user_data: 用户数据字典
            
        Returns:
            是否插入成功
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                return self._insert_with_sqlalchemy(user_data)
            elif self.connection:
                return self._insert_with_sqlite(user_data)
            else:
                print("❌ 没有可用的数据库连接")
                return False
        except Exception as e:
            print(f"❌ 插入用户数据失败 {user_data.get('username', 'unknown')}: {e}")
            return False
    
    def _insert_with_sqlalchemy(self, user_data: Dict) -> bool:
        """使用SQLAlchemy插入数据"""
        try:
            # 处理日期时间字段
            processed_data = self._process_datetime_fields(user_data.copy())
            
            # 检查用户是否已存在
            existing_user = self.session.query(RepoUser).filter_by(
                repo_name=processed_data.get('repo_name'),
                username=processed_data.get('username'),
                user_type=processed_data.get('user_type')
            ).first()
            
            if existing_user:
                # 更新现有记录
                for key, value in processed_data.items():
                    if hasattr(existing_user, key):
                        setattr(existing_user, key, value)
                existing_user.crawled_at = datetime.now()
            else:
                # 插入新记录
                processed_data['crawled_at'] = datetime.now()
                new_user = RepoUser(**processed_data)
                self.session.add(new_user)
            
            self.session.commit()
            return True
            
        except SQLAlchemyError as e:
            self.session.rollback()
            print(f"SQLAlchemy错误: {e}")
            return False
    
    def _insert_with_sqlite(self, user_data: Dict) -> bool:
        """使用原生SQLite插入数据"""
        try:
            cursor = self.connection.cursor()
            
            # 处理日期时间字段为字符串格式（SQLite原生不需要datetime对象）
            processed_data = self._process_datetime_fields_for_sqlite(user_data.copy())
            
            # 数据验证和清理
            processed_data = self._validate_and_clean_data(processed_data)
            
            # 检查必要字段
            required_fields = ['repo_name', 'username', 'user_type']
            for field in required_fields:
                if not processed_data.get(field):
                    print(f"⚠️ 缺少必要字段 {field}: {processed_data}")
                    return False
            
            # 检查用户是否已存在
            check_sql = """
            SELECT id FROM repo_users 
            WHERE repo_name = ? AND username = ? AND user_type = ?
            """
            cursor.execute(check_sql, (
                processed_data.get('repo_name'),
                processed_data.get('username'),
                processed_data.get('user_type')
            ))
            
            existing_record = cursor.fetchone()
            
            if existing_record:
                # 更新现有记录
                update_fields = []
                update_values = []
                
                for key, value in processed_data.items():
                    if key not in ['repo_name', 'username', 'user_type']:
                        update_fields.append(f"{key} = ?")
                        update_values.append(value)
                
                if update_fields:  # 只有在有需要更新的字段时才执行更新
                    update_fields.append("crawled_at = ?")
                    update_values.append(datetime.now().isoformat())
                    update_values.append(existing_record[0])
                    
                    update_sql = f"""
                    UPDATE repo_users SET {', '.join(update_fields)}
                    WHERE id = ?
                    """
                    cursor.execute(update_sql, update_values)
            else:
                # 插入新记录
                processed_data['crawled_at'] = datetime.now().isoformat()
                
                columns = list(processed_data.keys())
                placeholders = ['?' for _ in columns]
                values = list(processed_data.values())
                
                insert_sql = f"""
                INSERT INTO repo_users ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
                """
                cursor.execute(insert_sql, values)
            
            self.connection.commit()
            return True
            
        except sqlite3.Error as e:
            if self.connection:
                self.connection.rollback()
            print(f"SQLite错误 [{processed_data.get('username', 'unknown')}]: {e}")
            return False
        except Exception as e:
            if self.connection:
                self.connection.rollback()
            print(f"插入数据错误 [{processed_data.get('username', 'unknown')}]: {e}")
            return False
    
    def _validate_and_clean_data(self, data: Dict) -> Dict:
        """验证和清理数据"""
        cleaned_data = {}
        
        # 定义字段类型映射
        string_fields = [
            'repo_name', 'user_type', 'username', 'display_name', 'bio', 'company',
            'location', 'email', 'website', 'twitter', 'linkedin', 'bluesky', 
            'instagram', 'avatar_url', 'github_url', 'profile_type', 'created_at',
            'updated_at', 'crawled_at'
        ]
        
        integer_fields = [
            'github_followers', 'github_following', 'public_repos', 'twitter_followers'
        ]
        
        boolean_fields = ['has_detailed_info']
        
        for key, value in data.items():
            try:
                if key in string_fields:
                    # 字符串字段
                    if value is None:
                        cleaned_data[key] = None
                    else:
                        cleaned_data[key] = str(value)[:1000]  # 限制长度防止过长
                        
                elif key in integer_fields:
                    # 整数字段
                    if value is None or value == '':
                        cleaned_data[key] = None
                    else:
                        try:
                            cleaned_data[key] = int(float(str(value)))  # 支持字符串和浮点数转换
                        except (ValueError, TypeError):
                            cleaned_data[key] = None
                            
                elif key in boolean_fields:
                    # 布尔字段
                    if value is None:
                        cleaned_data[key] = False
                    else:
                        cleaned_data[key] = bool(value)
                        
                else:
                    # 其他字段保持原样，但转换为字符串
                    if value is not None:
                        cleaned_data[key] = str(value)[:1000]
                    else:
                        cleaned_data[key] = None
                        
            except Exception as e:
                print(f"⚠️ 清理字段 {key} 失败: {e}")
                cleaned_data[key] = None
        
        return cleaned_data
    
    def batch_insert_users(self, users_data: List[Dict]) -> int:
        """
        批量插入用户数据
        
        Args:
            users_data: 用户数据列表
            
        Returns:
            成功插入的记录数
        """
        success_count = 0
        failed_users = []
        
        try:
            print(f"🔄 开始批量插入 {len(users_data)} 条用户数据...")
            
            if HAS_SQLALCHEMY and self.session:
                # SQLAlchemy批量插入
                for i, user_data in enumerate(users_data):
                    username = user_data.get('username', f'用户{i+1}')
                    try:
                        if self._insert_with_sqlalchemy(user_data):
                            success_count += 1
                        else:
                            failed_users.append(username)
                    except Exception as e:
                        failed_users.append(f"{username}({e})")
                        print(f"⚠️ 插入用户 {username} 失败: {e}")
                        
            elif self.connection:
                # SQLite批量插入
                for i, user_data in enumerate(users_data):
                    username = user_data.get('username', f'用户{i+1}')
                    try:
                        if self._insert_with_sqlite(user_data):
                            success_count += 1
                        else:
                            failed_users.append(username)
                    except Exception as e:
                        failed_users.append(f"{username}({e})")
                        print(f"⚠️ 插入用户 {username} 失败: {e}")
            
            print(f"✅ 批量插入完成: {success_count}/{len(users_data)} 条记录")
            
            if failed_users and len(failed_users) <= 5:
                print(f"⚠️ 插入失败的用户: {', '.join(failed_users)}")
            elif failed_users:
                print(f"⚠️ 共有 {len(failed_users)} 个用户插入失败，前5个: {', '.join(failed_users[:5])}")
            
            return success_count
            
        except Exception as e:
            print(f"❌ 批量插入过程中出错: {e}")
            print(f"⚠️ 已成功插入 {success_count} 条记录")
            return success_count
    
    def get_user_count(self, repo_name: str = None, user_type: str = None) -> int:
        """
        获取用户数量
        
        Args:
            repo_name: 仓库名称（可选）
            user_type: 用户类型（可选）
            
        Returns:
            用户数量
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                query = self.session.query(RepoUser)
                if repo_name:
                    query = query.filter(RepoUser.repo_name == repo_name)
                if user_type:
                    query = query.filter(RepoUser.user_type == user_type)
                return query.count()
            elif self.connection:
                cursor = self.connection.cursor()
                where_conditions = []
                params = []
                
                if repo_name:
                    where_conditions.append("repo_name = ?")
                    params.append(repo_name)
                if user_type:
                    where_conditions.append("user_type = ?")
                    params.append(user_type)
                
                where_clause = f" WHERE {' AND '.join(where_conditions)}" if where_conditions else ""
                sql = f"SELECT COUNT(*) FROM repo_users{where_clause}"
                
                cursor.execute(sql, params)
                return cursor.fetchone()[0]
        except Exception as e:
            print(f"❌ 获取用户数量失败: {e}")
            return 0
    
    def get_existing_users(self, repo_name: str, user_type: str) -> set:
        """
        获取已存在的用户名列表
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            
        Returns:
            已存在的用户名集合
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                users = self.session.query(RepoUser.username).filter_by(
                    repo_name=repo_name,
                    user_type=user_type
                ).all()
                return {user.username for user in users}
            elif self.connection:
                cursor = self.connection.cursor()
                cursor.execute(
                    "SELECT username FROM repo_users WHERE repo_name = ? AND user_type = ?",
                    (repo_name, user_type)
                )
                return {row[0] for row in cursor.fetchall()}
        except Exception as e:
            print(f"❌ 获取已存在用户失败: {e}")
            return set()
    
    def get_user_count_since_time(self, repo_name: str, user_type: str, since_time: datetime) -> int:
        """
        获取指定时间后的用户数量
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            since_time: 起始时间
            
        Returns:
            用户数量
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                query = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.crawled_at >= since_time
                )
                return query.count()
            elif self.connection:
                cursor = self.connection.cursor()
                sql = """
                SELECT COUNT(*) FROM repo_users 
                WHERE repo_name = ? AND user_type = ? AND crawled_at >= ?
                """
                cursor.execute(sql, (repo_name, user_type, since_time.isoformat()))
                return cursor.fetchone()[0]
        except Exception as e:
            print(f"❌ 获取指定时间后用户数量失败: {e}")
            return 0
    
    def export_to_csv(self, output_file: str, repo_name: str = None, user_type: str = None) -> bool:
        """
        导出数据到CSV文件
        
        Args:
            output_file: 输出文件路径
            repo_name: 仓库名称（可选）
            user_type: 用户类型（可选）
            
        Returns:
            是否导出成功
        """
        try:
            import pandas as pd
            
            if HAS_SQLALCHEMY and self.session:
                query = self.session.query(RepoUser)
                if repo_name:
                    query = query.filter(RepoUser.repo_name == repo_name)
                if user_type:
                    query = query.filter(RepoUser.user_type == user_type)
                
                # 将查询结果转换为DataFrame
                users = query.all()
                data = []
                for user in users:
                    user_dict = {column.name: getattr(user, column.name) for column in user.__table__.columns}
                    data.append(user_dict)
                
                df = pd.DataFrame(data)
            elif self.connection:
                where_conditions = []
                params = []
                
                if repo_name:
                    where_conditions.append("repo_name = ?")
                    params.append(repo_name)
                if user_type:
                    where_conditions.append("user_type = ?")
                    params.append(user_type)
                
                where_clause = f" WHERE {' AND '.join(where_conditions)}" if where_conditions else ""
                sql = f"SELECT * FROM repo_users{where_clause}"
                
                df = pd.read_sql_query(sql, self.connection, params=params)
            
            # 保存到CSV
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"✅ 数据已导出到: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ 导出CSV失败: {e}")
            return False
    
    def export_session_data_to_csv(self, output_file: str, repo_name: str, user_type: str, since_time: datetime) -> bool:
        """
        导出指定时间后的会话数据到CSV文件
        
        Args:
            output_file: 输出文件路径
            repo_name: 仓库名称
            user_type: 用户类型
            since_time: 会话开始时间
            
        Returns:
            是否导出成功
        """
        try:
            import pandas as pd
            
            if HAS_SQLALCHEMY and self.session:
                query = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.crawled_at >= since_time
                ).order_by(RepoUser.crawled_at.desc())
                
                # 将查询结果转换为DataFrame
                users = query.all()
                data = []
                for user in users:
                    user_dict = {column.name: getattr(user, column.name) for column in user.__table__.columns}
                    data.append(user_dict)
                
                df = pd.DataFrame(data)
            elif self.connection:
                sql = """
                SELECT * FROM repo_users 
                WHERE repo_name = ? AND user_type = ? AND crawled_at >= ?
                ORDER BY crawled_at DESC
                """
                df = pd.read_sql_query(sql, self.connection, params=(repo_name, user_type, since_time.isoformat()))
            
            # 保存到CSV
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"✅ 会话数据已导出到: {output_file} (共 {len(df)} 条记录)")
            return True
            
        except Exception as e:
            print(f"❌ 导出会话数据失败: {e}")
            return False
    
    def export_users_to_csv(self, output_file: str, repo_name: str, user_type: str, usernames: List[str]) -> bool:
        """
        导出指定用户列表的数据到CSV文件
        
        Args:
            output_file: 输出文件路径
            repo_name: 仓库名称
            user_type: 用户类型
            usernames: 用户名列表
            
        Returns:
            是否导出成功
        """
        try:
            import pandas as pd
            
            if not usernames:
                print("❌ 用户名列表为空")
                return False
            
            if HAS_SQLALCHEMY and self.session:
                query = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.username.in_(usernames)
                ).order_by(RepoUser.crawled_at.desc())
                
                # 将查询结果转换为DataFrame
                users = query.all()
                data = []
                for user in users:
                    user_dict = {column.name: getattr(user, column.name) for column in user.__table__.columns}
                    data.append(user_dict)
                
                df = pd.DataFrame(data)
            elif self.connection:
                # 构建IN语句的占位符
                placeholders = ','.join(['?' for _ in usernames])
                sql = f"""
                SELECT * FROM repo_users 
                WHERE repo_name = ? AND user_type = ? AND username IN ({placeholders})
                ORDER BY crawled_at DESC
                """
                params = [repo_name, user_type] + usernames
                df = pd.read_sql_query(sql, self.connection, params=params)
            
            # 保存到CSV
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"✅ 指定用户数据已导出到: {output_file} (共 {len(df)} 条记录)")
            return True
            
        except Exception as e:
            print(f"❌ 导出指定用户数据失败: {e}")
            return False
    
    def get_users_without_page_info(self, repo_name: str, user_type: str) -> List[Dict]:
        """
        获取没有主页信息的用户列表
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            
        Returns:
            用户信息列表
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                users = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.has_page_info != True
                ).all()
                
                result = []
                for user in users:
                    user_dict = {column.name: getattr(user, column.name) for column in user.__table__.columns}
                    result.append(user_dict)
                return result
                
            elif self.connection:
                cursor = self.connection.cursor()
                sql = """
                SELECT * FROM repo_users 
                WHERE repo_name = ? AND user_type = ? AND (has_page_info = 0 OR has_page_info IS NULL)
                """
                cursor.execute(sql, (repo_name, user_type))
                
                columns = [description[0] for description in cursor.description]
                result = []
                for row in cursor.fetchall():
                    result.append(dict(zip(columns, row)))
                return result
                
        except Exception as e:
            print(f"❌ 获取无主页信息用户失败: {e}")
            return []
    
    def get_users_with_twitter_links(self, repo_name: str, user_type: str) -> List[Dict]:
        """
        获取有Twitter链接但未获取粉丝数的用户列表
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            
        Returns:
            用户信息列表
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                users = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.twitter != None,
                    RepoUser.twitter != '',
                    RepoUser.has_twitter_info != True
                ).all()
                
                result = []
                for user in users:
                    user_dict = {column.name: getattr(user, column.name) for column in user.__table__.columns}
                    result.append(user_dict)
                return result
                
            elif self.connection:
                cursor = self.connection.cursor()
                sql = """
                SELECT * FROM repo_users 
                WHERE repo_name = ? AND user_type = ? 
                AND twitter IS NOT NULL AND twitter != ''
                AND (has_twitter_info = 0 OR has_twitter_info IS NULL)
                """
                cursor.execute(sql, (repo_name, user_type))
                
                columns = [description[0] for description in cursor.description]
                result = []
                for row in cursor.fetchall():
                    result.append(dict(zip(columns, row)))
                return result
                
        except Exception as e:
            print(f"❌ 获取有Twitter链接用户失败: {e}")
            return []
    
    def get_basic_users_list(self, repo_name: str, user_type: str) -> List[str]:
        """
        获取基础用户名列表
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            
        Returns:
            用户名列表
        """
        try:
            if HAS_SQLALCHEMY and self.session:
                users = self.session.query(RepoUser.username).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type
                ).all()
                return [user.username for user in users]
                
            elif self.connection:
                cursor = self.connection.cursor()
                sql = "SELECT username FROM repo_users WHERE repo_name = ? AND user_type = ?"
                cursor.execute(sql, (repo_name, user_type))
                return [row[0] for row in cursor.fetchall()]
                
        except Exception as e:
            print(f"❌ 获取基础用户名列表失败: {e}")
            return []
    
    def get_users_count_by_status(self, repo_name: str, user_type: str) -> Dict[str, int]:
        """
        获取不同状态的用户数量统计
        
        Args:
            repo_name: 仓库名称
            user_type: 用户类型
            
        Returns:
            状态统计字典
        """
        try:
            stats = {
                'total': 0,
                'has_page_info': 0,
                'has_twitter_info': 0,
                'basic_only': 0
            }
            
            if HAS_SQLALCHEMY and self.session:
                # 总数
                stats['total'] = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type
                ).count()
                
                # 有主页信息
                stats['has_page_info'] = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.has_page_info == True
                ).count()
                
                # 有Twitter信息
                stats['has_twitter_info'] = self.session.query(RepoUser).filter(
                    RepoUser.repo_name == repo_name,
                    RepoUser.user_type == user_type,
                    RepoUser.has_twitter_info == True
                ).count()
                
            elif self.connection:
                cursor = self.connection.cursor()
                
                # 总数
                cursor.execute(
                    "SELECT COUNT(*) FROM repo_users WHERE repo_name = ? AND user_type = ?",
                    (repo_name, user_type)
                )
                stats['total'] = cursor.fetchone()[0]
                
                # 有主页信息
                cursor.execute(
                    "SELECT COUNT(*) FROM repo_users WHERE repo_name = ? AND user_type = ? AND has_page_info = 1",
                    (repo_name, user_type)
                )
                stats['has_page_info'] = cursor.fetchone()[0]
                
                # 有Twitter信息
                cursor.execute(
                    "SELECT COUNT(*) FROM repo_users WHERE repo_name = ? AND user_type = ? AND has_twitter_info = 1",
                    (repo_name, user_type)
                )
                stats['has_twitter_info'] = cursor.fetchone()[0]
            
            # 仅基础信息
            stats['basic_only'] = stats['total'] - stats['has_page_info']
            
            return stats
            
        except Exception as e:
            print(f"❌ 获取用户状态统计失败: {e}")
            return {'total': 0, 'has_page_info': 0, 'has_twitter_info': 0, 'basic_only': 0}

    def close(self):
        """关闭数据库连接"""
        try:
            if self.session:
                self.session.close()
            if self.connection:
                self.connection.close()
            print("✅ 数据库连接已关闭")
        except Exception as e:
            print(f"⚠️ 关闭数据库连接时出错: {e}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close() 