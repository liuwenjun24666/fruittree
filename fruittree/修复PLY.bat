@echo off
chcp 65001 >nul
echo ========================================
echo PLY文件修复工具
echo ========================================
echo.

REM 激活conda环境
call conda activate randlanet
if errorlevel 1 (
    echo 错误: 无法激活conda环境
    pause
    exit /b 1
)

echo 选择修复模式:
echo   1. 删除包含NaN的点（推荐）
echo   2. 将NaN填充为0（果实类）
echo   3. 将NaN填充为1（果树类）
echo   4. 将NaN填充为2（背景类）
echo.

set /p choice="请选择 (1-4): "

if "%choice%"=="1" (
    echo.
    echo 使用模式: 删除NaN点
    python fix_ply.py --mode remove
) else if "%choice%"=="2" (
    echo.
    echo 使用模式: 填充NaN为0（果实）
    python fix_ply.py --mode fill --fill-value 0
) else if "%choice%"=="3" (
    echo.
    echo 使用模式: 填充NaN为1（果树）
    python fix_ply.py --mode fill --fill-value 1
) else if "%choice%"=="4" (
    echo.
    echo 使用模式: 填充NaN为2（背景）
    python fix_ply.py --mode fill --fill-value 2
) else (
    echo 无效选择
    pause
    exit /b 1
)

echo.
echo ========================================
echo 修复完成！
echo ========================================
echo.
echo 建议: 运行 analyze_dataset.py 重新分析数据集
echo.
pause




















