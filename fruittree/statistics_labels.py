"""
统计所有点云文件的标签分布
生成详细的统计报告
"""

import sys
sys.path.append('..')
from helper_ply import read_ply
import numpy as np
import os
from os.path import join, exists, basename
import json
from datetime import datetime

# 类别定义
label_to_names = {
    0: 'fruit',      # 果实
    1: 'tree',       # 果树
    2: 'background'  # 背景
}


def analyze_ply_file(ply_file):
    """分析单个PLY文件的标签分布"""
    try:
        data = read_ply(ply_file)
        
        # 提取坐标
        xyz = np.vstack((data['x'], data['y'], data['z'])).T
        
        # 提取标签
        if 'class' in data.dtype.names:
            labels = data['class']
        elif 'preds' in data.dtype.names:
            labels = data['preds']
        elif 'scalar_Constant' in data.dtype.names:
            labels = data['scalar_Constant']
        else:
            return None
        
        # 统计信息
        unique_labels, counts = np.unique(labels, return_counts=True)
        total = len(labels)
        
        stats = {
            'filename': basename(ply_file),
            'total_points': int(total),
            'labels': {}
        }
        
        for label, count in zip(unique_labels, counts):
            label_name = label_to_names.get(int(label), f'unknown_{label}')
            stats['labels'][int(label)] = {
                'name': label_name,
                'count': int(count),
                'percentage': float(count / total * 100)
            }
        
        # 计算坐标范围
        stats['bbox'] = {
            'x_min': float(xyz[:, 0].min()),
            'x_max': float(xyz[:, 0].max()),
            'y_min': float(xyz[:, 1].min()),
            'y_max': float(xyz[:, 1].max()),
            'z_min': float(xyz[:, 2].min()),
            'z_max': float(xyz[:, 2].max())
        }
        
        return stats
    
    except Exception as e:
        print(f"错误: 无法分析 {basename(ply_file)} - {e}")
        return None


def print_statistics(stats):
    """打印统计信息"""
    print("\n" + "=" * 80)
    print(f"文件: {stats['filename']}")
    print("=" * 80)
    print(f"总点数: {stats['total_points']:,}")
    print("-" * 80)
    
    for label_id in sorted(stats['labels'].keys()):
        label_info = stats['labels'][label_id]
        name = label_info['name']
        count = label_info['count']
        percentage = label_info['percentage']
        
        # 绘制进度条
        bar_length = int(percentage / 2)
        bar = '█' * bar_length
        
        print(f"{name:12s} ({label_id}): {count:10,} 点 ({percentage:6.2f}%) {bar}")
    
    print("-" * 80)
    print(f"坐标范围:")
    print(f"  X: [{stats['bbox']['x_min']:.2f}, {stats['bbox']['x_max']:.2f}]")
    print(f"  Y: [{stats['bbox']['y_min']:.2f}, {stats['bbox']['y_max']:.2f}]")
    print(f"  Z: [{stats['bbox']['z_min']:.2f}, {stats['bbox']['z_max']:.2f}]")


def analyze_folder(folder_path, output_file=None):
    """分析文件夹中所有PLY文件"""
    if not exists(folder_path):
        print(f"错误: 文件夹不存在: {folder_path}")
        return
    
    ply_files = [join(folder_path, f) for f in os.listdir(folder_path) if f.endswith('.ply')]
    
    if not ply_files:
        print(f"错误: 在 {folder_path} 中未找到PLY文件")
        return
    
    print(f"\n找到 {len(ply_files)} 个PLY文件")
    print("正在分析...")
    
    all_stats = []
    total_points = 0
    total_labels = {0: 0, 1: 0, 2: 0}
    
    for ply_file in sorted(ply_files):
        stats = analyze_ply_file(ply_file)
        if stats:
            all_stats.append(stats)
            print_statistics(stats)
            
            total_points += stats['total_points']
            for label_id, label_info in stats['labels'].items():
                if label_id in total_labels:
                    total_labels[label_id] += label_info['count']
    
    # 打印总体统计
    print("\n" + "=" * 80)
    print("总体统计")
    print("=" * 80)
    print(f"文件数量: {len(all_stats)}")
    print(f"总点数: {total_points:,}")
    print("-" * 80)
    
    for label_id in sorted(total_labels.keys()):
        name = label_to_names[label_id]
        count = total_labels[label_id]
        percentage = count / total_points * 100 if total_points > 0 else 0
        
        bar_length = int(percentage / 2)
        bar = '█' * bar_length
        
        print(f"{name:12s} ({label_id}): {count:10,} 点 ({percentage:6.2f}%) {bar}")
    
    print("=" * 80)
    
    # 保存到JSON文件
    if output_file:
        report = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'folder': folder_path,
            'total_files': len(all_stats),
            'total_points': total_points,
            'total_labels': {
                label_id: {
                    'name': label_to_names[label_id],
                    'count': count,
                    'percentage': count / total_points * 100 if total_points > 0 else 0
                }
                for label_id, count in total_labels.items()
            },
            'files': all_stats
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"\n统计报告已保存到: {output_file}")


def main():
    """主函数"""
    print("=" * 80)
    print("果树点云标签统计工具")
    print("=" * 80)
    
    while True:
        print("\n请选择要统计的数据:")
        print("  1. 原始标注数据 (data/pointcloud_seg)")
        print("  2. 预处理数据 (original_ply)")
        print("  3. 下采样数据 (input_0.040)")
        print("  4. 预测结果 (test)")
        print("  5. 自定义文件夹")
        print("  0. 退出")
        print()
        
        choice = input("请输入选择 (0-5): ").strip()
        
        if choice == '0':
            print("再见！")
            break
        
        elif choice == '1':
            folder = 'data/pointcloud_seg'
            output = 'statistics_original.json'
            analyze_folder(folder, output)
        
        elif choice == '2':
            folder = 'original_ply'
            output = 'statistics_preprocessed.json'
            analyze_folder(folder, output)
        
        elif choice == '3':
            folder = 'input_0.040'
            output = 'statistics_subsampled.json'
            analyze_folder(folder, output)
        
        elif choice == '4':
            folder = 'test'
            if not exists(folder):
                print(f"错误: 文件夹不存在: {folder}")
                continue
            
            # 查找最新的测试结果
            log_folders = [f for f in os.listdir(folder) if f.startswith('Log_')]
            if not log_folders:
                print(f"错误: 未找到测试结果")
                continue
            
            latest_log = sorted(log_folders)[-1]
            pred_folder = join(folder, latest_log, 'val_preds')
            output = f'statistics_predictions_{latest_log}.json'
            
            analyze_folder(pred_folder, output)
        
        elif choice == '5':
            folder = input("请输入文件夹路径: ").strip()
            output = input("保存统计报告到 (留空不保存): ").strip()
            if not output:
                output = None
            analyze_folder(folder, output)
        
        else:
            print("无效选择，请重新输入")


if __name__ == '__main__':
    main()






