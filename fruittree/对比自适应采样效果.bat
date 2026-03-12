@echo off
REM ============================================================================
REM 自适应采样效果对比脚本 - 快速验证配置版
REM 功能：快速训练两个模型（启用/禁用自适应采样），对比效果
REM ============================================================================

setlocal enabledelayedexpansion

REM 采用快速验证配置（MODE1）
set BATCH=4
set POINTS=20480
set STEPS=300
set EPOCH=50
set GPU=-1
set TEST_TREE=1

REM 获取当前时间戳
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c%%a%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a%%b)
set TIMESTAMP=%mydate%_%mytime%

REM 创建对比结果目录
set COMPARE_DIR=comparison_results_%TIMESTAMP%
if not exist "%COMPARE_DIR%" mkdir "%COMPARE_DIR%"

echo.
echo ============================================================================
echo 自适应采样效果对比测试 - 快速验证配置
echo ============================================================================
echo 时间: %date% %time%
echo GPU: %GPU% (CPU)
echo 验证集: 第%TEST_TREE%个果树
echo 配置: batch=%BATCH%, points=%POINTS%, steps=%STEPS%, epoch=%EPOCH%
echo 结果保存: %COMPARE_DIR%
echo ============================================================================
echo.

REM 激活虚拟环境
call conda activate randlanet

REM ============================================================================
REM 第一阶段：启用自适应采样训练
REM ============================================================================
echo.
echo [阶段1/2] 启用自适应采样训练...
echo ============================================================================
echo.

set MODEL1_DIR=%COMPARE_DIR%\model_with_adaptive_sampling
mkdir "%MODEL1_DIR%"

REM 备份配置文件
copy /y helper_tool_fruittree.py helper_tool_fruittree.py.bak >nul 2>&1

REM 创建临时Python脚本来启用自适应采样并应用配置
echo import re > temp_enable.py
echo import pathlib >> temp_enable.py
echo. >> temp_enable.py
echo # 启用自适应采样 >> temp_enable.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_enable.py
echo     content = f.read() >> temp_enable.py
echo content = re.sub(r'enable_adaptive=False', 'enable_adaptive=True', content) >> temp_enable.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_enable.py
echo     f.write(content) >> temp_enable.py
echo. >> temp_enable.py
echo # 应用快速验证配置 >> temp_enable.py
echo p = pathlib.Path('helper_tool_fruittree.py') >> temp_enable.py
echo s = p.read_text(encoding='utf-8', errors='replace') >> temp_enable.py
echo s = re.sub(r'batch_size = \d+', 'batch_size = %BATCH%', s) >> temp_enable.py
echo s = re.sub(r'num_points = \d+', 'num_points = %POINTS%', s) >> temp_enable.py
echo s = re.sub(r'train_steps = \d+', 'train_steps = %STEPS%', s) >> temp_enable.py
echo s = re.sub(r'max_epoch = \d+', 'max_epoch = %EPOCH%', s) >> temp_enable.py
echo p.write_text(s, encoding='utf-8') >> temp_enable.py
echo. >> temp_enable.py
echo print('[OK] 已启用自适应采样并应用配置') >> temp_enable.py

python temp_enable.py
del temp_enable.py

echo 开始训练（启用自适应采样）...
python main_FruitTree.py --gpu %GPU% --test_tree %TEST_TREE% --mode train

REM 保存日志
for /f %%f in ('dir /b log_train_FruitTree*.txt 2^>nul') do (
    copy "%%f" "%MODEL1_DIR%\%%f" >nul 2>&1
    echo [OK] 日志已保存: %%f
)

REM 恢复配置文件
copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul 2>&1

echo.
echo [OK] 阶段1完成：启用自适应采样的模型已训练
echo.

REM ============================================================================
REM 第二阶段：禁用自适应采样训练
REM ============================================================================
echo.
echo [阶段2/2] 禁用自适应采样训练...
echo ============================================================================
echo.

set MODEL2_DIR=%COMPARE_DIR%\model_without_adaptive_sampling
mkdir "%MODEL2_DIR%"

REM 创建临时Python脚本来禁用自适应采样并应用配置
echo import re > temp_disable.py
echo import pathlib >> temp_disable.py
echo import shutil >> temp_disable.py
echo. >> temp_disable.py
echo # 禁用自适应采样 >> temp_disable.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_disable.py
echo     content = f.read() >> temp_disable.py
echo content = re.sub(r'enable_adaptive=True', 'enable_adaptive=False', content) >> temp_disable.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_disable.py
echo     f.write(content) >> temp_disable.py
echo. >> temp_disable.py
echo # 清除Python缓存 >> temp_disable.py
echo import sys >> temp_disable.py
echo if 'adaptive_sampling' in sys.modules: >> temp_disable.py
echo     del sys.modules['adaptive_sampling'] >> temp_disable.py
echo shutil.rmtree('__pycache__', ignore_errors=True) >> temp_disable.py
echo. >> temp_disable.py
echo # 应用快速验证配置 >> temp_disable.py
echo p = pathlib.Path('helper_tool_fruittree.py') >> temp_disable.py
echo s = p.read_text(encoding='utf-8', errors='replace') >> temp_disable.py
echo s = re.sub(r'batch_size = \d+', 'batch_size = %BATCH%', s) >> temp_disable.py
echo s = re.sub(r'num_points = \d+', 'num_points = %POINTS%', s) >> temp_disable.py
echo s = re.sub(r'train_steps = \d+', 'train_steps = %STEPS%', s) >> temp_disable.py
echo s = re.sub(r'max_epoch = \d+', 'max_epoch = %EPOCH%', s) >> temp_disable.py
echo p.write_text(s, encoding='utf-8') >> temp_disable.py
echo. >> temp_disable.py
echo print('[OK] 已禁用自适应采样并应用配置') >> temp_disable.py

python temp_disable.py
del temp_disable.py

REM 清除Python缓存目录
if exist __pycache__ rmdir /s /q __pycache__ >nul 2>&1
if exist fruittree\__pycache__ rmdir /s /q fruittree\__pycache__ >nul 2>&1

echo 开始训练（禁用自适应采样）...
python main_FruitTree.py --gpu %GPU% --test_tree %TEST_TREE% --mode train

REM 保存日志
for /f %%f in ('dir /b log_train_FruitTree*.txt 2^>nul') do (
    copy "%%f" "%MODEL2_DIR%\%%f" >nul 2>&1
    echo [OK] 日志已保存: %%f
)

REM 恢复配置文件
copy /y helper_tool_fruittree.py.bak helper_tool_fruittree.py >nul 2>&1
del /q helper_tool_fruittree.py.bak >nul 2>&1

echo.
echo [OK] 阶段2完成：禁用自适应采样的模型已训练
echo.

REM ============================================================================
REM 第三阶段：生成对比报告
REM ============================================================================
echo.
echo [阶段3/3] 生成对比报告...
echo ============================================================================
echo.

REM 创建对比报告脚本
echo import os > temp_report.py
echo import re >> temp_report.py
echo from datetime import datetime >> temp_report.py
echo. >> temp_report.py
echo report_file = r'%COMPARE_DIR%\对比报告.txt' >> temp_report.py
echo. >> temp_report.py
echo with open(report_file, 'w', encoding='utf-8') as f: >> temp_report.py
echo     f.write('='*80 + '\n') >> temp_report.py
echo     f.write('自适应采样效果对比报告\n') >> temp_report.py
echo     f.write('='*80 + '\n') >> temp_report.py
echo     f.write(f'生成时间: {datetime.now().strftime("%%Y-%%m-%%d %%H:%%M:%%S")}\n') >> temp_report.py
echo     f.write(f'GPU: %GPU% (CPU)\n') >> temp_report.py
echo     f.write(f'验证集: 第%TEST_TREE%个果树\n') >> temp_report.py
echo     f.write(f'配置: batch=%BATCH%, points=%POINTS%, steps=%STEPS%, epoch=%EPOCH%\n') >> temp_report.py
echo     f.write('\n') >> temp_report.py
echo. >> temp_report.py
echo     f.write('【模型1】启用自适应采样\n') >> temp_report.py
echo     f.write('-'*80 + '\n') >> temp_report.py
echo     model1_dir = r'%MODEL1_DIR%' >> temp_report.py
echo     if os.path.exists(model1_dir): >> temp_report.py
echo         f.write(f'路径: {model1_dir}\n') >> temp_report.py
echo         for file in os.listdir(model1_dir): >> temp_report.py
echo             if file.endswith('.txt'): >> temp_report.py
echo                 log_path = os.path.join(model1_dir, file) >> temp_report.py
echo                 f.write(f'日志: {file}\n') >> temp_report.py
echo                 with open(log_path, 'r', encoding='utf-8') as log: >> temp_report.py
echo                     content = log.read() >> temp_report.py
echo                     miou_matches = re.findall(r'Mean IoU = ([\d.]+)%%', content) >> temp_report.py
echo                     if miou_matches: >> temp_report.py
echo                         f.write(f'最终mIoU: {miou_matches[-1]}%%\n') >> temp_report.py
echo     f.write('\n') >> temp_report.py
echo. >> temp_report.py
echo     f.write('【模型2】禁用自适应采样\n') >> temp_report.py
echo     f.write('-'*80 + '\n') >> temp_report.py
echo     model2_dir = r'%MODEL2_DIR%' >> temp_report.py
echo     if os.path.exists(model2_dir): >> temp_report.py
echo         f.write(f'路径: {model2_dir}\n') >> temp_report.py
echo         for file in os.listdir(model2_dir): >> temp_report.py
echo             if file.endswith('.txt'): >> temp_report.py
echo                 log_path = os.path.join(model2_dir, file) >> temp_report.py
echo                 f.write(f'日志: {file}\n') >> temp_report.py
echo                 with open(log_path, 'r', encoding='utf-8') as log: >> temp_report.py
echo                     content = log.read() >> temp_report.py
echo                     miou_matches = re.findall(r'Mean IoU = ([\d.]+)%%', content) >> temp_report.py
echo                     if miou_matches: >> temp_report.py
echo                         f.write(f'最终mIoU: {miou_matches[-1]}%%\n') >> temp_report.py
echo     f.write('\n') >> temp_report.py
echo. >> temp_report.py
echo     f.write('='*80 + '\n') >> temp_report.py
echo     f.write('对比分析\n') >> temp_report.py
echo     f.write('='*80 + '\n') >> temp_report.py
echo     f.write('1. 查看各模型的日志文件了解详细训练过程\n') >> temp_report.py
echo     f.write('2. 对比最终mIoU和各类别IoU\n') >> temp_report.py
echo     f.write('3. 重点关注果实类别的IoU提升\n') >> temp_report.py
echo     f.write('4. 查看训练曲线的稳定性\n') >> temp_report.py
echo     f.write('\n') >> temp_report.py
echo     f.write('预期结果:\n') >> temp_report.py
echo     f.write('- 启用自适应采样: 果实IoU应显著提升\n') >> temp_report.py
echo     f.write('- 禁用自适应采样: 基准模型性能\n') >> temp_report.py
echo     f.write('- 提升幅度: 预期+5-8%%\n') >> temp_report.py
echo. >> temp_report.py
echo print('[OK] 对比报告已生成') >> temp_report.py

python temp_report.py
del temp_report.py

echo [OK] 对比报告已生成: %COMPARE_DIR%\对比报告.txt
echo.

REM ============================================================================
REM 恢复默认设置（启用自适应采样）
REM ============================================================================
echo import re > temp_restore.py
echo with open('main_FruitTree.py', 'r', encoding='utf-8') as f: >> temp_restore.py
echo     content = f.read() >> temp_restore.py
echo content = re.sub(r'enable_adaptive=False', 'enable_adaptive=True', content) >> temp_restore.py
echo with open('main_FruitTree.py', 'w', encoding='utf-8') as f: >> temp_restore.py
echo     f.write(content) >> temp_restore.py
echo print('[OK] 已恢复默认设置（启用自适应采样）') >> temp_restore.py

python temp_restore.py
del temp_restore.py

echo.
echo ============================================================================
echo 对比测试完成！
echo ============================================================================
echo.
echo 结果保存位置: %COMPARE_DIR%
echo.
echo 后续步骤:
echo 1. 查看对比报告: %COMPARE_DIR%\对比报告.txt
echo 2. 查看模型1日志: %COMPARE_DIR%\model_with_adaptive_sampling\
echo 3. 查看模型2日志: %COMPARE_DIR%\model_without_adaptive_sampling\
echo 4. 对比两个模型的mIoU和各类别IoU
echo.
echo ============================================================================
echo.

pause
