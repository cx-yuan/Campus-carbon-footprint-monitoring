# 🌱 基于数据可视化的校园碳足迹监测与节能分析平台

# 获取方式---本文件是项目的部分文件，有需要可看【煮页】

# 联系🐧: 3660038549

<br>

如需部署，请按照“数据库初始化方式”“后端启动方式”和“前端启动方式”依次完成 MySQL 数据库创建、环境变量配置、依赖安装与项目启动。

🌍 场景聚焦：面向高校校园碳排放管理业务，围绕院系、区域、楼栋、能源用量和碳排放数据建立统一监测与分析平台。

🔐 角色权限：系统内置全校管理员、院系管理员、普通用户三类角色，不同角色登录后进入对应功能界面并拥有不同菜单权限。

📊 碳足迹监测：支持电力、自来水、燃气等能源消耗数据维护，结合碳排放因子自动计算碳排放结果。

📥 数据导入审核：支持能耗数据批量导入、导入批次查看、异常数据校验和审核管理，便于提高数据录入效率。

📈 可视化分析：提供碳足迹总览、时间维度分析、楼栋对标排行、数据查询和报表中心等可视化页面。

🚨 异常预警：支持超标、环比异常、夜间基线、节假日对比等预警规则配置，并对异常能耗情况进行提示。

💡 节能分析：提供节能潜力分析和减排模拟能力，可辅助评估 LED 照明改造、空调优化、光伏替代等节能方案。

⚙️ 系统维护：管理员可维护用户、院系、区域、楼栋、字典、系统配置、碳排放因子等基础数据。

#### 安装环境

Python 环境：建议 Python 3.10+

Node.js 环境：建议 Node.js 18 或更高版本

MySQL 数据库：建议 MySQL 5.7 或 MySQL 8.0，请提前记录数据库账号和密码

后端开发工具：推荐使用 PyCharm、VS Code 或其他 Python IDE

前端开发工具：推荐使用 VS Code 或 WebStorm

浏览器：Chrome、Edge 等现代浏览器均可

#### 采用技术及功能

后端：Flask 3、Flask-SQLAlchemy、Flask-Migrate、Flask-CORS、Flask-Session、PyMySQL、pandas、openpyxl、python-dotenv

前端：Vue 3、Vite、Vue Router、Pinia、Element Plus、Axios、ECharts

数据库：MySQL，项目 SQL 脚本为 `database/campus_carbon.sql`

平台前端：Vue 3（前端框架） + Vue Router（路由管理） + Pinia（状态管理） + Axios（请求工具） + Element Plus（UI 组件） + ECharts（图表展示）

平台后端：Flask（核心框架） + SQLAlchemy（ORM） + RESTful API（接口风格） + Flask-Session（登录会话） + MySQL（数据持久化）

开发环境：Windows 10/Windows 11、Python、Node.js、MySQL、VS Code/PyCharm/WebStorm

1、实现用户登录、退出、当前用户信息获取和基于会话的访问控制；
2、实现三类角色管理，包括全校管理员、院系管理员、普通用户，并根据角色控制页面访问权限；
3、实现院系、校园区域、楼栋、区域楼栋关联等校园基础数据维护；
4、实现能源类型、记录来源、告警类型等基础字典维护；
5、实现电力、水、燃气等能耗记录的录入、查询、导入和审核；
6、实现碳排放因子维护，并根据能耗记录计算碳排放数据；
7、实现碳足迹总览、趋势分析、对标排行、节能潜力和减排模拟等可视化分析；
8、实现预警规则配置、异常检测、异常列表查看与处理；
9、实现报表中心、数据查询和 Excel 导出相关能力；
10、实现系统参数、用户权限、操作审计等系统管理功能。

#### 数据库初始化方式

1. 打开 MySQL，创建数据库：

```sql
CREATE DATABASE campus_carbon DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. 如需导入完整示例数据，可执行 SQL 脚本：

```bash
mysql -u root -p campus_carbon < database/campus_carbon.sql
```

3. 如只需初始化基础表和默认数据，也可在后端依赖安装完成后执行：

```bash
cd backend
python run.py init
```

#### 后端启动方式

1. 进入后端目录：

```bash
cd backend
```

2. 复制环境变量配置文件：

```bash
copy .env.example .env
```

3. 修改 `.env` 中的数据库连接信息：

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your-password
MYSQL_DATABASE=campus_carbon
```

4. 安装 Python 依赖：

```bash
pip install -r requirements.txt
```

5. 启动后端服务：

```bash
python run.py
```

6. 后端默认运行地址：`http://127.0.0.1:5000`

常用后端命令：

```bash
# 初始化基础表和默认数据
python run.py init

# 同步 ORM 中新增的数据表或预警扩展字段
python run.py sync

# 生成测试数据
python run.py testdata

# 生成异常预警演示数据
python run.py seed-demo
```

#### 前端启动方式

1. 进入前端目录：

```bash
cd frontend
```

2. 安装依赖：

```bash
npm install
```

3. 启动开发服务：

```bash
npm run dev
```

4. 浏览器访问：`http://localhost:5173`

前端已在 `frontend/vite.config.js` 中配置 `/api` 代理到 `http://127.0.0.1:5000`，本地开发时请先启动后端服务。

如需构建生产包：

```bash
npm run build
```

#### 默认后台账号密码

[全校管理员]

账号：`admin`

密码：`admin123`

#### 核心模块

| 模块 | 功能说明 |
|:---|:---|
| 登录与权限 | 登录、退出、会话校验、路由权限、角色菜单控制 |
| 碳足迹总览 | 校园排放概览、能耗统计、趋势图表、重点指标展示 |
| 校园基础数据 | 院系管理、区域管理、楼栋管理、楼栋详情、区域楼栋关联 |
| 能耗数据管理 | 能耗记录录入、批量导入、导入批次、数据审核、异常数据处理 |
| 碳排放管理 | 碳排放因子维护、碳排放记录计算、排放数据查询 |
| 数据分析 | 时间维度分析、异常预警、预警规则、节能潜力、减排模拟 |
| 楼栋对标 | 楼栋能耗排行、碳排放排行、横向对比分析 |
| 报表与查询 | 数据查询、报表中心、统计报表、Excel 导出 |
| 系统管理 | 用户管理、字典管理、系统配置、操作审计 |

#### 项目结构

```text
campus-carbon-monitor
├── backend
│   ├── app
│   │   ├── api/                  # Flask 蓝图接口
│   │   ├── models/               # SQLAlchemy 数据模型
│   │   ├── services/             # 业务服务与分析计算
│   │   ├── utils/                # 权限装饰器、结构补丁等工具
│   │   ├── config.py             # 后端配置
│   │   ├── extensions.py         # 扩展初始化
│   │   └── __init__.py           # Flask 应用工厂
│   ├── scripts/                  # 测试数据与演示数据脚本
│   ├── flask_session/            # 本地会话文件目录
│   ├── .env.example              # 环境变量示例
│   ├── requirements.txt          # Python 依赖
│   └── run.py                    # 后端启动与初始化入口
├── database
│   └── campus_carbon.sql         # MySQL 数据库脚本
├── design
│   └── theme.css                 # 设计主题样式
├── frontend
│   ├── public/                   # 静态资源
│   ├── src
│   │   ├── api/                  # 接口请求封装
│   │   ├── assets/               # 图片等资源
│   │   ├── composables/          # 组合式函数
│   │   ├── directives/           # 自定义指令
│   │   ├── layouts/              # 页面布局
│   │   ├── router/               # 路由配置
│   │   ├── stores/               # Pinia 状态管理
│   │   ├── styles/               # 全局样式
│   │   └── views/                # 页面视图
│   ├── package.json              # 前端依赖配置
│   └── vite.config.js            # Vite 配置
├── README.md                     # 项目说明
```

#### 项目截图

项目运行后可查看登录页、碳足迹总览、能耗录入、数据导入、异常预警、节能潜力、减排模拟、楼栋对标、报表中心、系统管理等页面效果。

![img.png](images/img.png)
![img_1.png](images/img_1.png)
![img_2.png](images/img_2.png)
![img_3.png](images/img_3.png)
![img_4.png](images/img_4.png)
![img_5.png](images/img_5.png)
![img_6.png](images/img_6.png)
![img_7.png](images/img_7.png)
![img_8.png](images/img_8.png)
![img_9.png](images/img_9.png)
![img_10.png](images/img_10.png)
![img_11.png](images/img_11.png)

#### 常见问题

1、数据库连接失败：检查 MySQL 是否启动，确认 `.env` 中数据库名、账号、密码、端口是否正确，并确认已创建 `campus_carbon` 数据库。

2、SQL 导入后没有数据：请确认 `database/campus_carbon.sql` 已导入到 `campus_carbon` 数据库，而不是只创建了空库。

3、后端启动提示缺少依赖：请先进入 `backend` 目录执行 `pip install -r requirements.txt`，并确认当前 Python 环境正确。

4、前端接口请求失败：请确认后端已运行在 `http://127.0.0.1:5000`，并检查 `frontend/vite.config.js` 中 `/api` 代理配置是否生效。

5、前端页面无法访问或构建失败：请检查 Node.js 和 npm 版本，删除 `node_modules` 后重新执行 `npm install`。

6、登录失败：请确认数据库中存在默认管理员账号，必要时重新执行 `python run.py init` 或导入 `database/campus_carbon.sql`。
