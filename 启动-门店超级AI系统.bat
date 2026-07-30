@echo off
chcp 65001 >nul
set "GYL_ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%GYL_ROOT%scripts\windows\start.ps1"
if errorlevel 1 pause

