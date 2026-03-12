@echo off
echo ========================================
echo 果树点云模型 - CPU训练脚本
echo ========================================
echo.

REM 禁用CUDA，强制使用CPU
set CUDA_VISIBLE_DEVICES=

echo 注意: 使用CPU训练，速度会比GPU慢很多
echo 建议先用少量epoch测试，确认流程正常后再完整训练
echo.

set /p confirm="确认使用CPU训练? (Y/N): "
if /i not "%confirm%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
echo [步骤 1/2] 数据预处理
echo ----------------------------------------
python data_prepare_fruittree.py
if errorlevel 1 (
    echo 数据预处理失败！
    pause
    exit /b 1
)

echo.
echo [步骤 2/2] 开始CPU训练
echo ----------------------------------------
echo 设备: CPU
echo 验证集: 第1个果树
echo.
python main_FruitTree.py --gpu -1 --test_tree 1 --mode train

echo.
echo ========================================
echo 训练完成！
echo ========================================
echo 模型已保存到 results 文件夹
echo.
pause



