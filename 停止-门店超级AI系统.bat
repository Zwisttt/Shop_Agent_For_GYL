@echo off
chcp 65001 >nul
set "GYL_ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%GYL_ROOT%scripts\windows\stop.ps1"
pause

