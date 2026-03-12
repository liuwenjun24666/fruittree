@echo off
chcp 65001 >nul
echo ========================================
echo 查看预测结果
echo ========================================
echo.

REM 查找最新的测试结果
for /f "delims=" %%i in ('dir /b /ad /o-d test\Log_*') do (
    set LATEST_TEST=%%i
    goto :found
)

:found
if not defined LATEST_TEST (
    echo ❌ 未找到测试结果
    pause
    exit /b 1
)

echo 最新测试: %LATEST_TEST%
echo.

set PRED_DIR=test\%LATEST_TEST%\val_preds

if not exist "%PRED_DIR%" (
    echo ❌ 预测文件夹不存在: %PRED_DIR%
    pause
    exit /b 1
)

echo 【预测文件】
echo ────────────────────────────────────────
dir /b "%PRED_DIR%\*.ply"
echo ────────────────────────────────────────
echo.

echo 【可视化选项】
echo 1. 使用CloudCompare查看（推荐）
echo 2. 使用Python脚本查看
echo 3. 复制到data文件夹方便查看
echo.
set /p choice="请选择 (1-3): "

if "%choice%"=="1" goto CLOUDCOMPARE
if "%choice%"=="2" goto PYTHON
if "%choice%"=="3" goto COPY

:CLOUDCOMPARE
echo.
echo 正在启动CloudCompare...
echo.
echo 文件位置: %cd%\%PRED_DIR%
echo.
echo 【查看说明】
echo ────────────────────────────────────────
echo 1. 打开 *_visual.ply 文件（带颜色）
echo 2. 颜色含义:
echo    - 红色: 果实
echo    - 绿色: 果树
echo    - 蓝色: 背景
echo.
echo 3. 对比原始文件和预测结果
echo ────────────────────────────────────────
echo.

REM 尝试启动CloudCompare
where CloudCompare >nul 2>&1
if %errorlevel% equ 0 (
    start CloudCompare "%PRED_DIR%\*_visual.ply"
) else (
    echo ⚠️  未找到CloudCompare
    echo 请手动打开: %cd%\%PRED_DIR%
    explorer "%PRED_DIR%"
)
pause
exit /b 0

:PYTHON
echo.
echo 使用Python可视化...
call conda activate randlanet
python visualize_simple.py --file "%PRED_DIR%\*_visual.ply"
pause
exit /b 0

:COPY
echo.
echo 复制预测结果到 data\prediction...
mkdir data\prediction 2>nul
copy "%PRED_DIR%\*.ply" data\prediction\ >nul
echo ✓ 已复制到: data\prediction
echo.
explorer data\prediction
pause
exit /b 0



