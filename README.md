# 宫延楼门店超级 AI 系统 1.0

本项目是可在 Windows 和 macOS 本地运行的门店运营系统，包含独立的 Web 前端、FastAPI 后端和 SQLite 数据库。

## 最简单的运行方式

下载或解压整个项目文件夹后，不需要手动进入前后端目录。

### macOS

双击：

```text
启动-门店超级AI系统.command
```

第一次打开时，macOS 可能提示文件来自未知开发者。右键文件选择“打开”，再确认一次即可。

如果从压缩包下载后系统提示文件不可执行，在项目目录执行一次：

```bash
chmod +x ./*.command scripts/*.py
```

### Windows 10/11

双击：

```text
启动-门店超级AI系统.bat
```

Windows 启动入口兼容系统自带的 Windows PowerShell 5.1，不要求额外安装 PowerShell 7。

启动器会自动完成：

1. 检查 Python 3.11+ 和 Node.js 22.13+；
2. 缺少时通过 Homebrew（macOS）或 winget（Windows）安装；
3. 创建 Python 虚拟环境；
4. 安装或更新前后端依赖；
5. 生成不会上传 GitHub 的本机私密配置；
6. 启动 FastAPI 和 Web 前端；
7. 等待服务就绪后打开浏览器。

新电脑第一次运行需要联网，并可能请求系统管理员权限；依赖安装完成后，后续启动会直接复用本机环境。

系统地址：http://localhost:3000  
API 文档：http://127.0.0.1:8000/docs

保持启动窗口打开。按 `Control+C` 可以停止本次启动的服务。

也可以双击对应的停止文件：

- macOS：`停止-门店超级AI系统.command`
- Windows：`停止-门店超级AI系统.bat`

## 项目结构

```text
Shop_Agent_For_GYL/
├── frontend/                         React + TypeScript 前端
├── backend/                          FastAPI + SQLite 后端
├── scripts/                          跨平台启动核心
├── 启动-门店超级AI系统.command       macOS 双击启动
├── 启动-门店超级AI系统.bat           Windows 双击启动
├── GITHUB_UPLOAD.md                  GitHub 上传说明
└── PRIVATE_FILES.md                  私密文件规则
```

## 演示账号

所有账号密码均为 `123456`。

| 账号 | 角色 |
| --- | --- |
| `emp001` | 员工 |
| `manager` | 店长 |
| `smallleader` | 小团队长 |
| `leader` | 团队长 |
| `shareholder` | 股东 |
| `boss` | 老大 |
| `admin` | 管理员 |

经营总览的数据范围按角色逐级开放：店长可筛选门店，小团队长增加小团队范围，团队长增加团队范围，股东增加股东范围，老大增加老大范围，管理员可访问全部层级。

## 隐私与 GitHub

真实环境变量、数据库、上传文件、日志、私人材料和原始产品文档均已被 Git 忽略。一键启动器会自动生成随机的本地 Token 密钥，并保存到 `backend/.env`。

详细规则见：

- `PRIVATE_FILES.md`
- `GITHUB_UPLOAD.md`

建议 GitHub 仓库首先设置为私有。

## 手动分别启动

后端：

```bash
cd backend
./start.sh
```

前端：

```bash
cd frontend
./start.sh
```

## 验证

前端：

```bash
cd frontend
npm run lint
npm run typecheck
npm test
```

后端运行时：

```bash
cd backend
.venv/bin/python smoke_test.py
```
