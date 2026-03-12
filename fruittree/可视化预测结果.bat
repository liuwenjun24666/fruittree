@echo off
chcp 65001 >nul
echo ========================================
echo 预测结果可视化工具
echo ========================================
echo.

REM 激活conda环境
call conda activate randlanet
if errorlevel 1 (
    echo 错误: 无法激活conda环境
    pause
    exit /b 1
)

echo 此工具将预测结果投影回原始点云，生成可视化文件
echo.

REM 查找预测结果
echo 查找预测结果...
echo.

if not exist "test" (
    echo 错误: 未找到test文件夹
    echo 请先运行模型测试
    pause
    exit /b 1
)

set count=0
for /d %%d in (test\Log_*) do (
    if exist "%%d\val_preds" (
        set /a count+=1
        echo [!count!] %%~nxd
        for %%f in (%%d\val_preds\*.ply) do (
            echo     - %%~nxf
        )
    )
)

if %count%==0 (
    echo 未找到预测结果
    echo 请先运行模型测试
    pause
    exit /b 1
)

echo.
echo ========================================
echo 选择操作
echo ========================================
echo   1. 自动处理最新预测结果
echo   2. 手动指定文件
echo.

set /p choice="请选择 (1-2): "

if "%choice%"=="1" goto auto_process
if "%choice%"=="2" goto manual_process
echo 无效选择
pause
exit /b 1

:auto_process
echo.
echo ========================================
echo 自动处理最新预测结果
echo ========================================
echo.

REM 找到最新的预测结果
for /f "delims=" %%d in ('dir /b /ad /o-d test\Log_*') do (
    set "latest_log=%%d"
    goto :found_latest
)

:found_latest
echo 最新预测结果: %latest_log%
echo.

if not exist "test\%latest_log%\val_preds" (
    echo 错误: 未找到预测文件夹
    pause
    exit /b 1
)

REM 处理该文件夹中的所有预测文件
for %%f in (test\%latest_log%\val_preds\*.ply) do (
    set "pred_file=%%f"
    set "filename=%%~nxf"
    
    echo 处理: !filename!
    
    REM 查找对应的原始文件
    if exist "original_ply\!filename!" (
        set "original_file=original_ply\!filename!"
    ) else if exist "data\pointcloud_seg\!filename!" (
        set "original_file=data\pointcloud_seg\!filename!"
    ) else (
        echo   ✗ 未找到原始文件: !filename!
        echo.
        goto :next_file
    )
    
    REM 生成输出文件名
    set "output_file=test\%latest_log%\val_preds\!filename:~0,-4!_visual.ply"
    
    echo   原始文件: !original_file!
    echo   预测文件: !pred_file!
    echo   输出文件: !output_file!
    echo.
    
    python 投影预测结果.py --original "!original_file!" --prediction "!pred_file!" --output "!output_file!"
    
    echo.
    
    :next_file
)

echo.
echo ========================================
echo 处理完成！
echo ========================================
echo.
echo 可视化文件保存在: test\%latest_log%\val_preds\*_visual.ply
echo.
echo 使用CloudCompare打开查看:
echo   - pred字段: 预测标签
echo   - label字段: 真实标签
echo.
pause
exit /b 0

:manual_process
echo.
echo ========================================
echo 手动指定文件
echo ========================================
echo.

echo 可用的预测结果:
echo.
for /d %%d in (test\Log_*) do (
    if exist "%%d\val_preds" (
        echo %%~nxd
        for %%f in (%%d\val_preds\*.ply) do (
            echo   - %%~nxf
        )
    )
)

echo.
set /p pred_path="请输入预测文件路径（例如: test\Log_xxx\val_preds\sfm1_seg.ply）: "

if not exist "%pred_path%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

REM 提取文件名
for %%f in ("%pred_path%") do set "filename=%%~nxf"

echo.
echo 查找原始文件: %filename%

if exist "original_ply\%filename%" (
    set "original_file=original_ply\%filename%"
    echo   ✓ 找到: original_ply\%filename%
) else if exist "data\pointcloud_seg\%filename%" (
    set "original_file=data\pointcloud_seg\%filename%"
    echo   ✓ 找到: data\pointcloud_seg\%filename%
) else (
    echo   ✗ 未找到原始文件
    echo.
    set /p original_file="请手动输入原始文件路径: "
    if not exist "!original_file!" (
        echo 错误: 文件不存在
        pause
        exit /b 1
    )
)

REM 生成输出文件名
for %%f in ("%pred_path%") do set "output_file=%%~dpnf_visual.ply"

echo.
echo 配置:
echo   原始文件: %original_file%
echo   预测文件: %pred_path%
echo   输出文件: %output_file%
echo.

set /p confirm="确认处理？(Y/N): "
if /i not "%confirm%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
python 投影预测结果.py --original "%original_file%" --prediction "%pred_path%" --output "%output_file%"

echo.
echo ========================================
echo 处理完成！
echo ========================================
echo.
echo 输出文件: %output_file%
echo.
pause
exit /b 0

