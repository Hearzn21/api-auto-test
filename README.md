# 文件管理服务接口自动化测试平台

> 简历项目 · 基于 Python + Pytest 的接口自动化测试框架(含自建 FastAPI 被测服务)

[![CI](https://github.com/Hearzn21/api-auto-test/actions/workflows/ci.yml/badge.svg)](https://github.com/Hearzn21/api-auto-test/actions)

完整链路:被测服务(FastAPI)→ 测试框架(Pytest 分层)→ 测试报告(Allure)→ 性能压测(Locust)→ 持续集成(GitHub Actions)。本地零配置(SQLite),CI 环境自动切换 MySQL 8,验证跨数据库兼容性。

## 项目亮点

- **自建被测服务**:FastAPI + SQLAlchemy,用户注册/登录(JWT 认证)+ 文件上传/下载/删除,真实的被测对象而非公共测试网站
- **分层测试框架**:config / common / api / testcases 四层解耦,换一个被测项目只需改配置 + 新增接口封装
- **42 个自动化用例**:覆盖正常流、边界值、异常场景、鉴权、权限隔离、数据库一致性,一次运行 2 秒多完成
- **双数据库方案**:本地 SQLite 零配置跑通,CI 中零代码改动切换 MySQL 8,SQLAlchemy 屏蔽方言差异
- **AI 测试用例生成**:基于 OpenAPI 规范 + 大模型(DeepSeek)自动生成用例,含规则降级模式、结构校验与自动执行,以"用例有效率"量化生成质量
- **完整工程化**:Allure 报告、Locust 压测、GitHub Actions 定时回归、失败重试、一键运行脚本(Windows/Linux)

## 架构

```mermaid
flowchart LR
    subgraph 测试框架
        TC[testcases 测试用例] --> API[api 接口封装层]
        API --> RC[common/request_client 请求封装]
        RC -->|HTTP| SVC[被测服务 FastAPI]
        TC --> DBH[common/db_helper 数据库断言]
        DBH -->|SQL| DB[(SQLite / MySQL)]
        SVC --> DB
        RC --> LOG[logs/test.log 请求报文日志]
        TC --> AR[Allure 报告]
    end
    CI[GitHub Actions] -->|定时/推送触发| SVC
    CI --> TC
    LOC[Locust 压测] --> SVC
```

## 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.12 | 主要开发语言 |
| FastAPI + Uvicorn | 被测服务(自带 OpenAPI 文档) |
| Pytest 8 | 测试框架 |
| Requests | HTTP 接口请求 |
| SQLAlchemy + SQLite/MySQL | 数据存储与数据库断言 |
| Allure | 测试报告 |
| Locust | 性能压测 |
| DeepSeek API(大模型)| AI 测试用例自动生成 |
| GitHub Actions | CI/CD 与定时回归 |
| Git | 版本控制 |

## 目录结构

```
api-auto-test/
├── server/                    # 被测服务(FastAPI)
│   ├── app.py                 #   服务入口
│   ├── config.py              #   配置(环境变量优先)
│   ├── database.py            #   SQLAlchemy 连接(SQLite/MySQL)
│   ├── models.py              #   users / files 表结构
│   ├── security.py            #   pbkdf2 密码哈希 + JWT
│   ├── schemas.py             #   Pydantic 请求校验
│   ├── deps.py                #   Bearer Token 认证依赖
│   └── routers/               #   users.py / files.py / debug.py
├── tests/                     # 测试框架
│   ├── config/                #   环境配置(yaml + 环境变量覆盖)
│   ├── common/                #   请求封装 / 日志 / 数据库助手
│   ├── api/                   #   接口封装层(与用例解耦)
│   └── testcases/             #   测试用例 + conftest fixtures
├── performance/               # Locust 压测脚本与结果
├── ai/                        # AI 测试用例生成工具(OpenAPI 规范 + 大模型)
├── .github/workflows/ci.yml   # CI 流水线
├── scripts/                   # run.sh(Linux)/ run.ps1(Windows)/ init_db.sql
├── pytest.ini                 # pytest 配置(含 Allure 输出)
└── requirements.txt
```

## 快速开始

### 前置要求

- Python 3.10+(本项目用 3.12 验证)
- 生成 Allure 报告需 Java 8+(本机项目内已内置 `tools/allure-2.30.0`;该目录不入库,新机器安装方式见 FAQ)

### Windows(一键)

```powershell
powershell -File scripts\run.ps1
```

### Linux(一键)

```bash
bash scripts/run.sh
```

### 手动分步(理解原理)

```bash
# 1. 安装依赖
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt     # Windows
# source .venv/bin/activate && pip install -r requirements.txt   # Linux

# 2. 启动被测服务(默认 SQLite,零配置)
.venv\Scripts\python -m uvicorn server.app:app --host 127.0.0.1 --port 8000

# 3. 另开终端执行测试
.venv\Scripts\python -m pytest

# 4. 生成并查看 Allure 报告
tools\allure-2.30.0\bin\allure.bat generate allure-results -o allure-report --clean
tools\allure-2.30.0\bin\allure.bat open allure-report
```

服务启动后可访问自带接口文档:http://127.0.0.1:8000/docs

## 测试用例清单(42 个,全部通过)

| 模块 | 覆盖内容 | 数量 |
|---|---|---|
| 用户模块 | 注册成功 / 重复注册 409 / 8 类非法参数 422 / 登录成功 / 错误密码 401 / 不存在用户 401 / token 访问受保护接口 | 14 |
| 文件模块 | 上传 / 下载内容逐字节一致 / 删除后二次删除 404 / 文件列表 / 上传·下载·删除鉴权 401 / 跨用户访问 403 隔离 | 12 |
| 边界测试 | 空文件 400 / 空文件名 400 / 255 字符文件名成功 / 256 字符失败 / 恰好 10MB 成功 / 超限 413 / 中文+emoji 文件名 | 7 |
| 数据库测试 | 密码哈希落库(非明文)/ 元数据与磁盘文件一致 / 删除后库与磁盘同步清理 / 重复注册仅一条记录 | 4 |
| 异常测试 | 慢接口触发客户端超时 / 服务端 500 / 404 路由 / 405 方法 / 缺少文件字段 422 | 5 |

实测结果:42 个用例 2.27 秒全部通过。

常用进阶命令:

```bash
pytest -m smoke                      # 只跑冒烟用例
pytest --reruns 2 --reruns-delay 1   # 失败自动重试
pytest -n 4                          # 4 进程并行(xdist)
```

## 性能压测(Locust)

```bash
# 无界面冒烟:5 并发 × 15 秒,输出到 performance/report/
.venv\Scripts\python -m locust -f performance/locustfile.py --headless -u 5 -r 5 -t 15s --host http://127.0.0.1:8000 --csv=performance/report/smoke

# Web 图形界面(实时曲线)
.venv\Scripts\python -m locust -f performance/locustfile.py --host http://127.0.0.1:8000
# 浏览器打开 http://localhost:8089 配置并发后开始
```

冒烟实测:70 请求 / 0 失败 / 聚合 RPS 5.12 / 响应中位数 6ms。压测脚本按真实用户行为设计:每个虚拟用户先注册登录,再按权重执行上传(3)/列表(2)/下载(1)/删除(1)。

## AI 测试用例生成工具(ai/)

基于被测服务 OpenAPI 规范 + 大模型自动生成接口测试用例,并自动执行统计"用例有效率"。

```bash
# 大模型模式(需申请 DeepSeek API Key:https://platform.deepseek.com,费用极低)
# Windows: set DEEPSEEK_API_KEY=sk-xxxx    Linux: export DEEPSEEK_API_KEY=sk-xxxx
.venv\Scripts\python -m ai.cli generate --service-url http://127.0.0.1:8000 --limit 30
.venv\Scripts\python -m ai.cli run --service-url http://127.0.0.1:8000 --cases ai\data\generated_cases.json

# 离线规则模式(无需 API Key,CI 中即用此模式演示)
.venv\Scripts\python -m ai.cli all --service-url http://127.0.0.1:8000 --mock
```

工作流程:拉取服务 OpenAPI 规范 → 提示词工程(约束按等价类/边界值设计、只输出 JSON)→ 大模型生成 → 结构校验(字段/方法/路径合法性,非法用例拒绝并记录原因)→ 自动执行 → 统计用例有效率。内置规则生成器既是离线演示,也是大模型不可用时的降级方案。

样例见 [ai/data/sample_cases.json](ai/data/sample_cases.json);规则模式实测 26/26 通过。

扩展方向:作为"AI 用例生成"模块接入测试平台(TestHub 等)、失败用例自动修复建议、生成结果人工审核流;工具面向任何支持 OpenAPI 的服务,不限本仓库被测服务。

## CI/CD(GitHub Actions)

上传 GitHub 后自动生效,流水线内容见 [.github/workflows/ci.yml](.github/workflows/ci.yml):

1. 拉取 ubuntu + MySQL 8 服务容器
2. 安装依赖 → 以 MySQL 启动被测服务(验证 SQLite 之外的第二种数据库)
3. 执行全部测试(失败自动重试 1 次)
4. Locust 冒烟压测
5. 生成 Allure 报告并上传为构建产物(Artifacts,保留 14 天)
6. 每天 00:00(北京时间)定时回归;文件末尾附钉钉失败通知示例

## 上传到 GitHub

```bash
git remote add origin https://github.com/<你的用户名>/api-auto-test.git
git push -u origin main
```

> 先到 github.com 新建空仓库(不要勾选初始化 README),仓库名建议 `api-auto-test`。
> 上传成功后,把 README 顶部的 `YOUR_NAME` 替换为你的用户名,badge 即会显示流水线状态。

## 接入其他被测项目(框架复用)

本框架与被测服务解耦,接入新项目只需三步:

1. 修改 `tests/config/config.yaml` 的 `base_url` 与 `db_url`
2. 在 `tests/api/` 下为每个接口写一个封装方法(如 `user_api.py` 的写法)
3. 在 `tests/testcases/` 写用例,复用现有 fixtures 与断言风格

## FAQ

- **8000 端口被占用?** 换端口启动服务,并同步设置环境变量 `BASE_URL`,或直接修改 config.yaml
- **没装 Java 无法生成 Allure 报告?** `tools/allure-2.30.0`(本机已内置,未入库)需要 Java 8+;新机器从 [Maven 中央仓库](https://repo.maven.apache.org/maven2/io/qameta/allure/allure-commandline/2.30.0/allure-commandline-2.30.0.zip) 下载同名 zip 解压到 `tools/` 即可;装不上也不影响测试运行,CI 中由 GitHub 的 runner 提供 Java 并自动生成报告 Artifact
- **失败重试后 Allure 报告里出现重试记录?** 使用 `--reruns` 时,首次失败、重试成功的用例,Allure 会同时保留两次记录,属正常现象,反而便于分析偶发失败
- **Linux 上 venv 创建报错?** 提示 ensurepip/venv 相关错误时,先执行 `sudo apt install -y python3-venv`
- **想用 MySQL 本地验证?** 执行 `scripts/init_db.sql` 建库,然后按该文件注释设置 `DATABASE_URL` 与 `TEST_DB_URL` 环境变量
- **为什么密码哈希用 pbkdf2?** 标准库自带、零依赖、10 万次迭代抗暴力破解;生产环境建议 bcrypt/argon2,替换点只在 `server/security.py`

## License

[MIT](LICENSE)
