@echo off
chcp 65001 >nul
echo ========================================
echo 点云可视化工具
echo ========================================
echo.

REM 激活conda环境
call conda activate randlanet
if errorlevel 1 (
    echo 错误: 无法激活conda环境
    pause
    exit /b 1
)

echo ✓ 环境已激活
echo.

echo 启动可视化工具...
echo.

python visualize_simple.py

pause

