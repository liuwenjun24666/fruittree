REM AI Generated File - Windows兼容性修复脚本
@echo off
chcp 65001 >nul
echo ========================================
echo Windows系统兼容性修复
echo 将 long 改为 long long
echo ========================================
echo.

echo [1/3] 修复 knn.cpp...
powershell -Command "(Get-Content 'utils\nearest_neighbors\knn.cpp') -replace '\blong\s+\*', 'long long *' -replace '\blong\*', 'long long*' | Set-Content 'utils\nearest_neighbors\knn.cpp'"
echo ✓ knn.cpp 修复完成

echo.
echo [2/3] 修复 knn_.cxx...
if exist "utils\nearest_neighbors\knn_.cxx" (
    powershell -Command "(Get-Content 'utils\nearest_neighbors\knn_.cxx') -replace '\blong\s+\*', 'long long *' -replace '\blong\*', 'long long*' | Set-Content 'utils\nearest_neighbors\knn_.cxx'"
    echo ✓ knn_.cxx 修复完成
) else (
    echo ⚠ knn_.cxx 不存在，跳过
)

echo.
echo [3/3] 重新编译扩展模块...
cd utils\nearest_neighbors
python setup.py build_ext --inplace
cd ..\..

echo.
echo ========================================
echo 修复完成！
echo ========================================
echo.
echo 现在可以运行测试了：
echo python main_S3DIS.py --mode test --gpu -1 --test_area 5 --model_path pretrained_models/S3DIS/Area_5/snap-36001
echo.
pause






























