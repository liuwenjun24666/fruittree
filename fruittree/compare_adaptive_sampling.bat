@echo off
REM Compare adaptive sampling effect - simplified version
setlocal enabledelayedexpansion

set BATCH=4
set POINTS=20480
set STEPS=300
set EPOCH=50
set GPU=-1
set TEST_TREE=1

REM Get timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c%%a%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a%%b)
set TIMESTAMP=%mydate%_%mytime%

set COMPARE_DIR=comparison_results_%TIMESTAMP%
if not exist "%COMPARE_DIR%" mkdir "%COMPARE_DIR%"

echo.
echo ============================================================
echo Adaptive Sampling Comparison Test
echo ============================================================
echo Time: %date% %time%
echo GPU: %GPU% (CPU)
echo Test Tree: %TEST_TREE%
echo Config: batch=%BATCH%, points=%POINTS%, steps=%STEPS%, epoch=%EPOCH%
echo Results: %COMPARE_DIR%
echo ============================================================
echo.

call conda activate randlanet

REM Phase 1: Enable adaptive sampling
echo.
echo [Phase 1/2] Training with adaptive sampling enabled...
echo ============================================================
echo.

set MODEL1_DIR=%COMPARE_DIR%\model_with_adaptive_sampling
mkdir "%MODEL1_DIR%"

copy /y helper_tool_fruittree.py helper_tool_fruittree.py.bak >nul 2>&1

echo import re > temp_enable.py
echo import pathlib >> temp_enable.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_enable.py
echo     content = f.read() >> temp_enable.py
echo content = re.sub(r'enable_adaptive=False', 'enable_adaptive=True', content) >> temp_enable.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_enable.py
echo     f.write(content) >> temp_enable.py
echo p = pathlib.Path('helper_tool_fruittree.py') >> temp_enable.py
echo s = p.read_text(encoding='utf-8', errors='replace') >> temp_enable.py
echo s = re.sub(r'batch_size = \d+', 'batch_size = %BATCH%', s) >> temp_enable.py
echo s = re.sub(r'num_points = \d+', 'num_points = %POINTS%', s) >> temp_enable.py
echo s = re.sub(r'train_steps = \d+', 'train_steps = %STEPS%', s) >> temp_enable.py
echo s = re.sub(r'max_epoch = \d+', 'max_epoch = %EPOCH%', s) >> temp_enable.py
echo p.write_text(s, encoding='utf-8') >> temp_enable.py
echo print('[OK] Adaptive sampling enabled') >> temp_enable.py

python temp_enable.py
del temp_enable.py

echo Starting training with adaptive sampling...
python main_FruitTree.py --gpu %GPU% --test_tree %TEST_TREE% --mode train

for /f %%f in ('dir /b log_train_FruitTree*.txt 2^>nul') do (
    copy "%%f" "%MODEL1_DIR%\%%f" >nul 2>&1
    echo [OK] Log saved: %%f
)

copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul 2>&1

echo.
echo [OK] Phase 1 completed
echo.

REM Phase 2: Disable adaptive sampling
echo.
echo [Phase 2/2] Training with adaptive sampling disabled...
echo ============================================================
echo.

set MODEL2_DIR=%COMPARE_DIR%\model_without_adaptive_sampling
mkdir "%MODEL2_DIR%"

echo import re > temp_disable.py
echo import pathlib >> temp_disable.py
echo import shutil >> temp_disable.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_disable.py
echo     content = f.read() >> temp_disable.py
echo content = re.sub(r'enable_adaptive=True', 'enable_adaptive=False', content) >> temp_disable.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_disable.py
echo     f.write(content) >> temp_disable.py
echo shutil.rmtree('__pycache__', ignore_errors=True) >> temp_disable.py
echo p = pathlib.Path('helper_tool_fruittree.py') >> temp_disable.py
echo s = p.read_text(encoding='utf-8', errors='replace') >> temp_disable.py
echo s = re.sub(r'batch_size = \d+', 'batch_size = %BATCH%', s) >> temp_disable.py
echo s = re.sub(r'num_points = \d+', 'num_points = %POINTS%', s) >> temp_disable.py
echo s = re.sub(r'train_steps = \d+', 'train_steps = %STEPS%', s) >> temp_disable.py
echo s = re.sub(r'max_epoch = \d+', 'max_epoch = %EPOCH%', s) >> temp_disable.py
echo p.write_text(s, encoding='utf-8') >> temp_disable.py
echo print('[OK] Adaptive sampling disabled') >> temp_disable.py

python temp_disable.py
del temp_disable.py

if exist __pycache__ rmdir /s /q __pycache__ >nul 2>&1

echo Starting training without adaptive sampling...
python main_FruitTree.py --gpu %GPU% --test_tree %TEST_TREE% --mode train

for /f %%f in ('dir /b log_train_FruitTree*.txt 2^>nul') do (
    copy "%%f" "%MODEL2_DIR%\%%f" >nul 2>&1
    echo [OK] Log saved: %%f
)

copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul 2>&1
del /q helper_tool_fruittree.py.bak >nul 2>&1

echo.
echo [OK] Phase 2 completed
echo.

REM Restore default settings
echo import re > temp_restore.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_restore.py
echo     content = f.read() >> temp_restore.py
echo content = re.sub(r'enable_adaptive=False', 'enable_adaptive=True', content) >> temp_restore.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_restore.py
echo     f.write(content) >> temp_restore.py
echo print('[OK] Default settings restored') >> temp_restore.py

python temp_restore.py
del temp_restore.py

echo.
echo ============================================================
echo Comparison test completed!
echo ============================================================
echo.
echo Results saved to: %COMPARE_DIR%
echo.
echo Next steps:
echo 1. Check model_with_adaptive_sampling logs
echo 2. Check model_without_adaptive_sampling logs
echo 3. Compare mIoU and class IoU values
echo.
echo ============================================================
echo.

pause


