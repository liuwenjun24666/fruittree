@echo off
chcp 65001 >nul
echo ========================================
echo PLY格式转换工具（改进版）
echo ========================================
echo.

REM 激活conda环境
call conda activate randlanet
if errorlevel 1 (
    echo 错误: 无法激活conda环境
    pause
    exit /b 1
)

REM 创建输出目录
if not exist "data\pointcloud_seg_ascii" (
    mkdir "data\pointcloud_seg_ascii"
    echo ✓ 创建输出目录: data\pointcloud_seg_ascii
    echo.
)

echo 请选择操作:
echo   1. 输入完整路径转换
echo   2. 从data\pointcloud_seg选择文件
echo   3. 从original_ply选择文件
echo   4. 从test预测结果选择文件
echo   5. 预览模式（仅100个点）
echo.

set /p choice="请选择 (1-5): "

if "%choice%"=="1" goto input_path
if "%choice%"=="2" goto from_data
if "%choice%"=="3" goto from_original
if "%choice%"=="4" goto from_test
if "%choice%"=="5" goto preview_mode
echo 无效选择
pause
exit /b 1

:input_path
echo.
echo ========================================
echo 输入完整路径转换
echo ========================================
echo.
echo 请输入PLY文件的完整路径
echo 例如: C:\Users\xxx\Desktop\test.ply
echo 或相对路径: data\pointcloud_seg\sfm1_seg.ply
echo.

set /p input_file="文件路径: "

if not exist "%input_file%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
set /p output_file="输出文件路径（留空则自动生成）: "

if "%output_file%"=="" (
    for %%f in ("%input_file%") do set "output_file=data\pointcloud_seg_ascii\%%~nf_ascii.ply"
)

echo.
echo 转换配置:
echo   输入: %input_file%
echo   输出: %output_file%
echo.

set /p confirm="确认转换？(Y/N): "
if /i not "%confirm%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
python PLY转ASCII格式.py "%input_file%" -o "%output_file%"

if errorlevel 1 (
    echo.
    echo 转换失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo 转换完成！
echo ========================================
echo.
echo 输出文件: %output_file%
echo.

set /p open="是否用记事本打开？(Y/N): "
if /i "%open%"=="Y" (
    notepad "%output_file%"
)

pause
exit /b 0

:from_data
echo.
echo ========================================
echo 从data\pointcloud_seg选择文件
echo ========================================
echo.

if not exist "data\pointcloud_seg" (
    echo 错误: 文件夹不存在
    pause
    exit /b 1
)

echo 可用的PLY文件:
echo.
set count=0
for %%f in (data\pointcloud_seg\*.ply) do (
    set /a count+=1
    echo [!count!] %%~nxf
)

if %count%==0 (
    echo 未找到PLY文件
    pause
    exit /b 1
)

echo.
set /p filename="请输入文件名（例如: sfm1_seg.ply）: "

if not exist "data\pointcloud_seg\%filename%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
echo 正在转换 %filename% ...
python PLY转ASCII格式.py "data\pointcloud_seg\%filename%" -o "data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply"

if errorlevel 1 (
    echo.
    echo 转换失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo 转换完成！
echo ========================================
echo.
echo 输出文件: data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply
echo.
pause
exit /b 0

:from_original
echo.
echo ========================================
echo 从original_ply选择文件
echo ========================================
echo.

if not exist "original_ply" (
    echo 错误: 文件夹不存在
    pause
    exit /b 1
)

echo 可用的PLY文件:
echo.
set count=0
for %%f in (original_ply\*.ply) do (
    set /a count+=1
    echo [!count!] %%~nxf
)

if %count%==0 (
    echo 未找到PLY文件
    pause
    exit /b 1
)

echo.
set /p filename="请输入文件名（例如: sfm1_seg.ply）: "

if not exist "original_ply\%filename%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
echo 正在转换 %filename% ...
python PLY转ASCII格式.py "original_ply\%filename%" -o "data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply"

if errorlevel 1 (
    echo.
    echo 转换失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo 转换完成！
echo ========================================
echo.
echo 输出文件: data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply
echo.
pause
exit /b 0

:from_test
echo.
echo ========================================
echo 从test预测结果选择文件
echo ========================================
echo.

if not exist "test" (
    echo 错误: test文件夹不存在
    pause
    exit /b 1
)

REM 找到最新的测试结果
for /f "delims=" %%d in ('dir /b /ad /o-d test\Log_*') do (
    set "latest_log=%%d"
    goto :found_log
)

:found_log
echo 最新测试结果: %latest_log%
echo.

if not exist "test\%latest_log%\val_preds" (
    echo 错误: 未找到预测结果文件夹
    pause
    exit /b 1
)

echo 可用的PLY文件:
echo.
set count=0
for %%f in (test\%latest_log%\val_preds\*.ply) do (
    set /a count+=1
    echo [!count!] %%~nxf
)

if %count%==0 (
    echo 未找到PLY文件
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
echo 正在转换 %filename% ...
python PLY转ASCII格式.py "test\%latest_log%\val_preds\%filename%" -o "data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply"

if errorlevel 1 (
    echo.
    echo 转换失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo 转换完成！
echo ========================================
echo.
echo 输出文件: data\pointcloud_seg_ascii\%filename:~0,-4%_ascii.ply
echo.
pause
exit /b 0

:preview_mode
echo.
echo ========================================
echo 预览模式（仅100个点）
echo ========================================
echo.
echo 请输入PLY文件路径
echo 例如: data\pointcloud_seg\sfm1_seg.ply
echo.

set /p input_file="文件路径: "

if not exist "%input_file%" (
    echo 错误: 文件不存在
    pause
    exit /b 1
)

echo.
echo 正在生成预览文件（前100个点）...
python PLY转ASCII格式.py "%input_file%" -o "data\pointcloud_seg_ascii\preview_100.ply" --max-points 100

if errorlevel 1 (
    echo.
    echo 转换失败！
    pause
    exit /b 1
)

echo.
echo ========================================
echo 预览文件生成完成！
echo ========================================
echo.
echo 输出文件: data\pointcloud_seg_ascii\preview_100.ply
echo.

set /p open="是否用记事本打开？(Y/N): "
if /i "%open%"=="Y" (
    notepad "data\pointcloud_seg_ascii\preview_100.ply"
)

pause
exit /b 0
