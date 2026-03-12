@echo off
chcp 65001 >nul
echo ========================================
echo 训练 + TensorBoard 监控
echo ========================================
echo.

REM 激活conda环境
call conda activate randlanet

REM 检查tensorboard是否安装
python -c "import tensorboard" 2>nul
if errorlevel 1 (
    echo 正在安装 TensorBoard...
    pip install tensorboard==1.15.0
    echo.
)

echo 【启动方案】
echo ────────────────────────────────────────
echo 1. 自动启动训练和TensorBoard（推荐）
echo 2. 仅启动TensorBoard监控
echo 3. 仅启动训练
echo ────────────────────────────────────────
echo.
set /p choice="请选择 (1-3): "

if "%choice%"=="1" goto AUTO_START
if "%choice%"=="2" goto TENSORBOARD_ONLY
if "%choice%"=="3" goto TRAIN_ONLY

echo 无效选择
pause
exit /b 1

:AUTO_START
echo.
echo ========================================
echo 自动启动模式
echo ========================================
echo.
echo 将在新窗口中启动:
echo   窗口1: TensorBoard (http://localhost:6006)
echo   窗口2: 训练进程
echo.
pause

REM 在新窗口启动TensorBoard
start "TensorBoard监控" cmd /k "conda activate randlanet && tensorboard --logdir=train_log --port=6006 --host=0.0.0.0"

REM 等待2秒让TensorBoard启动
timeout /t 2 /nobreak >nul

echo.
echo ✓ TensorBoard已启动
echo   访问地址: http://localhost:6006
echo.
echo 正在启动训练...
echo.

REM 检查GPU
python -c "import tensorflow as tf; gpu_ok = tf.test.is_gpu_available(); exit(0 if gpu_ok else 1)" 2>nul
if errorlevel 1 (
    echo ⚠️  GPU不可用，使用CPU训练
    set GPU_FLAG=-1
) else (
    echo ✓ GPU可用
    set GPU_FLAG=0
)

REM 数据预处理
echo.
echo [步骤 1/2] 数据预处理
echo ────────────────────────────────────────
python data_prepare_fruittree.py
if errorlevel 1 (
    echo ❌ 数据预处理失败！
    pause
    exit /b 1
)

REM 开始训练
echo.
echo [步骤 2/2] 开始训练
echo ────────────────────────────────────────
echo TensorBoard: http://localhost:6006
echo.
python main_FruitTree.py --gpu %GPU_FLAG% --test_tree 1 --mode train

echo.
echo ========================================
echo 训练完成！
echo ========================================
echo.
echo TensorBoard仍在运行，可以查看完整训练曲线
echo 关闭TensorBoard窗口即可停止监控
echo.
pause
exit /b 0

:TENSORBOARD_ONLY
echo.
echo 启动 TensorBoard...
tensorboard --logdir=train_log --port=6006 --host=0.0.0.0
pause
exit /b 0

:TRAIN_ONLY
echo.
echo 启动训练...
call GPU训练.bat
exit /b 0





