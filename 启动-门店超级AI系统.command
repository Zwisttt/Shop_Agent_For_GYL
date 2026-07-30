#!/bin/bash
set -e

gyl_root_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$gyl_root_dir"

clear
echo "=========================================================="
echo " 宫延楼 · 门店超级 AI 系统（macOS）"
echo "=========================================================="

ensure_homebrew() {
  if command -v brew >/dev/null 2>&1; then
    return
  fi
  echo ""
  echo "未检测到 Homebrew，正在安装系统组件管理器…"
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  if [[ -x /opt/homebrew/bin/brew ]]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -x /usr/local/bin/brew ]]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
}

python_ready=false
if command -v python3 >/dev/null 2>&1; then
  if python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
    python_ready=true
  fi
fi
if [[ "$python_ready" != true ]]; then
  ensure_homebrew
  echo "正在安装 Python…"
  brew install python@3.13
  export PATH="$(brew --prefix python@3.13)/libexec/bin:$(brew --prefix python@3.13)/bin:$PATH"
fi

node_ready=false
if command -v node >/dev/null 2>&1; then
  if node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22||(a===22&&b>=13)?0:1)' >/dev/null 2>&1; then
    node_ready=true
  fi
fi
if [[ "$node_ready" != true ]]; then
  ensure_homebrew
  echo "正在安装 Node.js…"
  brew install node
  export PATH="$(brew --prefix node)/bin:$PATH"
fi

exec python3 "$gyl_root_dir/scripts/launcher.py"
