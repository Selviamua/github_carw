# GitHub 仓库用户爬虫

一个功能强大的GitHub仓库用户信息爬虫工具，支持实时数据库插入、断点续传和中断恢复功能。

## 🌟 主要特性

- ✅ **多种输入格式**：支持完整URL、简化地址、仓库名称等多种格式
- ✅ **用户类型选择**：支持爬取Star用户或Fork用户
- ✅ **详细信息获取**：获取用户邮箱、Twitter、LinkedIn等社交媒体信息
- ✅ **Twitter粉丝数爬取**：🆕 自动获取用户Twitter账号的粉丝数量
- ✅ **实时数据库插入**：边爬取边存储，支持SQLite和MySQL
- ✅ **智能去重**：自动检测已存在用户，避免重复爬取
- ✅ **断点续传**：重新运行时跳过已爬取用户
- ✅ **中断恢复**：程序中断时自动导出本次会话的最新数据
- ✅ **多种导出格式**：支持Excel(.xlsx)和CSV(.csv)格式
- ✅ **批量优化**：批量插入提高性能

## 📁 项目结构

```
github_crawler/
├── repo_users_crawler.py      # 主要爬虫脚本 (41KB)
├── database_manager.py        # 数据库管理模块 (26KB)
├── twitter_follower_crawler.py # Twitter粉丝数爬虫模块 (16KB) 🆕
├── config.py                  # 配置文件 (2.7KB)
├── requirements.txt           # 依赖文件
├── run_repo_crawler.py        # 快速运行脚本 (5.4KB)
├── db_manager_tool.py         # 数据库管理工具 (7.8KB)
├── TWITTER_INTEGRATION_README.md # Twitter功能详细说明 🆕
├── data/                      # 数据目录
│   ├── github_crawler.db      # SQLite数据库文件
│   └── output/                # 输出文件目录
│       └── twitter_cookie.json # Twitter登录Cookie文件 🆕
└── README.md                  # 本文件
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.7+
- 网络连接
- GitHub API Token（可选，但强烈推荐）
- Chrome浏览器（用于Twitter功能，可选）🆕

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置GitHub Token

#### 方法一：修改配置文件

编辑 `config.py` 文件，替换YOUR_GITHUB_TOKEN：

```python
GITHUB_TOKEN = "ghpxxxxxxx"  # 替换为你的token
```

#### 方法二：环境变量（推荐）

创建 `.env` 文件：

```bash
GITHUB_TOKEN=ghpxxxxxxx
```

### 4. 运行爬虫

#### 方法一：交互式模式（推荐）

```bash
python repo_users_crawler.py
```

#### 方法二：快速模式

```bash
python run_repo_crawler.py
```

## 📖 使用指南

### 🆕 Twitter功能说明

当选择获取详细信息时，程序会自动检测用户是否有Twitter账号，并尝试获取其粉丝数：

- **首次使用**：需要设置 `TWITTER_HEADLESS = False`，手动登录Twitter
- **后续使用**：自动加载已保存的登录信息，无需重复登录
- **数据准确性**：支持K、M、B等单位格式（如1.2K、5.8M、1.2B）
- **可选功能**：可在config.py中设置 `TWITTER_ENABLE = False` 禁用

详细说明请参考：[TWITTER_INTEGRATION_README.md](TWITTER_INTEGRATION_README.md)

### 输入仓库地址

支持以下格式：
- `https://github.com/microsoft/vscode`
- `github.com/facebook/react`
- `microsoft/vscode`
- `https://github.com/vuejs/vue/issues`

### 选择运行模式

**交互式模式**提供完整配置选项：

1. **仓库地址**：输入要爬取的GitHub仓库
2. **用户类型**：选择Star用户或Fork用户
3. **爬取页数**：设置最大爬取页数（每页100个用户）
4. **详细信息**：选择是否获取用户详细信息
5. **存储方式**：选择数据存储方式
6. **输出格式**：选择文件输出格式

### 数据存储方式

1. **仅保存文件**：只生成Excel/CSV文件
2. **实时插入数据库 + 保存文件**：边爬取边存储到数据库，同时生成文件
3. **仅实时插入数据库**：只存储到数据库，不生成文件

### 中断恢复功能

当选择"实时插入数据库 + 保存文件"模式时：
- 程序中断会自动导出**本次会话的最新数据**
- 文件名包含`_latest_`标识
- 确保获得的是最新爬取的数据，而非历史数据

## 🗄️ 数据库管理

### 使用数据库管理工具

```bash
python db_manager_tool.py
```

功能包括：
- 📊 显示统计信息
- 📤 导出数据（支持按仓库、用户类型筛选）
- 👀 查看最近数据
- 🧹 清理数据

### 数据库表结构

```sql
CREATE TABLE repo_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo_name TEXT NOT NULL,           -- 仓库名称
    user_type TEXT NOT NULL,           -- 用户类型 (stargazers/forks)
    username TEXT NOT NULL,            -- 用户名
    display_name TEXT,                 -- 显示名称
    bio TEXT,                         -- 个人简介
    company TEXT,                     -- 公司
    location TEXT,                    -- 位置
    email TEXT,                       -- 邮箱
    website TEXT,                     -- 网站
    github_followers INTEGER,         -- GitHub关注者
    github_following INTEGER,         -- GitHub关注中
    public_repos INTEGER,             -- 公开仓库数
    twitter TEXT,                     -- Twitter
    twitter_followers INTEGER DEFAULT 0, -- Twitter粉丝数 🆕
    linkedin TEXT,                    -- LinkedIn
    bluesky TEXT,                     -- BlueSky
    instagram TEXT,                   -- Instagram
    avatar_url TEXT,                  -- 头像URL
    github_url TEXT,                  -- GitHub主页
    profile_type TEXT,                -- 账户类型 (User/Organization)
    created_at TEXT,                  -- GitHub创建时间
    updated_at TEXT,                  -- GitHub更新时间
    crawled_at TEXT DEFAULT CURRENT_TIMESTAMP,  -- 爬取时间
    has_detailed_info BOOLEAN DEFAULT 0         -- 是否包含详细信息
);
```

## ⚙️ 配置说明

### config.py 主要配置项

```python
# GitHub API配置
GITHUB_TOKEN = "your_token_here"           # GitHub API Token
GITHUB_API_BASE_URL = "https://api.github.com"
REQUEST_TIMEOUT = 30                       # 请求超时时间(秒)
REQUEST_DELAY = 0.1                        # 请求间隔(秒)
USER_REQUEST_DELAY = 1.0                   # 用户详情请求间隔(秒)

# 数据库配置
REALTIME_INSERT = True                     # 默认启用实时插入
BATCH_SIZE = 20                           # 批量插入大小
AUTO_CREATE_TABLES = True                 # 自动创建数据库表

# 输出配置
OUTPUT_DIR = "./data/output"              # 输出目录
CSV_ENCODING = "utf-8-sig"               # CSV编码格式

# Twitter配置 🆕
TWITTER_ENABLE = True                     # 是否启用Twitter粉丝数爬取
TWITTER_HEADLESS = True                   # 浏览器无头模式
TWITTER_DELAY = 3.0                       # Twitter爬取延迟(秒)

# 速率限制
RATE_LIMIT_THRESHOLD = 100               # 速率限制阈值
```

### 数据库配置

默认使用SQLite，支持MySQL：

```python
DATABASE_CONFIG = {
    'type': 'sqlite',  # 或 'mysql'
    'sqlite': {
        'path': './data/github_crawler.db'
    },
    'mysql': {
        'host': 'localhost',
        'port': 3306,
        'username': 'root',
        'password': 'password',
        'database': 'github_crawler'
    }
}
```

## 🔍 使用示例

### 示例1：爬取Vue.js的Star用户

```bash
python repo_users_crawler.py
# 输入：https://github.com/vuejs/vue
# 选择：Star用户，10页，详细信息，数据库+文件，CSV格式
```

### 示例2：快速模式爬取React的Fork用户

```bash
python run_repo_crawler.py
# 选择模式4：快速模式(Fork用户+详细信息+数据库)
# 输入：facebook/react
```

### 示例3：导出已爬取的数据

```bash
python db_manager_tool.py
# 选择：导出数据 -> 按仓库导出 -> 输入仓库名
```

## 📊 输出文件格式

### CSV文件列说明

| 列名 | 说明 | 示例 |
|-----|------|------|
| username | 用户名 | octocat |
| display_name | 显示名称 | The Octocat |
| bio | 个人简介 | A great leader |
| company | 公司 | GitHub |
| location | 位置 | San Francisco |
| email | 邮箱 | octocat@github.com |
| website | 网站 | https://github.blog |
| github_followers | 关注者数 | 1000 |
| github_following | 关注中数 | 100 |
| public_repos | 公开仓库数 | 50 |
| twitter | Twitter | @github |
| twitter_followers | Twitter粉丝数 | 1000000 | 🆕
| linkedin | LinkedIn | @github |
| profile_type | 账户类型 | User/Organization |
| crawled_at | 爬取时间 | 2024-01-01 12:00:00 |

## ⚠️ 注意事项

### API限制

- **无Token**：每小时60次请求
- **有Token**：每小时5000次请求
- 推荐使用GitHub Token以获得更高的请求限制

### 爬取建议

- 获取详细信息会显著增加时间，建议先测试小范围
- 大型仓库（>1000 stars）建议分批爬取
- 网络不稳定时建议使用数据库模式，支持断点续传

### 数据准确性

- 邮箱和社交媒体信息可能不完整（取决于用户隐私设置）
- 组织账户的信息结构与个人用户略有不同
- 爬取时间过长时，数据可能存在时效性问题

## 🔧 故障排除

### 常见问题

**1. GitHub API请求失败**
```bash
错误：HTTP 403 Forbidden
解决：检查Token是否有效，是否达到速率限制
```

**2. 数据库连接失败**
```bash
错误：数据库初始化失败
解决：检查SQLAlchemy和pandas是否正确安装
```

**3. 中文乱码问题**
```bash
错误：CSV文件中文显示乱码
解决：使用Excel打开时选择UTF-8编码，或使用记事本打开
```

**4. 内存不足**
```bash
错误：处理大量数据时内存不足
解决：减少BATCH_SIZE，或分批处理
```

**5. Twitter功能问题** 🆕
```bash
错误：Twitter爬虫初始化失败
解决：确保Chrome浏览器已安装，首次使用需要手动登录
```

### 依赖问题

```bash
# 如果遇到依赖安装问题，尝试：
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

## 📝 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目。

---

**开始使用：**

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置Token（编辑config.py）
GITHUB_TOKEN = "your_token_here"

# 3. 运行爬虫
python repo_users_crawler.py
```

祝您使用愉快！🎉 