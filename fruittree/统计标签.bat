@echo off
chcp 65001 >nul
echo ========================================
echo 点云标签统计工具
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

echo 请选择:
echo   1. 分析单个文件（输入路径）
echo   2. 分析data\pointcloud_seg文件夹
echo   3. 分析original_ply文件夹
echo   4. 分析test预测结果
echo   5. 对比预测结果和真实标签
echo.

set /p choice="请选择 (1-5): "

if "%choice%"=="1" goto single_file
if "%choice%"=="2" goto data_folder
if "%choice%"=="3" goto original_folder
if "%choice%"=="4" goto test_results
if "%choice%"=="5" goto compare_results
echo 无效选择
pause
exit /b 1

:single_file
echo.
echo ========================================
echo 分析单个文件
echo ========================================
echo.
echo 请输入PLY文件路径
echo 例如: data\pointcloud_seg\sfm1_seg.ply
echo.

set /p file_path="文件路径: "

if not exist "%file_path%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
python 统计标签.py "%file_path%"

pause
exit /b 0

:data_folder
echo.
echo ========================================
echo 分析data\pointcloud_seg文件夹
echo ========================================
echo.

python 统计标签.py --folder data\pointcloud_seg

pause
exit /b 0

:original_folder
echo.
echo ========================================
echo 分析original_ply文件夹
echo ========================================
echo.

python 统计标签.py --folder original_ply

pause
exit /b 0

:test_results
echo.
echo ========================================
echo 分析test预测结果
echo ========================================
echo.

REM 找到最新的测试结果
for /f "delims=" %%d in ('dir /b /ad /o-d test\Log_*') do (
    set "latest_log=%%d"
    goto :found_log
)

:found_log
echo 最新测试结果: %latest_log%
echo.

python 统计标签.py --folder test\%latest_log%\val_preds

pause
exit /b 0

:compare_results
echo.
echo ========================================
echo 对比预测结果和真实标签
echo ========================================
echo.

REM 找到最新的测试结果
for /f "delims=" %%d in ('dir /b /ad /o-d test\Log_*') do (
    set "latest_log=%%d"
    goto :found_log2
)

:found_log2
echo 最新测试结果: %latest_log%
echo.

if not exist "test\%latest_log%\val_preds" (
    echo 错误: 未找到预测结果
    pause
    exit /b 1
)

echo 可用的预测文件:
echo.
set count=0
for %%f in (test\%latest_log%\val_preds\*_visual.ply) do (
    set /a count+=1
    echo [!count!] %%~nxf
)

if %count%==0 (
    echo 未找到可视化文件
    echo 请先运行: 可视化预测结果.bat
    pause
    exit /b 1
)

echo.
set /p filename="请输入文件名: "

if not exist "test\%latest_log%\val_preds\%filename%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
echo ========================================
echo 预测结果统计
echo ========================================

python 统计标签.py "test\%latest_log%\val_preds\%filename%"

REM 查找对应的真实标签文件
set "base_name=%filename:_visual=%"

if exist "original_ply\%base_name%" (
    echo.
    echo ========================================
    echo 真实标签统计
    echo ========================================
    
    python 统计标签.py "original_ply\%base_name%"
) else if exist "data\pointcloud_seg\%base_name%" (
    echo.
    echo ========================================
    echo 真实标签统计
    echo ========================================
    
    python 统计标签.py "data\pointcloud_seg\%base_name%"
)

pause
exit /b 0

