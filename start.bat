@echo off
echo ========================================
echo   Reasonix Agent Monitor
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查依赖是否安装
echo 正在检查依赖...
pip show pystray >nul 2>&1
if errorlevel 1 (
    echo 正在安装依赖...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo 错误: 依赖安装失败
        pause
        exit /b 1
    )
)

echo.
echo 启动 Reasonix Agent Monitor...
echo 提示: 应用将在系统托盘运行，右键点击图标可查看详细信息
echo.

REM 运行应用
python main.py

pause
