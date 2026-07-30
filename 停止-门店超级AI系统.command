#!/bin/bash
set -e

gyl_root_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$gyl_root_dir"

if command -v python3 >/dev/null 2>&1; then
  python3 "$gyl_root_dir/scripts/stop_services.py"
else
  for gyl_port in 3000 8000; do
    if [[ "$gyl_port" == 3000 ]]; then
      curl -fsS --max-time 2 http://127.0.0.1:3000 | grep -q "宫延楼" || continue
    else
      curl -fsS --max-time 2 http://127.0.0.1:8000/api/health | grep -q '"status":"ok"' || continue
    fi
    gyl_pid="$(lsof -tiTCP:"$gyl_port" -sTCP:LISTEN 2>/dev/null || true)"
    if [[ -n "$gyl_pid" ]]; then
      kill "$gyl_pid"
    fi
  done
  echo "服务已停止。"
fi

read -r -p "按回车键关闭窗口…"
