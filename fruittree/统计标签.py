"""
点云标签统计工具
快速查看PLY文件的标签分布
"""

import sys
sys.path.append('..')
from helper_ply import read_ply
import numpy as np
import os
from os.path import join, exists, basename
import argparse


# 类别定义
label_to_names = {
    0: 'fruit',      # 果实
    1: 'tree',       # 果树
    2: 'background'  # 背景
}


def analyze_labels(ply_file):
    """分析PLY文件的标签分布"""
    print(f"\n{'='*70}")
    print(f"文件: {basename(ply_file)}")
    print(f"{'='*70}")
    
    try:
        data = read_ply(ply_file)
    except Exception as e:
        print(f"错误: 无法读取文件 - {e}")
        return False
    
    # 基本信息
    print(f"\n总点数: {len(data):,}")
    print(f"字段: {list(data.dtype.names)}")
    
    # 查找标签字段
    label_field = None
    for field in ['class', 'pred', 'preds', 'label', 'scalar_Constant']:
        if field in data.dtype.names:
            label_field = field
            break
    
    if label_field is None:
        print(f"\n⚠️ 未找到标签字段")
        print(f"可用字段: {data.dtype.names}")
        return False
    
    print(f"标签字段: {label_field}")
    
    # 提取标签
    labels = data[label_field]
    
    # 检查NaN
    if np.issubdtype(labels.dtype, np.floating):
        nan_count = np.isnan(labels).sum()
        if nan_count > 0:
            print(f"\n⚠️ 包含 {nan_count:,} 个NaN值 ({nan_count/len(labels)*100:.2f}%)")
            labels = labels[~np.isnan(labels)]
    
    # 统计标签分布
    unique_labels, counts = np.unique(labels, return_counts=True)
    total = len(labels)
    
    print(f"\n{'='*70}")
    print("标签分布统计")
    print(f"{'='*70}")
    print(f"\n{'类别':<15} {'标签值':<10} {'点数':>15} {'百分比':>10} {'进度条':<30}")
    print("-" * 70)
    
    for label, count in sorted(zip(unique_labels, counts), key=lambda x: x[1], reverse=True):
        label_int = int(label)
        label_name = label_to_names.get(label_int, f'未知')
        percentage = count / total * 100
        bar_length = int(percentage / 2)
        bar = '█' * min(bar_length, 30)
        
        print(f"{label_name:<15} {label_int:<10} {count:>15,} {percentage:>9.2f}% {bar:<30}")
    
    print("-" * 70)
    print(f"{'总计':<15} {'':<10} {total:>15,} {100.0:>9.2f}%")
    print(f"{'='*70}")
    
    # 数据质量评估
    print(f"\n数据质量评估:")
    print("-" * 70)
    
    # 检查类别数量
    num_classes = len(unique_labels)
    if num_classes == 3:
        print(f"✓ 类别数量: {num_classes} (正常)")
    elif num_classes < 3:
        print(f"⚠️ 类别数量: {num_classes} (缺少类别)")
    else:
        print(f"⚠️ 类别数量: {num_classes} (类别过多)")
    
    # 检查果实比例
    fruit_percentage = 0
    for label, count in zip(unique_labels, counts):
        if int(label) == 0:
            fruit_percentage = count / total * 100
            break
    
    if fruit_percentage == 0:
        print(f"❌ 果实比例: 0% (完全没有果实)")
    elif fruit_percentage < 1:
        print(f"⚠️ 果实比例: {fruit_percentage:.2f}% (严重不足)")
    elif fruit_percentage < 5:
        print(f"⚠️ 果实比例: {fruit_percentage:.2f}% (偏少)")
    elif fruit_percentage <= 15:
        print(f"✓ 果实比例: {fruit_percentage:.2f}% (合理)")
    else:
        print(f"⚠️ 果实比例: {fruit_percentage:.2f}% (偏多)")
    
    # 检查类别平衡
    max_percentage = max(counts) / total * 100
    min_percentage = min(counts) / total * 100
    imbalance_ratio = max_percentage / min_percentage if min_percentage > 0 else float('inf')
    
    if imbalance_ratio < 10:
        print(f"✓ 类别平衡: 良好 (最大/最小比例: {imbalance_ratio:.1f})")
    elif imbalance_ratio < 50:
        print(f"⚠️ 类别平衡: 中等 (最大/最小比例: {imbalance_ratio:.1f})")
    else:
        print(f"❌ 类别平衡: 严重不平衡 (最大/最小比例: {imbalance_ratio:.1f})")
    
    print(f"{'='*70}\n")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description='点云标签统计工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python 统计标签.py data/pointcloud_seg/sfm1_seg.ply
  python 统计标签.py test/Log_xxx/val_preds/sfm1_seg_visual.ply
        """
    )
    parser.add_argument('file', nargs='?', type=str, help='PLY文件路径')
    parser.add_argument('--folder', type=str, help='分析文件夹中的所有PLY文件')
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("点云标签统计工具")
    print("=" * 70)
    
    if args.folder:
        # 分析文件夹
        if not exists(args.folder):
            print(f"\n错误: 文件夹不存在: {args.folder}")
            return 1
        
        ply_files = [join(args.folder, f) for f in os.listdir(args.folder) if f.endswith('.ply')]
        
        if not ply_files:
            print(f"\n错误: 在 {args.folder} 中未找到PLY文件")
            return 1
        
        print(f"\n找到 {len(ply_files)} 个PLY文件")
        
        for ply_file in sorted(ply_files):
            analyze_labels(ply_file)
    
    elif args.file:
        # 分析单个文件
        if not exists(args.file):
            print(f"\n错误: 文件不存在: {args.file}")
            return 1
        
        analyze_labels(args.file)
    
    else:
        # 交互模式
        print("\n请选择:")
        print("  1. 分析单个文件")
        print("  2. 分析data/pointcloud_seg文件夹")
        print("  3. 分析original_ply文件夹")
        print("  4. 分析test预测结果")
        print("  5. 输入自定义路径")
        print()
        
        choice = input("请选择 (1-5): ").strip()
        
        if choice == '1':
            file_path = input("请输入PLY文件路径: ").strip()
            if exists(file_path):
                analyze_labels(file_path)
            else:
                print(f"错误: 文件不存在: {file_path}")
        
        elif choice == '2':
            folder = 'data/pointcloud_seg'
            if exists(folder):
                ply_files = [join(folder, f) for f in os.listdir(folder) if f.endswith('.ply')]
                if ply_files:
                    print(f"\n找到 {len(ply_files)} 个文件:")
                    for i, f in enumerate(ply_files, 1):
                        print(f"  {i}. {basename(f)}")
                    
                    idx = input(f"\n请选择文件 (1-{len(ply_files)}, 或按Enter分析全部): ").strip()
                    if idx == '':
                        for ply_file in sorted(ply_files):
                            analyze_labels(ply_file)
                    else:
                        try:
                            idx = int(idx) - 1
                            if 0 <= idx < len(ply_files):
                                analyze_labels(ply_files[idx])
                        except:
                            print("无效输入")
                else:
                    print(f"错误: 未找到PLY文件")
            else:
                print(f"错误: 文件夹不存在: {folder}")
        
        elif choice == '3':
            folder = 'original_ply'
            if exists(folder):
                ply_files = [join(folder, f) for f in os.listdir(folder) if f.endswith('.ply')]
                if ply_files:
                    print(f"\n找到 {len(ply_files)} 个文件:")
                    for i, f in enumerate(ply_files, 1):
                        print(f"  {i}. {basename(f)}")
                    
                    idx = input(f"\n请选择文件 (1-{len(ply_files)}, 或按Enter分析全部): ").strip()
                    if idx == '':
                        for ply_file in sorted(ply_files):
                            analyze_labels(ply_file)
                    else:
                        try:
                            idx = int(idx) - 1
                            if 0 <= idx < len(ply_files):
                                analyze_labels(ply_files[idx])
                        except:
                            print("无效输入")
                else:
                    print(f"错误: 未找到PLY文件")
            else:
                print(f"错误: 文件夹不存在: {folder}")
        
        elif choice == '4':
            folder = 'test'
            if exists(folder):
                log_folders = [f for f in os.listdir(folder) if f.startswith('Log_')]
                if log_folders:
                    latest_log = sorted(log_folders)[-1]
                    pred_folder = join(folder, latest_log, 'val_preds')
                    
                    if exists(pred_folder):
                        ply_files = [join(pred_folder, f) for f in os.listdir(pred_folder) if f.endswith('.ply')]
                        if ply_files:
                            print(f"\n最新测试结果: {latest_log}")
                            print(f"找到 {len(ply_files)} 个文件:")
                            for i, f in enumerate(ply_files, 1):
                                print(f"  {i}. {basename(f)}")
                            
                            idx = input(f"\n请选择文件 (1-{len(ply_files)}, 或按Enter分析全部): ").strip()
                            if idx == '':
                                for ply_file in sorted(ply_files):
                                    analyze_labels(ply_file)
                            else:
                                try:
                                    idx = int(idx) - 1
                                    if 0 <= idx < len(ply_files):
                                        analyze_labels(ply_files[idx])
                                except:
                                    print("无效输入")
                        else:
                            print(f"错误: 未找到PLY文件")
                    else:
                        print(f"错误: 未找到预测结果文件夹")
                else:
                    print(f"错误: 未找到测试结果")
            else:
                print(f"错误: test文件夹不存在")
        
        elif choice == '5':
            path = input("请输入文件或文件夹路径: ").strip()
            if exists(path):
                if os.path.isfile(path):
                    analyze_labels(path)
                else:
                    ply_files = [join(path, f) for f in os.listdir(path) if f.endswith('.ply')]
                    if ply_files:
                        for ply_file in sorted(ply_files):
                            analyze_labels(ply_file)
                    else:
                        print(f"错误: 未找到PLY文件")
            else:
                print(f"错误: 路径不存在: {path}")
        
        else:
            print("无效选择")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

