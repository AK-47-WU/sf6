@echo off
chcp 65001 >nul
title 街霸6攻略 - Web 服务
cd /d "%~dp0"

echo ====================================
echo   街霸6 角色攻略查阅器 - Web 服务
echo ====================================
echo.

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

REM 检查 Flask
python -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 正在安装 Flask...
    pip install flask>=3.0
    echo.
)

echo 正在启动服务...
echo 启动后请访问: http://localhost:5000
echo.
python server\app.py
pause
