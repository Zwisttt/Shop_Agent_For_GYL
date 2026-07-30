#!/usr/bin/env python3
"""Stop local listeners owned by the GYL development services."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import urllib.error
import urllib.request


SERVICES = {
    3000: ("http://127.0.0.1:3000", "宫延楼"),
    8000: ("http://127.0.0.1:8000/api/health", '"status":"ok"'),
}


def is_gyl_service(url: str, expected_text: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1.5) as response:
            body = response.read().decode("utf-8", errors="ignore")
            return response.status == 200 and expected_text in body
    except (OSError, urllib.error.URLError):
        return False


def unix_pids(port: int) -> set[int]:
    result = subprocess.run(
        ["lsof", "-tiTCP:%d" % port, "-sTCP:LISTEN"],
        capture_output=True,
        text=True,
    )
    return {int(value) for value in result.stdout.split() if value.isdigit()}


def windows_pids(port: int) -> set[int]:
    result = subprocess.run(
        ["netstat", "-ano", "-p", "tcp"],
        capture_output=True,
        text=True,
    )
    pids: set[int] = set()
    marker = f":{port}"
    for line in result.stdout.splitlines():
        if marker not in line or "LISTENING" not in line.upper():
            continue
        value = line.split()[-1]
        if value.isdigit():
            pids.add(int(value))
    return pids


def main() -> int:
    found: set[int] = set()
    skipped: list[int] = []
    for port, (url, expected_text) in SERVICES.items():
        pids = windows_pids(port) if os.name == "nt" else unix_pids(port)
        if pids and not is_gyl_service(url, expected_text):
            skipped.append(port)
            continue
        found.update(pids)
    for port in skipped:
        print(f"端口 {port} 由其他软件占用，未停止该进程。", file=sys.stderr)
    if not found:
        print("没有检测到正在运行的本地服务。")
        return 0
    for pid in sorted(found):
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                )
            else:
                os.kill(pid, signal.SIGTERM)
            print(f"已停止进程 {pid}")
        except (OSError, PermissionError) as error:
            print(f"无法停止进程 {pid}：{error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
