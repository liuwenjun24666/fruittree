"""
数据集量化分析工具
生成详细的数据集质量报告，包含所有可量化指标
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


def analyze_single_file(ply_file):
    """分析单个PLY文件"""
    try:
        data = read_ply(ply_file)
        
        # 提取坐标
        xyz = np.vstack((data['x'], data['y'], data['z'])).T
        
        # 提取标签
        if 'class' in data.dtype.names:
            labels = data['class']
        elif 'scalar_Constant' in data.dtype.names:
            labels = data['scalar_Constant']
        else:
            return None
        
        # 处理NaN值
        if np.issubdtype(labels.dtype, np.floating):
            nan_mask = np.isnan(labels)
            if np.any(nan_mask):
                print(f"警告: {basename(ply_file)} 包含 {nan_mask.sum()} 个NaN标签，已过滤")
                # 过滤掉NaN值
                valid_mask = ~nan_mask
                labels = labels[valid_mask]
                xyz = xyz[valid_mask]
                
                if len(labels) == 0:
                    print(f"错误: {basename(ply_file)} 所有标签都是NaN")
                    return None
        
        # 将标签转换为整数
        labels = labels.astype(np.int32)
        
        # 统计信息
        unique_labels, counts = np.unique(labels, return_counts=True)
        total = len(labels)
        
        # 计算坐标范围
        bbox = {
            'x_min': float(xyz[:, 0].min()),
            'x_max': float(xyz[:, 0].max()),
            'y_min': float(xyz[:, 1].min()),
            'y_max': float(xyz[:, 1].max()),
            'z_min': float(xyz[:, 2].min()),
            'z_max': float(xyz[:, 2].max())
        }
        
        # 计算体积
        volume = (bbox['x_max'] - bbox['x_min']) * \
                 (bbox['y_max'] - bbox['y_min']) * \
                 (bbox['z_max'] - bbox['z_min'])
        
        # 计算点云密度
        density = total / volume if volume > 0 else 0
        
        stats = {
            'filename': basename(ply_file),
            'total_points': int(total),
            'volume_m3': float(volume),
            'density_points_per_m3': float(density),
            'bbox': bbox,
            'labels': {}
        }
        
        for label, count in zip(unique_labels, counts):
            label_int = int(label)
            label_name = label_to_names.get(label_int, f'unknown_{label_int}')
            stats['labels'][label_int] = {
                'name': label_name,
                'count': int(count),
                'percentage': float(count / total * 100)
            }
        
        return stats
    
    except Exception as e:
        print(f"错误: 无法分析 {basename(ply_file)} - {e}")
        return None


def calculate_metrics(all_stats):
    """计算数据集整体指标"""
    
    # 基本统计
    total_files = len(all_stats)
    total_points = sum(s['total_points'] for s in all_stats)
    total_volume = sum(s['volume_m3'] for s in all_stats)
    avg_density = total_points / total_volume if total_volume > 0 else 0
    
    # 类别统计
    label_totals = {0: 0, 1: 0, 2: 0}
    for stats in all_stats:
        for label_id, label_info in stats['labels'].items():
            if label_id in label_totals:
                label_totals[label_id] += label_info['count']
    
    # 计算类别分布
    label_percentages = {
        label_id: (count / total_points * 100) if total_points > 0 else 0
        for label_id, count in label_totals.items()
    }
    
    # 计算类别平衡度
    # 理想分布: 果实10%, 果树40%, 背景50%
    ideal_distribution = [10.0, 40.0, 50.0]
    actual_distribution = [
        label_percentages[0],
        label_percentages[1],
        label_percentages[2]
    ]
    
    # 平衡度 = 1 - 平均偏差
    balance_score = 1 - sum(abs(a - i) for a, i in zip(actual_distribution, ideal_distribution)) / 200
    
    # 数据充足性评分
    # 基于场景数量
    if total_files < 20:
        quantity_score = total_files / 20 * 0.5  # 最多0.5分
    elif total_files < 50:
        quantity_score = 0.5 + (total_files - 20) / 30 * 0.3  # 0.5-0.8分
    else:
        quantity_score = 0.8 + min((total_files - 50) / 50 * 0.2, 0.2)  # 0.8-1.0分
    
    # 果实样本充足性
    fruit_percentage = label_percentages[0]
    if fruit_percentage < 3:
        fruit_score = fruit_percentage / 3 * 0.5
    elif fruit_percentage < 10:
        fruit_score = 0.5 + (fruit_percentage - 3) / 7 * 0.3
    else:
        fruit_score = 0.8 + min((fruit_percentage - 10) / 5 * 0.2, 0.2)
    
    # 综合质量评分
    overall_score = (quantity_score * 0.4 + balance_score * 0.3 + fruit_score * 0.3) * 100
    
    metrics = {
        'basic_stats': {
            'total_files': total_files,
            'total_points': total_points,
            'total_volume_m3': total_volume,
            'avg_points_per_file': total_points / total_files if total_files > 0 else 0,
            'avg_density_points_per_m3': avg_density
        },
        'label_distribution': {
            'fruit': {
                'count': label_totals[0],
                'percentage': label_percentages[0]
            },
            'tree': {
                'count': label_totals[1],
                'percentage': label_percentages[1]
            },
            'background': {
                'count': label_totals[2],
                'percentage': label_percentages[2]
            }
        },
        'quality_scores': {
            'quantity_score': quantity_score * 100,
            'balance_score': balance_score * 100,
            'fruit_sample_score': fruit_score * 100,
            'overall_score': overall_score
        },
        'requirements': {
            'min_files_required': 20,
            'recommended_files': 50,
            'ideal_files': 100,
            'current_files': total_files,
            'files_needed': max(20 - total_files, 0),
            'ideal_fruit_percentage': '5-15%',
            'current_fruit_percentage': f'{fruit_percentage:.2f}%',
            'fruit_points_needed': max(int(total_points * 0.05 - label_totals[0]), 0)
        }
    }
    
    return metrics


def print_report(metrics, all_stats):
    """打印详细报告"""
    
    print("\n" + "=" * 80)
    print("数据集量化分析报告")
    print("=" * 80)
    print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 基本统计
    print("\n" + "=" * 80)
    print("一、基本统计")
    print("=" * 80)
    bs = metrics['basic_stats']
    print(f"场景数量:        {bs['total_files']} 个")
    print(f"总点数:          {bs['total_points']:,} 点")
    print(f"总体积:          {bs['total_volume_m3']:.2f} m³")
    print(f"平均点数/场景:   {bs['avg_points_per_file']:,.0f} 点")
    print(f"平均点云密度:    {bs['avg_density_points_per_m3']:,.0f} 点/m³")
    
    # 类别分布
    print("\n" + "=" * 80)
    print("二、类别分布")
    print("=" * 80)
    ld = metrics['label_distribution']
    
    print(f"\n{'类别':<12} {'点数':>15} {'百分比':>10} {'进度条':<40}")
    print("-" * 80)
    
    for label_name in ['fruit', 'tree', 'background']:
        info = ld[label_name]
        count = info['count']
        percentage = info['percentage']
        bar_length = int(percentage / 2)
        bar = '█' * bar_length
        
        # 根据类别添加状态标记
        if label_name == 'fruit':
            if percentage < 3:
                status = "⚠️ 严重不足"
            elif percentage < 5:
                status = "⚠️ 偏少"
            elif percentage < 15:
                status = "✅ 合理"
            else:
                status = "✅ 充足"
        elif label_name == 'tree':
            if 30 <= percentage <= 50:
                status = "✅ 合理"
            else:
                status = "⚠️ 需调整"
        else:  # background
            if 40 <= percentage <= 60:
                status = "✅ 合理"
            elif percentage > 70:
                status = "⚠️ 过多"
            else:
                status = "⚠️ 需调整"
        
        print(f"{label_name:<12} {count:>15,} {percentage:>9.2f}% {bar:<40} {status}")
    
    # 质量评分
    print("\n" + "=" * 80)
    print("三、质量评分")
    print("=" * 80)
    qs = metrics['quality_scores']
    
    def get_grade(score):
        if score >= 90:
            return "A (优秀)"
        elif score >= 80:
            return "B (良好)"
        elif score >= 70:
            return "C (中等)"
        elif score >= 60:
            return "D (及格)"
        else:
            return "F (不及格)"
    
    print(f"\n数据量评分:      {qs['quantity_score']:>6.1f}/100  {get_grade(qs['quantity_score'])}")
    print(f"类别平衡评分:    {qs['balance_score']:>6.1f}/100  {get_grade(qs['balance_score'])}")
    print(f"果实样本评分:    {qs['fruit_sample_score']:>6.1f}/100  {get_grade(qs['fruit_sample_score'])}")
    print(f"{'=' * 40}")
    print(f"综合质量评分:    {qs['overall_score']:>6.1f}/100  {get_grade(qs['overall_score'])}")
    
    # 需求对比
    print("\n" + "=" * 80)
    print("四、需求对比")
    print("=" * 80)
    req = metrics['requirements']
    
    print(f"\n场景数量:")
    print(f"  当前:          {req['current_files']} 个")
    print(f"  最低要求:      {req['min_files_required']} 个")
    print(f"  推荐:          {req['recommended_files']} 个")
    print(f"  理想:          {req['ideal_files']} 个")
    if req['files_needed'] > 0:
        print(f"  还需增加:      {req['files_needed']} 个 ⚠️")
    else:
        print(f"  状态:          已达标 ✅")
    
    print(f"\n果实样本:")
    print(f"  当前比例:      {req['current_fruit_percentage']}")
    print(f"  理想比例:      {req['ideal_fruit_percentage']}")
    if req['fruit_points_needed'] > 0:
        print(f"  还需增加:      {req['fruit_points_needed']:,} 个果实点 ⚠️")
    else:
        print(f"  状态:          已达标 ✅")
    
    # 改善建议
    print("\n" + "=" * 80)
    print("五、改善建议")
    print("=" * 80)
    
    suggestions = []
    
    if req['files_needed'] > 0:
        suggestions.append(f"🔴 高优先级: 增加 {req['files_needed']} 个场景数据")
    
    if ld['fruit']['percentage'] < 5:
        suggestions.append(f"🔴 高优先级: 增加果实样本（当前{ld['fruit']['percentage']:.2f}%，目标5-15%）")
    
    if ld['background']['percentage'] > 70:
        suggestions.append(f"🟡 中优先级: 减少背景比例（当前{ld['background']['percentage']:.2f}%，目标40-60%）")
    
    if qs['balance_score'] < 70:
        suggestions.append(f"🟡 中优先级: 改善类别平衡（当前评分{qs['balance_score']:.1f}）")
    
    if req['current_files'] < 50:
        suggestions.append(f"🟢 低优先级: 继续扩充到50个场景以提高模型稳定性")
    
    if suggestions:
        for i, suggestion in enumerate(suggestions, 1):
            print(f"{i}. {suggestion}")
    else:
        print("✅ 数据集质量良好，可以开始训练！")
    
    # 预期效果
    print("\n" + "=" * 80)
    print("六、预期模型性能")
    print("=" * 80)
    
    current_files = req['current_files']
    fruit_pct = ld['fruit']['percentage']
    
    # 基于场景数量预测
    if current_files < 20:
        acc_range = "60-70%"
        fruit_iou_range = "30-40%"
        stability = "不稳定"
    elif current_files < 50:
        acc_range = "75-80%"
        fruit_iou_range = "50-60%"
        stability = "较稳定"
    else:
        acc_range = "85-90%"
        fruit_iou_range = "70-80%"
        stability = "稳定"
    
    # 基于果实比例调整
    if fruit_pct < 3:
        fruit_iou_range = "30-40%"
    elif fruit_pct < 5:
        fruit_iou_range = "50-60%"
    elif fruit_pct < 10:
        fruit_iou_range = "65-75%"
    else:
        fruit_iou_range = "75-85%"
    
    print(f"\n基于当前数据集规模预测:")
    print(f"  总体准确率:    {acc_range}")
    print(f"  果实IoU:       {fruit_iou_range}")
    print(f"  训练稳定性:    {stability}")
    
    # 详细文件列表
    print("\n" + "=" * 80)
    print("七、详细文件列表")
    print("=" * 80)
    
    print(f"\n{'文件名':<25} {'总点数':>12} {'果实点':>12} {'果实%':>8} {'密度(点/m³)':>15}")
    print("-" * 80)
    
    for stats in sorted(all_stats, key=lambda x: x['total_points'], reverse=True):
        filename = stats['filename'][:24]
        total = stats['total_points']
        fruit_count = stats['labels'].get(0, {}).get('count', 0)
        fruit_pct = stats['labels'].get(0, {}).get('percentage', 0)
        density = stats['density_points_per_m3']
        
        print(f"{filename:<25} {total:>12,} {fruit_count:>12,} {fruit_pct:>7.2f}% {density:>15,.0f}")
    
    print("=" * 80)


def generate_report(folder_path):
    """生成完整报告"""
    
    if not exists(folder_path):
        print(f"错误: 文件夹不存在: {folder_path}")
        return
    
    ply_files = [join(folder_path, f) for f in os.listdir(folder_path) if f.endswith('.ply')]
    
    if not ply_files:
        print(f"错误: 在 {folder_path} 中未找到PLY文件")
        return
    
    print(f"\n正在分析 {len(ply_files)} 个文件...")
    
    all_stats = []
    for i, ply_file in enumerate(sorted(ply_files), 1):
        print(f"  [{i}/{len(ply_files)}] {basename(ply_file)}", end='\r')
        stats = analyze_single_file(ply_file)
        if stats:
            all_stats.append(stats)
    
    print("\n分析完成！\n")
    
    if not all_stats:
        print("错误: 没有成功分析的文件")
        return
    
    # 计算指标
    metrics = calculate_metrics(all_stats)
    
    # 打印报告
    print_report(metrics, all_stats)
    
    # 保存JSON报告
    report = {
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'folder': folder_path,
        'metrics': metrics,
        'files': all_stats
    }
    
    output_file = 'dataset_quantitative_report.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n详细报告已保存到: {output_file}")
    print("=" * 80)


if __name__ == '__main__':
    print("=" * 80)
    print("数据集量化分析工具")
    print("=" * 80)
    
    # 分析原始标注数据
    folder = 'data/pointcloud_seg'
    
    if exists(folder):
        generate_report(folder)
    else:
        print(f"\n错误: 文件夹不存在: {folder}")
        print("请确保在 fruittree 目录下运行此脚本")


