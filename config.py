# -*- coding: utf-8 -*-

"""
GitHub 爬虫配置文件
"""

# GitHub API 配置
GITHUB_TOKEN = "ghp_XXXXXXXXXXXXXXXXXXXXXXXXXXX"
GITHUB_API_BASE_URL = "https://api.github.com"

# 搜索配置
MIN_STARS = 1000  # 最小 star 数量
MAX_PAGES = 10    # 最大搜索页数 (GitHub API 限制最多 1000 个结果)
PER_PAGE = 100    # 每页结果数量 (最大 100)

# 速率限制配置
RATE_LIMIT_THRESHOLD = 10  # 当剩余请求数少于此值时等待
REQUEST_DELAY = 1          # 请求间隔 (秒)
USER_REQUEST_DELAY = 0.5   # 获取用户信息的请求间隔 (秒)

# 输出配置
SAVE_FORMAT = 'csv'  # 保存格式: 'csv', 'json', 'both'
OUTPUT_DIR = './data/output/'  # 输出目录
CSV_ENCODING = 'utf-8-sig'  # CSV 文件编码 (避免中文乱码)

# HTTP 配置
REQUEST_TIMEOUT = 30  # 请求超时时间 (秒)
MAX_RETRIES = 3       # 最大重试次数

# 用户代理
USER_AGENT = 'GitHub-Crawler'

# 需要获取的用户信息字段
USER_FIELDS = [
    'login',         # 用户名
    'name',          # 显示名称
    'email',         # 邮箱
    'company',       # 公司
    'location',      # 位置
    'blog',          # 博客
    'bio',           # 简介
    'public_repos',  # 公开仓库数
    'followers',     # 关注者数
    'following',     # 关注数
    'created_at',    # 创建时间
    'updated_at',    # 最后更新
    'avatar_url',    # 头像URL
    'html_url'       # 个人主页
]

# 需要获取的仓库信息字段
REPO_FIELDS = [
    'name',              # 仓库名称
    'full_name',         # 仓库全名
    'description',       # 仓库描述
    'stargazers_count',  # star数
    'forks_count',       # fork数
    'language',          # 主要语言
    'html_url',          # 仓库URL
    'created_at',        # 创建时间
    'updated_at'         # 更新时间
]

# 数据库配置
DATABASE_CONFIG = {
    'type': 'sqlite',  # 数据库类型: 'sqlite', 'mysql'
    'sqlite': {
        'path': './data/github_crawler.db'  # SQLite数据库文件路径
    },
    'mysql': {
        'host': 'localhost',
        'port': 3306,
        'username': 'root',
        'password': '',
        'database': 'github_crawler'
    }
}

# 实时插入配置
REALTIME_INSERT = True      # 是否启用实时插入数据库
BATCH_SIZE = 50            # 批量插入大小
AUTO_CREATE_TABLES = True  # 是否自动创建数据库表

# Twitter 配置
TWITTER_ENABLE = True       # 是否启用Twitter粉丝数爬取
TWITTER_HEADLESS = False    # Twitter浏览器是否无头模式运行（首次使用需要设为False进行登录）
TWITTER_DELAY = 3.0         # Twitter爬取延迟（秒）
TWITTER_TIMEOUT = 30        # Twitter页面加载超时时间（秒）
TWITTER_BATCH_SIZE = 10     # Twitter批量处理大小（避免一次性处理太多用户） 