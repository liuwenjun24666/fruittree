REM AI Generated File
@echo off
chcp 65001 >nul
echo ========================================
echo RandLA-Net 一键配置环境
echo ========================================
echo.

echo [1/5] 检查conda环境...
call conda activate randlanet >nul 2>&1
if errorlevel 1 (
    echo ✗ randlanet环境不存在，正在创建...
    call conda create -n randlanet python=3.6 -y
    if errorlevel 1 (
        echo 错误：无法创建conda环境
        pause
        exit /b 1
    )
    echo ✓ 环境创建成功
) else (
    echo ✓ randlanet环境已存在
)

echo.
echo [2/5] 激活conda环境...
call conda activate randlanet
if errorlevel 1 (
    echo 错误：无法激活randlanet环境
    pause
    exit /b 1
)
echo ✓ 环境已激活

echo.
echo [3/5] 安装Python依赖包...
echo 使用清华镜像源加速下载...
pip install -r requirements_cpu.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 警告：部分包安装失败，尝试使用默认源...
    pip install -r requirements_cpu.txt
)
echo ✓ 依赖包安装完成

echo.
echo [4/5] 创建必要的目录...
if not exist "pretrained_models\S3DIS" mkdir pretrained_models\S3DIS
if not exist "data\S3DIS" mkdir data\S3DIS
if not exist "test" mkdir test
if not exist "results" mkdir results
echo ✓ 目录结构创建完成

echo.
echo [5/5] 验证安装...
python -c "import tensorflow as tf; import numpy as np; import sklearn; print('TensorFlow:', tf.__version__); print('NumPy:', np.__version__)"
if errorlevel 1 (
    echo ✗ 依赖包验证失败
    pause
    exit /b 1
)
echo ✓ 所有依赖包验证通过

echo.
echo ========================================
echo 环境配置完成！
echo ========================================
echo.
echo 下一步操作：
echo 1. 查看 操作指南.md 了解详细使用方法
echo 2. 下载S3DIS数据集（可选）
echo 3. 运行测试：python main_S3DIS.py --mode test --gpu -1
echo.
echo 预训练模型位置：pretrained_models\S3DIS\
echo 数据集位置：data\S3DIS\
echo.
pause

