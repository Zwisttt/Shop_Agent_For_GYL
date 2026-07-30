#!/usr/bin/env python3
"""Cross-platform local launcher for the GYL Store AI system."""

from __future__ import annotations

import argparse
import atexit
import hashlib
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
RUNTIME = ROOT / "runtime"
PROCESSES: list[subprocess.Popen] = []
SHUTTING_DOWN = False


def heading(message: str) -> None:
    print(f"\n{'=' * 58}\n{message}\n{'=' * 58}", flush=True)


def run(command: list[str], cwd: Path | None = None) -> None:
    print(f"→ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_private_config() -> None:
    backend_env = BACKEND / ".env"
    if not backend_env.exists():
        backend_env.write_text(
            "\n".join(
                [
                    "# 本文件由一键启动器生成，已被 Git 忽略",
                    "GYL_DATABASE_PATH=./data/gyl.db",
                    f"GYL_TOKEN_SECRET={secrets.token_hex(32)}",
                    "GYL_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000",
                    "GYL_AI_MODE=mock",
                    "GYL_AI_API_KEY=",
                    "GYL_ASR_API_KEY=",
                    "GYL_OSS_ACCESS_KEY_ID=",
                    "GYL_OSS_ACCESS_KEY_SECRET=",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        print("✓ 已生成后端私密配置 backend/.env", flush=True)

    frontend_env = FRONTEND / ".env.local"
    if not frontend_env.exists():
        frontend_env.write_text(
            "NEXT_PUBLIC_API_URL=http://127.0.0.1:8000\n",
            encoding="utf-8",
        )
        print("✓ 已生成前端本地配置 frontend/.env.local", flush=True)


def venv_python() -> Path:
    if os.name == "nt":
        return BACKEND / ".venv" / "Scripts" / "python.exe"
    return BACKEND / ".venv" / "bin" / "python"


def ensure_backend_dependencies() -> Path:
    python = venv_python()
    if not python.exists():
        heading("首次运行：创建 Python 环境")
        run([sys.executable, "-m", "venv", str(BACKEND / ".venv")])

    requirements = BACKEND / "requirements.txt"
    stamp = BACKEND / ".venv" / ".requirements.sha256"
    current_hash = file_hash(requirements)
    needs_install = not stamp.exists() or stamp.read_text(encoding="utf-8") != current_hash
    if not needs_install:
        probe = subprocess.run(
            [str(python), "-c", "import fastapi, uvicorn, dotenv"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        needs_install = probe.returncode != 0

    if needs_install:
        heading("首次运行：安装或更新后端组件")
        run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-r",
                str(requirements),
            ],
            cwd=BACKEND,
        )
        stamp.write_text(current_hash, encoding="utf-8")
    else:
        print("✓ Python 后端组件已就绪", flush=True)
    return python


def npm_command() -> str:
    command = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not command:
        raise RuntimeError("未找到 npm。请重新运行系统启动入口以安装 Node.js。")
    return command


def ensure_frontend_dependencies() -> str:
    npm = npm_command()
    lockfile = FRONTEND / "package-lock.json"
    current_hash = file_hash(lockfile)
    stamp = RUNTIME / ".frontend-deps.sha256"
    needs_install = (
        not (FRONTEND / "node_modules").is_dir()
        or not stamp.exists()
        or stamp.read_text(encoding="utf-8") != current_hash
    )
    if needs_install:
        heading("首次运行：安装或更新前端组件")
        run([npm, "ci", "--no-audit", "--no-fund"], cwd=FRONTEND)
        stamp.write_text(current_hash, encoding="utf-8")
    else:
        print("✓ Node.js 前端组件已就绪", flush=True)
    return npm


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            return True
    except OSError:
        return False


def url_ready(url: str, expected_text: str | None = None) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1.2) as response:
            body = response.read().decode("utf-8", errors="ignore")
            return response.status == 200 and (
                expected_text is None or expected_text in body
            )
    except (OSError, urllib.error.URLError):
        return False


def wait_for_service(
    process: subprocess.Popen | None,
    url: str,
    label: str,
    expected_text: str | None = None,
    timeout: int = 90,
) -> None:
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        if url_ready(url, expected_text):
            print(f"✓ {label}已就绪", flush=True)
            return
        if process is not None and process.poll() is not None:
            raise RuntimeError(f"{label}启动失败，退出码：{process.returncode}")
        time.sleep(0.5)
    raise RuntimeError(f"{label}在 {timeout} 秒内未能启动")


def spawn(command: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen:
    options: dict[str, object] = {}
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    return subprocess.Popen(command, cwd=cwd, env=env, **options)


def start_services(python: Path, npm: str) -> None:
    backend_process: subprocess.Popen | None = None
    frontend_process: subprocess.Popen | None = None

    if port_open(8000):
        if not url_ready("http://127.0.0.1:8000/api/health", '"status":"ok"'):
            raise RuntimeError("8000 端口已被其他软件占用，请先关闭该软件。")
        print("✓ 检测到后端已经运行，将直接复用", flush=True)
    else:
        backend_env = os.environ.copy()
        backend_env["PYTHONUNBUFFERED"] = "1"
        backend_process = spawn(
            [
                str(python),
                "-m",
                "uvicorn",
                "main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=BACKEND,
            env=backend_env,
        )
        PROCESSES.append(backend_process)

    wait_for_service(
        backend_process,
        "http://127.0.0.1:8000/api/health",
        "后端 API",
        '"status":"ok"',
    )

    if port_open(3000):
        if not url_ready("http://127.0.0.1:3000", "宫延楼"):
            raise RuntimeError("3000 端口已被其他软件占用，请先关闭该软件。")
        print("✓ 检测到前端已经运行，将直接复用", flush=True)
    else:
        frontend_process = spawn(
            [npm, "run", "dev"],
            cwd=FRONTEND,
            env=os.environ.copy(),
        )
        PROCESSES.append(frontend_process)

    wait_for_service(
        frontend_process,
        "http://127.0.0.1:3000",
        "门店超级 AI 系统",
        "宫延楼",
    )


def terminate_process_tree(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except ProcessLookupError:
        return


def kill_process_tree(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        terminate_process_tree(process)
        return
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
    except ProcessLookupError:
        return


def shutdown() -> None:
    global SHUTTING_DOWN
    if SHUTTING_DOWN:
        return
    SHUTTING_DOWN = True
    if PROCESSES:
        print("\n正在停止本次启动的服务…", flush=True)
    for process in reversed(PROCESSES):
        terminate_process_tree(process)
    deadline = time.monotonic() + 5
    for process in reversed(PROCESSES):
        if process.poll() is not None:
            continue
        try:
            process.wait(timeout=max(0.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            kill_process_tree(process)
    if PROCESSES:
        print("✓ 服务已停止", flush=True)


def handle_signal(_signum, _frame) -> None:
    shutdown()
    raise SystemExit(0)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch the GYL Store AI system.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Start both services, verify readiness, then stop them.",
    )
    return parser.parse_args()


def main(smoke_test: bool = False) -> int:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, handle_signal)
    atexit.register(shutdown)

    heading("宫延楼 · 门店超级 AI 系统")
    ensure_private_config()
    python = ensure_backend_dependencies()
    npm = ensure_frontend_dependencies()
    heading("启动本地服务")
    start_services(python, npm)

    if not smoke_test:
        webbrowser.open("http://localhost:3000")
    print("\n系统地址：http://localhost:3000", flush=True)
    print("接口文档：http://127.0.0.1:8000/docs", flush=True)

    if smoke_test:
        print("\n✓ 前后端 Windows 启动冒烟测试通过", flush=True)
        return 0

    if not PROCESSES:
        print("\n服务原本就在运行，已为你打开浏览器。", flush=True)
        return 0

    print("\n保持此窗口打开。按 Control+C 可同时停止本次启动的服务。", flush=True)
    while True:
        for process in PROCESSES:
            if process.poll() is not None:
                raise RuntimeError(
                    f"有服务意外退出，退出码：{process.returncode}"
                )
        time.sleep(1)


if __name__ == "__main__":
    try:
        arguments = parse_args()
        raise SystemExit(main(smoke_test=arguments.smoke_test))
    except KeyboardInterrupt:
        shutdown()
        raise SystemExit(0)
    except Exception as error:
        print(f"\n启动失败：{error}", file=sys.stderr, flush=True)
        shutdown()
        if sys.stdin.isatty():
            input("\n按回车键关闭窗口…")
        raise SystemExit(1)
