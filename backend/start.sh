#!/usr/bin/env bash
set -euo pipefail

gyl_backend_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$gyl_backend_dir"

if [[ ! -d .venv ]]; then
  echo "正在创建 Python 虚拟环境…"
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import fastapi, uvicorn, dotenv" >/dev/null 2>&1; then
  echo "正在安装后端依赖…"
  .venv/bin/python -m pip install -r requirements.txt
fi

echo "API 地址：http://127.0.0.1:8000"
echo "API 文档：http://127.0.0.1:8000/docs"
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
