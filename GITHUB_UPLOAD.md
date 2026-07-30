# 上传到 GitHub

## 隐私保护

以下内容已被 `.gitignore` 排除，不会上传：

- `backend/.env`：Token、AI、ASR、OSS 等真实密钥
- `frontend/.env.local`：本机 API 地址
- `backend/data/`：SQLite 业务数据
- `backend/uploads/`：客户上传文件
- `runtime/`：一键启动器缓存与日志
- `private/`、`secrets/`：私人文档和密钥
- 原始产品架构 Word 文档
- Python 虚拟环境、Node.js 依赖和构建产物

提交前可执行以下检查：

```bash
git status --short
git ls-files | grep -E '(^|/)(\.env|data/|uploads/|private/|secrets/)'
```

第二条命令正常情况下不应输出任何内容。

## 首次上传

先登录 GitHub：

```bash
gh auth login
gh auth status
```

然后在项目根目录执行：

```bash
git init -b main
git add .
git commit -m "宫延楼门店超级 AI 系统 1.0"
gh repo create gyl-store-ai-system --private --source=. --remote=origin --push
```

建议先创建私有仓库。确认不包含企业内部信息后，再在 GitHub 设置中改为公开。

## 后续更新

```bash
git add .
git commit -m "描述本次更新"
git push
```

