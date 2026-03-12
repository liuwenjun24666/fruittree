@echo off
chcp 65001 >nul
echo ========================================
echo 清理TensorBoard日志
echo ========================================
echo.
echo 当前日志目录: train_log
echo.
echo ⚠️  警告: 此操作将删除所有历史训练日志
echo 建议先备份重要的训练记录
echo.
set /p confirm="确认清理? (Y/N): "
if /i not "%confirm%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
echo 正在清理...

REM 备份到backup文件夹
set BACKUP_DIR=train_log_backup_%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set BACKUP_DIR=%BACKUP_DIR: =0%

if exist train_log (
    echo 备份旧日志到: %BACKUP_DIR%
    xcopy /E /I /Q train_log %BACKUP_DIR%\ >nul
    
    echo 删除旧日志...
    rmdir /s /q train_log
    
    echo 创建新的日志目录...
    mkdir train_log
    
    echo.
    echo ✓ 清理完成！
    echo.
    echo 【备份信息】
    echo   旧日志已备份到: %BACKUP_DIR%
    echo   新日志目录已创建: train_log
    echo.
    echo 【下一步】
    echo   1. 重启TensorBoard
    echo   2. 开始新的训练
    echo   3. 查看清爽的训练曲线
) else (
    echo train_log 目录不存在，无需清理
)

echo.
pause





