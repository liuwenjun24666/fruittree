@echo off
chcp 65001 >nul
setlocal EnableExtensions

echo ========================================
echo Quick Train Launcher (CPU only)
echo ========================================
echo.

call conda activate randlanet
if errorlevel 1 (
  echo [ERROR] conda env randlanet not available
    pause
    exit /b 1
)

echo Select mode:
echo   1. quick test   (5 epoch, fast smoke test)
echo   2. light train  (30 epoch, CPU friendly)
echo   3. standard     (50 epoch, better quality)
echo   4. exit
echo.
set /p choice="Choose (1-4): "
set "choice=%choice: =%"

if "%choice%"=="1" goto MODE1
if "%choice%"=="2" goto MODE2
if "%choice%"=="3" goto MODE3
if "%choice%"=="4" goto END
echo [ERROR] invalid option
pause
goto END

:MODE1
set "BATCH=2"
set "POINTS=10240"
set "STEPS=50"
set "EPOCH=5"
goto RUN

:MODE2
set "BATCH=2"
set "POINTS=20480"
set "STEPS=100"
set "EPOCH=5"
goto RUN

:MODE3
set "BATCH=4"
set "POINTS=20480"
set "STEPS=300"
set "EPOCH=50"
goto RUN

:RUN
echo.
echo Config:
echo   batch_size = %BATCH%
echo   num_points = %POINTS%
echo   train_steps = %STEPS%
echo   max_epoch = %EPOCH%
echo   device = CPU
echo.
set /p confirm="Start training? (Y/N): "
if /i not "%confirm%"=="Y" goto END

copy /y helper_tool_fruittree.py helper_tool_fruittree.py.bak >nul
if errorlevel 1 (
  echo [ERROR] backup helper_tool_fruittree.py failed
pause
  goto END
)

python -c "import re, pathlib; p=pathlib.Path('helper_tool_fruittree.py'); s=p.read_text(encoding='utf-8', errors='replace'); s=re.sub(r'batch_size = \d+','batch_size = %BATCH%',s); s=re.sub(r'num_points = \d+','num_points = %POINTS%',s); s=re.sub(r'train_steps = \d+','train_steps = %STEPS%',s); s=re.sub(r'max_epoch = \d+','max_epoch = %EPOCH%',s); p.write_text(s,encoding='utf-8')"
if errorlevel 1 (
  echo [ERROR] patch config failed
  copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul
  del /q helper_tool_fruittree.py.bak >nul 2>nul
pause
  goto END
)

echo.
echo Running: python main_FruitTree.py --gpu -1 --test_tree 1 --mode train
echo.
python main_FruitTree.py --gpu -1 --test_tree 1 --mode train
set "TRAIN_RC=%ERRORLEVEL%"

copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul
del /q helper_tool_fruittree.py.bak >nul 2>nul

echo.
if "%TRAIN_RC%"=="0" (
  echo [OK] training finished
) else (
  echo [ERROR] training failed, exit code = %TRAIN_RC%
)
echo Model output: results\Log_*\snapshots\
echo.
pause

:END
endlocal
exit /b 0

