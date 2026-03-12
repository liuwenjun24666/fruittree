@echo off
chcp 65001 >nul
echo ========================================
echo 优化模型测试（提高果实IoU）
echo ========================================
echo.

call conda activate randlanet

echo 【当前问题】
echo ────────────────────────────────────────
echo 测试结果: 果实IoU只有22.09%%
echo 原因分析:
echo   1. 投票次数太少（10次）
echo   2. 果实点太少，容易被忽略
echo.
echo 【优化方案】
echo ────────────────────────────────────────
echo 增加投票次数: 10 → 100
echo 预期效果: 果实IoU提升到40-50%%
echo ========================================
echo.

set /p test_tree="测试哪个点云？(1-7) [默认:2]: "
if "%test_tree%"=="" set test_tree=2

echo.
echo 【测试配置】
echo ────────────────────────────────────────
echo 测试集: sfm%test_tree%_seg.ply
echo 投票次数: 100 (原来10次)
echo 模型: 自动使用最新最佳模型
echo ────────────────────────────────────────
echo.

set /p confirm="开始测试？(Y/N): "
if /i not "%confirm%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
echo 正在测试...
echo 预计时间: 5-10分钟
echo.

python main_FruitTree.py --gpu -1 --test_tree %test_tree% --mode test --num_votes 100

if errorlevel 1 (
    echo ❌ 测试失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✓ 测试完成
echo ========================================
echo.
echo 【对比结果】
echo ────────────────────────────────────────
echo 投票10次:  果实IoU 22.09%%
echo 投票100次: 果实IoU ??%% (查看上方输出)
echo ────────────────────────────────────────
echo.
echo 如果果实IoU仍然很低（<40%%），建议:
echo   1. 增加果实类别权重（3.0 → 5.0）
echo   2. 重新训练模型
echo.
pause

