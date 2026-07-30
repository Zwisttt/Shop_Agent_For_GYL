# 宫延楼门店超级 AI 系统后端

基于 FastAPI 和 SQLite 的独立后端项目。

## 启动

```bash
./start.sh
```

或手动执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

启动后可访问：

- API：http://127.0.0.1:8000
- Swagger 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/health

SQLite 数据库位于 `data/gyl.db`，首次启动会自动创建并写入演示数据。

## 验证

后端运行时，在另一个终端执行：

```bash
.venv/bin/python smoke_test.py
```
