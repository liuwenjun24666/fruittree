@echo off
REM NOTE: This batch is written to be CMD-safe (no delayed expansion, minimal parentheses).
REM It works in CPU mode only ( --gpu -1 ) to avoid local GPU issues.
chcp 65001 >nul
setlocal EnableExtensions EnableDelayedExpansion

echo ========================================
echo 模型测试和预测工具（CPU安全版）
echo ========================================
echo.

REM Activate conda env
call conda activate randlanet
if errorlevel 1 (
  echo [ERROR] 无法激活conda环境: randlanet
  pause
  exit /b 1
)

REM Check results folder
if not exist "results" (
  echo [ERROR] 未找到 results 文件夹，请先训练模型
  pause
  exit /b 1
)

echo 可用的模型目录（results\Log_*）:
for /d %%d in (results\Log_*) do echo   - %%~nxd
echo.

echo 请选择:
echo   1. 自动测试（使用最新模型）
echo   2. 手动指定模型路径（snap-xxxx）
echo   3. 退出
echo.
set /p choice="请选择 (1-3): "
set "choice=%choice: =%"

if "%choice%"=="1" goto AUTO
if "%choice%"=="2" goto MANUAL
if "%choice%"=="3" goto END
echo [ERROR] 无效选择
pause
goto END

:AUTO
call :PICK_TEST_TREE
if errorlevel 1 (
  echo [ERROR] 测试集选择失败
  pause
  goto END
)
echo [DEBUG] 已选择 test_tree=%test_tree%
set /p num_votes="请输入投票次数（10-200）[默认:100]: "
if "%num_votes%"=="" set num_votes=100

REM Find latest Log_* folder under results
set "LATEST_LOG="
for /f "delims=" %%d in ('dir /b /ad /o-d results\Log_* 2^>nul') do (
  set "LATEST_LOG=%%d"
  goto GOT_LATEST_LOG
)
:GOT_LATEST_LOG
if "%LATEST_LOG%"=="" (
  echo [ERROR] 未找到 results\Log_* 训练结果
  pause
  goto END
)

REM Find latest snap-*.meta under latest log
set "LATEST_SNAP="
for /f "delims=" %%f in ('dir /b /a-d /o-d "results\%LATEST_LOG%\snapshots\snap-*.meta" 2^>nul') do (
  set "LATEST_SNAP=%%~nf"
  goto GOT_LATEST_SNAP
)
:GOT_LATEST_SNAP
if "%LATEST_SNAP%"=="" (
  echo [ERROR] 未找到快照: results\%LATEST_LOG%\snapshots\snap-*.meta
  pause
  goto END
)

set "MODEL_PATH=results\%LATEST_LOG%\snapshots\%LATEST_SNAP%"
goto RUN_TEST

:MANUAL
echo 请输入模型路径（不含 .meta 后缀），例如:
echo   results\Log_2026-03-09_19-45-22\snapshots\snap-1401
set /p MODEL_PATH="模型路径: "
if not exist "%MODEL_PATH%.meta" (
  echo [ERROR] 模型文件不存在: %MODEL_PATH%.meta
  pause
  goto END
)
call :PICK_TEST_TREE
if errorlevel 1 (
  echo [ERROR] 测试集选择失败
  pause
  goto END
)
echo [DEBUG] 已选择 test_tree=%test_tree%
set /p num_votes="请输入投票次数（10-200）[默认:100]: "
if "%num_votes%"=="" set num_votes=100

:RUN_TEST
echo.
echo ========================================
echo 开始测试
echo ========================================
echo 模型: %MODEL_PATH%
echo 测试集: sfm%test_tree%_seg
echo 投票次数: %num_votes%
echo 设备: CPU (--gpu -1)
echo.

python main_FruitTree.py --gpu -1 --test_tree %test_tree% --mode test --model_path "%MODEL_PATH%" --num_votes %num_votes%
if errorlevel 1 (
  echo.
  echo [ERROR] 测试失败
  pause
  goto END
)

echo.
echo ✓ 测试完成
echo.

echo 是否生成可视化文件（把预测投影回原始点云）？
echo   - 会自动查找 test\Log_* 下最新预测结果并生成 *_visual.ply
set /p do_vis="生成可视化？(Y/N)[默认:Y]: "
if "%do_vis%"=="" set do_vis=Y
if /i "%do_vis%"=="Y" (
  if exist "生成可视化.bat" (
    call 生成可视化.bat
  ) else (
    echo [WARN] 未找到 生成可视化.bat
    echo       你可以手动运行 投影预测结果.py 生成 *_visual.ply
    pause
  )
)

goto END

:PICK_TEST_TREE
set "test_tree="
set "MAX_TREE=0"
for %%K in (original_ply\*.ply) do set /a MAX_TREE+=1
if "%MAX_TREE%"=="0" (
  echo [ERROR] 未找到 original_ply\*.ply
  exit /b 1
)
echo.
echo 选择测试集:
echo   1) 直接输入编号（默认1）
echo   2) 输入点云文件路径（自动匹配到 original_ply 中的同名文件）
set /p pick_mode="请选择 (1/2) [默认1]: "
if "%pick_mode%"=="" set pick_mode=1
set "pick_mode=%pick_mode: =%"

if "%pick_mode%"=="1" (
  set /p test_tree="请输入测试集编号（1-!MAX_TREE!）[默认:1]: "
  if "!test_tree!"=="" set test_tree=1
  call :VALIDATE_TEST_TREE
  exit /b %ERRORLEVEL%
)

if not "%pick_mode%"=="2" (
  echo [ERROR] 无效选择
  exit /b 1
)

set /p user_pc_path="请输入点云路径（例如 C:\path\sfm1_seg.ply）: "
if "%user_pc_path%"=="" (
  echo [ERROR] 路径不能为空
  exit /b 1
)
if not exist "%user_pc_path%" (
  echo [ERROR] 文件不存在: %user_pc_path%
  exit /b 1
)

for %%F in ("%user_pc_path%") do set "USER_PC_NAME=%%~nxF"
set "IDX=0"
set "FOUND=0"
for /f "delims=" %%N in ('dir /b /a-d /on "original_ply\*.ply"') do (
  set /a IDX+=1
  call :_CHECK_NAME "%%N" "%USER_PC_NAME%" !IDX!
)
if "!FOUND!"=="0" (
  echo [ERROR] 该文件未匹配到数据集 original_ply 下的同名文件: %USER_PC_NAME%
  echo        请先将文件放入 fruittree\original_ply\ 并完成数据预处理。
  echo        提示: main_FruitTree.py 的测试集来自 original_ply 的排序编号，而不是任意路径直接读取。
  exit /b 1
)

echo [OK] 已匹配测试集编号: %test_tree%  (文件名: %USER_PC_NAME%)
call :VALIDATE_TEST_TREE
exit /b %ERRORLEVEL%

:_CHECK_NAME
REM %1 dataset file name, %2 user file name, %3 index
if /i "%~1"=="%~2" (
  set "test_tree=%~3"
  set "FOUND=1"
)
exit /b 0

:VALIDATE_TEST_TREE
set "test_tree=%test_tree: =%"
for /f "delims=0123456789" %%A in ("%test_tree%") do (
  echo [ERROR] test_tree 必须是 1-!MAX_TREE! 的数字，当前为: %test_tree%
  exit /b 1
)
if "%test_tree%"=="" (
  echo [ERROR] test_tree 为空
  exit /b 1
)
if %test_tree% LSS 1 (
  echo [ERROR] test_tree 超出范围: %test_tree% (应为 1-!MAX_TREE!)
  exit /b 1
)
if %test_tree% GTR %MAX_TREE% (
  echo [ERROR] test_tree 超出范围: %test_tree% (应为 1-!MAX_TREE!)
  exit /b 1
)
exit /b 0

:END
endlocal
exit /b 0


