# Polymarket 机会预测系统

一个基于 AI Agent 的 Polymarket 预测市场机会分析和预测系统，通过多数据源智能分析，为预测市场提供数据驱动的决策支持。


## 📖 项目简介

Polymarket 机会预测系统是一个全栈应用，集成了多个 AI Agent 来分析 Polymarket 预测市场的机会。系统通过整合美联储经济数据（FRED）、纽约时报新闻（NYT）和官方报道等多种数据源，使用大语言模型进行深度分析，生成综合预测报告和投资建议。

### 核心特性

- 🤖 **多 Agent 协同工作**：集成 FRED Engine、NYT Engine 和 Query Engine, OpportunityEngine 四个专业 Agent
- 📊 **实时数据可视化**：直观的仪表板展示预测结果、置信度和风险分析
- 📈 **智能报告生成**：自动生成包含多数据源分析的综合 HTML 报告
- 🔐 **安全认证**：JWT 认证机制保护 API 安全
- ⏰ **定时任务**：支持定时自动执行预测任务

## 📸 功能截图

![机会](./docs/images/image.png)


![运行详情](./docs/images/run-detail.png)

查看预测任务的详细执行过程，包括各 Agent 的运行状态、控制台输出等。




## 🛠️ 技术栈

### 后端
- **TypeScript** - 类型安全的 JavaScript
- **Express.js** - Web 框架
- **Prisma ORM** - 数据库 ORM
- **PostgreSQL/SQLite** - 数据库
- **Socket.IO** - 实时通信
- **node-cron** - 定时任务

### 前端
- **Next.js 15** - React 框架
- **TypeScript** - 类型安全
- **Tailwind CSS** - 样式框架
- **Radix UI** - UI 组件库

### AI Agent (Python)
- **LangChain** - LLM 应用框架
- **Streamlit** - 数据可视化
- **多个专业 Engine**：
  - FredEngine - 美联储经济数据分析
  - NtyEngine - 纽约时报新闻分析
  - QueryEngine - 官方报道和新闻分析
  - OpportunityEngine -polymarket机会分析
  - ReportEngine - 综合报告生成

## 📁 项目结构

```
polymarket/
├── src/                    # 后端服务代码
│   ├── controllers/        # 控制器
│   ├── services/          # 业务逻辑服务
│   ├── routes/            # API 路由
│   ├── middleware/       # 中间件
│   ├── db/                # 数据库客户端
│   └── index.ts           # 应用入口
├── web/                    # 前端应用
│   ├── app/               # Next.js 应用目录
│   ├── components/         # React 组件
│   ├── lib/               # 工具函数
│   └── package.json       # 前端依赖
├── poly-mas/              # Python AI Agent 系统
│   ├── FredEngine/        # FRED 数据源 Agent
│   ├── NtyEngine/         # NYT 新闻源 Agent
│   ├── QueryEngine/       # 查询引擎 Agent
│   ├── ReportEngine/      # 报告生成引擎
│   └── requirements.txt  # Python 依赖
├── prisma/                # 数据库模型定义
│   ├── schema.prisma      # PostgreSQL schema
├── scripts/               # 脚本文件
│   ├── predict.py         # 预测脚本
│   └── merge_report.py    # 报告合并脚本
└── package.json           # 后端依赖
```

## 🚀 快速开始

### 前置要求

- **Node.js** >= 18.x
- **Python** >= 3.9
- **PostgreSQL** >= 14 
- **npm** 或 **yarn**

### 1. 克隆项目

```bash
git clone 
cd polymarket-mas
```

### 2. 安装后端依赖

```bash
npm install
```

### 3. 安装前端依赖

```bash
cd web
npm install
cd ..
```

### 4. 安装 Python 依赖

```bash
cd poly-mas
pip install -r requirements.txt
cd ..
```

### 5. 配置环境变量

在项目根目录创建 `.env` 文件：

```bash
# 数据库配置
DATABASE_URL="postgresql://user:password@localhost:5432/polymarket?schema=public"


# JWT 密钥
JWT_SECRET="your-secret-key-here"

# 服务器端口
PORT=3000


# 定时任务配置
CRON_EXPRESSION="0 */5 * * *"  # 每5小时执行一次
RUN_PREDICTION_ON_STARTUP=true  # 启动时是否执行预测
```

在 `poly-mas` 目录创建 `.env` 文件：

```bash
# LLM API 配置（所有 Engine 都需要）
QUERY_ENGINE_API_KEY="your-api-key"
QUERY_ENGINE_MODEL_NAME="deepseek-reasoner"
QUERY_ENGINE_BASE_URL="https://api.deepseek.com"

# FRED Engine 配置
FRED_API_KEY="your-fred-api-key"

# NYT Engine 配置
TAVILY_API_KEY="your-tavily-api-key"
NTY_NEWS_API_KEY="your-nyt-api-key"

# Report Engine 配置
REPORT_ENGINE_API_KEY="your-api-key"
REPORT_ENGINE_MODEL_NAME="gemini-2.5-pro"
REPORT_ENGINE_BASE_URL="https://aihubmix.com/v1"
```

### 6. 初始化数据库

#### 使用 PostgreSQL（推荐生产环境）

```bash
# 生成 Prisma 客户端
npm run prisma:generate

# 运行数据库迁移
npm run migration:deploy

# 初始化数据库
npm run init-db

```



### 7. 启动后端服务

```bash
npm run dev
```

后端服务将在 `http://localhost:3000` 启动。

### 8. 启动前端应用

打开新的终端窗口：

```bash
cd web
npm run dev
```

前端应用将在 `http://localhost:3001` 。

### 9. 访问应用

打开浏览器访问 `http://localhost:3001`，使用默认账号登录（需要先初始化用户，见下方说明）。



### 10. 启动数据收集脚本

系统提供了两个数据收集脚本，用于从 Polymarket 收集市场数据：

#### 全量数据收集器（full_data_collector.py）

用于首次收集或定期全量更新 Polymarket 市场数据：

```bash
cd poly-mas/OpportunityEngine
python full_data_collector.py
```

**功能：**
- 从 Gamma API 获取所有活跃事件和市场
- 从 CLOB API 获取价格历史和订单簿数据
- 将数据保存到 PostgreSQL 数据库
- 日志文件保存在项目根目录的 `logs/polymarket_full_collection.log`

**使用场景：**
- 首次初始化数据库
- 定期全量数据同步（建议每天运行一次）

#### 增量更新器（incremental_updater.py）

用于定期增量更新活跃市场的价格数据：

```bash
cd poly-mas/OpportunityEngine
python incremental_updater.py
```

**功能：**
- 每 15 分钟更新一次活跃市场的价格数据
- 使用智能增量策略，只获取新数据
- 支持重叠时间窗口，确保不丢失数据
- 自动处理 API 限流和重试

**使用场景：**
- 实时价格监控
- 定期增量更新





**注意事项：**

1. **数据库配置**：确保在 `poly-mas/.env` 中配置了数据库连接信息：
   ```bash
   DB_DIALECT=postgresql
   DB_HOST=localhost
   DB_PORT=5432
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_NAME=polymarket_db
   ```

   

2. **日志文件**：所有日志文件保存在项目根目录的 `logs/` 文件夹中

## ⚙️ 配置说明

### 数据库配置

#### PostgreSQL 配置

1. 安装 PostgreSQL
2. 创建数据库：
   ```sql
   CREATE DATABASE polymarket;
   ```
3. 在 `.env` 中配置连接字符串：
   ```
   DATABASE_URL="postgresql://username:password@localhost:5432/polymarket?schema=public"
   ```

### API 密钥配置

系统需要以下 API 密钥：

1. **LLM API 密钥**：用于所有 Engine 的 AI 分析
   - 支持 DeepSeek、OpenAI、Gemini 等
   - 配置 `QUERY_ENGINE_API_KEY` 和 `REPORT_ENGINE_API_KEY`

2. **FRED API 密钥**：用于获取美联储经济数据
   - 申请地址：https://fred.stlouisfed.org/docs/api/api_key.html
   - 配置 `FRED_API_KEY`

3. **Tavily API 密钥**：用于新闻搜索
   - 申请地址：https://tavily.com/
   - 配置 `TAVILY_API_KEY`

4. **NYT News API 密钥**：用于获取纽约时报新闻
   - 申请地址：https://developer.nytimes.com/
   - 配置 `NTY_NEWS_API_KEY`



**注意**：本项目仅供学习和研究使用。使用前请确保遵守相关 API 服务的使用条款和法律法规。
