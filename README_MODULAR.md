# GitHub 模块化爬虫系统

## 概述

模块化爬虫系统将原来的单体爬虫拆分为三个独立的阶段，支持分步骤执行，可以在已有数据基础上增量获取更多信息。

## 功能架构

### 三个独立阶段

1. **阶段1：基础信息爬取** (`BasicInfoCrawler`)
   - 获取GitHub API提供的基础用户信息
   - 包括：用户名、头像、GitHub链接、用户类型等
   - 数据快速、API限制较少

2. **阶段2：主页信息爬取** (`PageInfoCrawler`)
   - 基于已有用户列表，爬取用户主页详细信息
   - 包括：邮箱、社交媒体链接、公司、位置、个人简介等
   - 需要网页爬取，速度较慢但信息丰富

3. **阶段3：Twitter信息爬取** (`TwitterInfoCrawler`)
   - 基于已有的Twitter链接，获取Twitter粉丝数等信息
   - 需要Twitter登录，获取最新的社交媒体数据

## 使用方法

### 1. 启动模块化爬虫

```bash
cd github_crawler
python run_modular_crawler.py
```

### 2. 交互式界面操作

程序会引导您：
1. 输入GitHub仓库地址
2. 选择用户类型（Star/Fork用户）
3. 查看项目当前状态
4. 选择要执行的阶段

### 3. 典型使用流程

#### 首次使用项目
```
1. 运行阶段1 → 获取基础用户信息
2. 运行阶段2 → 基于基础信息获取详细主页信息
3. 运行阶段3 → 基于主页信息获取Twitter数据
```

#### 增量更新
```
- 已有基础信息 → 直接运行阶段2获取主页信息
- 已有主页信息 → 直接运行阶段3获取Twitter信息
- 仅更新特定用户 → 手动指定用户名列表
```

## 文件说明

### 核心模块

- `modular_crawler.py` - 模块化爬虫核心类
  - `BaseModule` - 基础功能模块
  - `BasicInfoCrawler` - 基础信息爬虫
  - `PageInfoCrawler` - 主页信息爬虫  
  - `TwitterInfoCrawler` - Twitter信息爬虫
  - `ModularCrawlerManager` - 爬虫管理器

- `run_modular_crawler.py` - 交互式运行程序
  - `ModularCrawlerRunner` - 运行器主类
  - 提供完整的交互式界面

### 数据库扩展

- `database_manager.py` - 新增查询方法
  - `get_users_without_page_info()` - 获取缺少主页信息的用户
  - `get_users_with_twitter_links()` - 获取有Twitter链接的用户
  - `get_users_count_by_status()` - 获取不同状态的用户统计

## 数据库字段

新增状态跟踪字段：
- `has_detailed_info` - 是否有详细信息（向后兼容）
- `has_page_info` - 是否有主页信息
- `has_twitter_info` - 是否有Twitter信息

## 优势特点

### 1. 模块化设计
- 功能独立，可按需执行
- 支持增量更新，避免重复工作
- 数据状态清晰可跟踪

### 2. 灵活的运行方式
- 交互式界面，操作简单
- 支持批量处理和手动指定
- 实时状态显示和进度跟踪

### 3. 数据管理
- 自动去重，避免重复处理
- 实时数据库插入
- 多格式数据导出（Excel/CSV）

### 4. 错误处理
- 网络异常自动重试
- 部分失败不影响整体进度
- 详细的日志和错误提示

## 使用示例

### 示例1：完整流程
```
1. 启动程序：python run_modular_crawler.py
2. 输入仓库：microsoft/vscode
3. 选择：Star用户
4. 运行阶段1：获取10页基础信息（1000个用户）
5. 运行阶段2：获取主页详细信息
6. 运行阶段3：获取Twitter粉丝数
```

### 示例2：增量更新
```
1. 项目状态显示：已有500个基础用户，200个有主页信息
2. 运行阶段2：补充300个用户的主页信息
3. 查看更新后状态：500个基础用户，500个有主页信息
```

### 示例3：特定用户处理
```
1. 选择阶段2 → 手动指定用户列表
2. 输入：torvalds,gvanrossum,octocat
3. 仅处理这3个用户的主页信息
```

## 注意事项

### 1. API限制
- 基础信息使用GitHub API，注意速率限制
- 建议使用GitHub Token以提高限制

### 2. 网页爬取
- 主页信息需要爬取网页，速度较慢
- 建议分批处理，避免过度请求

### 3. Twitter功能
- 需要Twitter登录，首次使用会弹出浏览器
- 可在config.py中禁用Twitter功能

### 4. 数据持久化
- 建议启用数据库实时插入
- 程序中断时会自动保存已获取数据

## 配置说明

相关配置项（config.py）：
```python
# 数据库配置
REALTIME_INSERT = True
BATCH_SIZE = 10

# Twitter配置
TWITTER_ENABLE = True
TWITTER_HEADLESS = False

# 请求延迟
REQUEST_DELAY = 1
USER_REQUEST_DELAY = 2
TWITTER_DELAY = 3
```

## 故障排除

### 1. 数据库连接失败
- 检查数据库配置
- 确保目录权限正确
- 查看详细错误信息

### 2. Twitter初始化失败
- 检查网络连接
- 尝试关闭VPN/代理
- 可临时禁用Twitter功能

### 3. API限制超出
- 等待限制重置
- 配置GitHub Token
- 减少并发请求

## 与原版对比

| 特性 | 原版爬虫 | 模块化爬虫 |
|------|----------|------------|
| 运行方式 | 一次性完整执行 | 分阶段灵活执行 |
| 数据获取 | 全量获取 | 增量更新 |
| 中断恢复 | 需重新开始 | 可从中断点继续 |
| 用户指定 | 不支持 | 支持手动指定用户 |
| 状态跟踪 | 简单标记 | 详细状态分类 |
| 维护性 | 单体结构 | 模块化设计 |

模块化爬虫系统在保持原有功能的基础上，提供了更强的灵活性和可维护性，特别适合大规模数据采集和增量更新场景。 