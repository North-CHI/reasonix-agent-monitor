@echo off
echo ========================================
echo   Reasonix Agent Monitor - 安装向导
echo ========================================
echo.

REM 检查 Python 是否安装
echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python
    echo.
    echo 请访问 https://www.python.org/downloads/ 下载并安装 Python 3.8+
    echo 安装时请勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo 找到 Python %PYTHON_VERSION%

REM 检查 pip 是否可用
echo [2/4] 检查 pip...
pip --version >nul 2>&1
if errorlevel 1 (
    echo 错误: pip 不可用
    echo 请重新安装 Python 并确保包含 pip
    pause
    exit /b 1
)
echo pip 可用

REM 安装依赖
echo [3/4] 安装依赖包...
echo 正在安装 pystray, Pillow, psutil...
pip install -r requirements.txt
if errorlevel 1 (
    echo 错误: 依赖安装失败
    echo 请检查网络连接或使用国内镜像:
    echo pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    pause
    exit /b 1
)
echo 依赖安装完成

REM 生成图标
echo [4/4] 生成应用图标...
python create_icon.py
if errorlevel 1 (
    echo 警告: 图标生成失败，应用仍可运行
)

echo.
echo ========================================
echo   安装完成！
echo ========================================
echo.
echo 启动方式:
echo   1. 双击 start.bat
echo   2. 或运行: python main.py
echo.
echo 应用将在系统托盘运行:
echo   - 右键点击图标可查看 session 状态
echo   - 左键点击图标可查看详情
echo   - 图标颜色表示状态:
echo     绿色 = 所有 session 空闲
echo     黄色 = 有 session 正在思考
echo     红色 = 有 session 出错
echo     灰色 = 无活跃 session
echo.

pause
