#!/usr/bin/env bash
set -euo pipefail

gyl_frontend_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$gyl_frontend_dir"

if [[ ! -d node_modules ]]; then
  echo "正在安装前端依赖…"
  npm install
fi

if [[ ! -f .env.local ]]; then
  cp .env.example .env.local
fi

echo "前端地址：http://localhost:3000"
npm run dev

