@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo 可视化预测结果（简化版）
echo ========================================
echo.

REM 激活环境
call conda activate randlanet

REM 查找最新的测试结果
echo 查找测试结果...
set "latest_test="
for /f "delims=" %%d in ('dir /b /ad /o-d test\Log_* 2^>nul') do (
    set "latest_test=%%d"
    goto :found
)

:found
if not defined latest_test (
    echo ❌ 未找到测试结果
    echo 请先运行模型测试
    pause
    exit /b 1
)

echo ✓ 找到测试结果: %latest_test%
echo.

REM 列出预测文件
set "pred_dir=test\%latest_test%\val_preds"
if not exist "%pred_dir%" (
    echo ❌ 预测文件夹不存在: %pred_dir%
    pause
    exit /b 1
)

echo 【预测文件】
echo ────────────────────────────────────────
dir /b "%pred_dir%\*.ply"
echo ────────────────────────────────────────
echo.

REM 检查是否已有可视化文件
set "has_visual=0"
for %%f in ("%pred_dir%\*_visual.ply") do (
    set "has_visual=1"
    echo ✓ 已存在可视化文件: %%~nxf
)

if %has_visual%==1 (
    echo.
    set /p open="是否打开可视化文件？(Y/N): "
    if /i "!open!"=="Y" (
        explorer "%pred_dir%"
    )
    pause
    exit /b 0
)

echo.
echo ⚠️  未找到可视化文件
echo 需要将预测结果投影到原始点云
echo.

REM 查找预测文件
set "pred_file="
for %%f in ("%pred_dir%\sfm*_seg.ply") do (
    set "pred_file=%%f"
    set "filename=%%~nf"
    goto :found_pred
)

:found_pred
if not defined pred_file (
    echo ❌ 未找到预测文件
    pause
    exit /b 1
)

echo 预测文件: %filename%.ply
echo.

REM 查找原始文件
set "original_file="
if exist "original_ply\%filename%.ply" (
    set "original_file=original_ply\%filename%.ply"
) else if exist "data\pointcloud_seg\%filename%.ply" (
    set "original_file=data\pointcloud_seg\%filename%.ply"
) else (
    echo ❌ 未找到原始文件: %filename%.ply
    echo 请确保文件在以下位置之一:
    echo   - original_ply\%filename%.ply
    echo   - data\pointcloud_seg\%filename%.ply
    pause
    exit /b 1
)

echo 原始文件: %original_file%
echo.

set "output_file=%pred_dir%\%filename%_visual.ply"

echo ========================================
echo 生成可视化文件
echo ========================================
echo.
echo 正在投影预测结果到原始点云...
echo.

python 投影预测结果.py --original "%original_file%" --prediction "%pred_file%" --output "%output_file%"

if errorlevel 1 (
    echo.
    echo ❌ 可视化生成失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✓ 可视化文件已生成
echo ========================================
echo.
echo 文件位置: %output_file%
echo.
echo 【查看方式】
echo 1. 使用CloudCompare打开
echo 2. 使用文件管理器查看
echo.
set /p choice="请选择 (1/2): "

if "%choice%"=="1" (
    where CloudCompare >nul 2>&1
    if errorlevel 1 (
        echo CloudCompare未安装，打开文件夹
        explorer "%pred_dir%"
    ) else (
        start CloudCompare "%output_file%"
    )
) else (
    explorer "%pred_dir%"
)

pause



