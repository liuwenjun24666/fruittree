"""
点云可视化工具（简化版）
使用matplotlib进行2D投影可视化，不依赖Open3D
"""

import sys
sys.path.append('..')
from helper_ply import read_ply
import numpy as np
import os
from os.path import join, exists, basename

try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    MATPLOTLIB_AVAILABLE = True
except:
    MATPLOTLIB_AVAILABLE = False
    print("警告: matplotlib未安装")
    print("安装方法: pip install matplotlib")

# 类别定义
label_to_names = {
    0: 'fruit',      # 果实
    1: 'tree',       # 果树
    2: 'background'  # 背景
}

# 颜色映射
color_map = {
    0: [1.0, 0.0, 0.0],      # 果实 - 红色
    1: [0.0, 1.0, 0.0],      # 果树 - 绿色
    2: [0.5, 0.5, 0.5]       # 背景 - 灰色
}


def print_label_statistics(labels, title="标签统计"):
    """打印标签统计信息"""
    print("\n" + "=" * 60)
    print(f"{title}")
    print("=" * 60)
    
    unique_labels, counts = np.unique(labels, return_counts=True)
    total = len(labels)
    
    print(f"总点数: {total:,}")
    print("-" * 60)
    
    for label, count in zip(unique_labels, counts):
        label_int = int(label)
        label_name = label_to_names.get(label_int, f'unknown({label_int})')
        percentage = count / total * 100
        bar_length = int(percentage / 2)
        bar = '█' * bar_length
        print(f"{label_name:12s} ({label_int}): {count:8,} 点 ({percentage:5.2f}%) {bar}")
    
    print("=" * 60)


def visualize_point_cloud_matplotlib(xyz, labels, title="点云可视化"):
    """使用matplotlib可视化点云"""
    if not MATPLOTLIB_AVAILABLE:
        print("错误: matplotlib未安装，无法可视化")
        return
    
    # 下采样以提高显示速度
    if len(xyz) > 50000:
        print(f"点云过大({len(xyz)}点)，随机采样50000点用于显示...")
        indices = np.random.choice(len(xyz), 50000, replace=False)
        xyz = xyz[indices]
        labels = labels[indices]
    
    # 准备颜色
    colors = np.array([color_map.get(int(label), [0.5, 0.5, 0.5]) for label in labels])
    
    # 创建图形
    fig = plt.figure(figsize=(15, 5))
    
    # 3D视图
    ax1 = fig.add_subplot(131, projection='3d')
    ax1.scatter(xyz[:, 0], xyz[:, 1], xyz[:, 2], c=colors, s=1, alpha=0.6)
    ax1.set_xlabel('X')
    ax1.set_ylabel('Y')
    ax1.set_zlabel('Z')
    ax1.set_title(f'{title} - 3D视图')
    
    # XY平面投影
    ax2 = fig.add_subplot(132)
    ax2.scatter(xyz[:, 0], xyz[:, 1], c=colors, s=1, alpha=0.6)
    ax2.set_xlabel('X')
    ax2.set_ylabel('Y')
    ax2.set_title('XY平面投影（俯视图）')
    ax2.axis('equal')
    
    # XZ平面投影
    ax3 = fig.add_subplot(133)
    ax3.scatter(xyz[:, 0], xyz[:, 2], c=colors, s=1, alpha=0.6)
    ax3.set_xlabel('X')
    ax3.set_ylabel('Z')
    ax3.set_title('XZ平面投影（侧视图）')
    ax3.axis('equal')
    
    # 添加图例
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='red', label='果实 (Fruit)'),
        Patch(facecolor='green', label='果树 (Tree)'),
        Patch(facecolor='gray', label='背景 (Background)')
    ]
    fig.legend(handles=legend_elements, loc='upper right')
    
    plt.tight_layout()
    plt.show()


def visualize_ply_file(ply_file):
    """可视化PLY文件"""
    print(f"\n正在加载: {basename(ply_file)}")
    
    try:
        data = read_ply(ply_file)
    except Exception as e:
        print(f"错误: 无法读取文件 - {e}")
        return
    
    # 提取坐标
    xyz = np.vstack((data['x'], data['y'], data['z'])).T
    
    # 提取标签
    if 'class' in data.dtype.names:
        labels = data['class']
    elif 'pred' in data.dtype.names:  # 修复：pred而不是preds
        labels = data['pred']
    elif 'preds' in data.dtype.names:
        labels = data['preds']
    elif 'label' in data.dtype.names:
        labels = data['label']
    elif 'scalar_Constant' in data.dtype.names:
        labels = data['scalar_Constant']
    else:
        print(f"警告: 未找到标签字段")
        print(f"可用字段: {data.dtype.names}")
        labels = np.zeros(xyz.shape[0], dtype=np.uint8)
    
    # 打印统计信息
    print_label_statistics(labels, f"文件: {basename(ply_file)}")
    
    # 可视化
    if MATPLOTLIB_AVAILABLE:
        visualize_point_cloud_matplotlib(xyz, labels, basename(ply_file))


def compare_prediction(gt_file, pred_file):
    """对比真实标签和预测结果"""
    print("\n" + "=" * 60)
    print("对比真实标签和预测结果")
    print("=" * 60)
    
    # 读取真实标签
    print(f"\n加载真实标签: {basename(gt_file)}")
    gt_data = read_ply(gt_file)
    gt_xyz = np.vstack((gt_data['x'], gt_data['y'], gt_data['z'])).T
    gt_labels = gt_data['class']
    
    # 读取预测结果
    print(f"加载预测结果: {basename(pred_file)}")
    pred_data = read_ply(pred_file)
    pred_xyz = np.vstack((pred_data['x'], pred_data['y'], pred_data['z'])).T
    
    # 查找预测标签字段
    if 'pred' in pred_data.dtype.names:
        pred_labels = pred_data['pred']
    elif 'preds' in pred_data.dtype.names:
        pred_labels = pred_data['preds']
    elif 'class' in pred_data.dtype.names:
        pred_labels = pred_data['class']
    else:
        print(f"错误: 未找到预测标签字段")
        print(f"可用字段: {pred_data.dtype.names}")
        return
    
    # 打印统计信息
    print_label_statistics(gt_labels, "真实标签统计")
    print_label_statistics(pred_labels, "预测结果统计")
    
    # 计算准确率
    accuracy = np.mean(gt_labels == pred_labels)
    print(f"\n总体准确率: {accuracy * 100:.2f}%")
    
    # 计算每个类别的准确率
    print("\n各类别准确率:")
    print("-" * 60)
    for label in sorted(label_to_names.keys()):
        mask = gt_labels == label
        if mask.sum() > 0:
            class_acc = np.mean(pred_labels[mask] == label)
            label_name = label_to_names[label]
            print(f"{label_name:12s} ({label}): {class_acc * 100:5.2f}%")
    
    # 可视化
    if MATPLOTLIB_AVAILABLE:
        # 下采样
        if len(gt_xyz) > 50000:
            print(f"\n点云过大({len(gt_xyz)}点)，随机采样50000点用于显示...")
            indices = np.random.choice(len(gt_xyz), 50000, replace=False)
            gt_xyz = gt_xyz[indices]
            gt_labels = gt_labels[indices]
            pred_labels = pred_labels[indices]
        
        # 创建对比图
        fig = plt.figure(figsize=(18, 5))
        
        # 真实标签
        ax1 = fig.add_subplot(131, projection='3d')
        gt_colors = np.array([color_map.get(int(label), [0.5, 0.5, 0.5]) for label in gt_labels])
        ax1.scatter(gt_xyz[:, 0], gt_xyz[:, 1], gt_xyz[:, 2], c=gt_colors, s=1, alpha=0.6)
        ax1.set_title('真实标签')
        ax1.set_xlabel('X')
        ax1.set_ylabel('Y')
        ax1.set_zlabel('Z')
        
        # 预测结果
        ax2 = fig.add_subplot(132, projection='3d')
        pred_colors = np.array([color_map.get(int(label), [0.5, 0.5, 0.5]) for label in pred_labels])
        ax2.scatter(gt_xyz[:, 0], gt_xyz[:, 1], gt_xyz[:, 2], c=pred_colors, s=1, alpha=0.6)
        ax2.set_title('预测结果')
        ax2.set_xlabel('X')
        ax2.set_ylabel('Y')
        ax2.set_zlabel('Z')
        
        # 错误分布
        ax3 = fig.add_subplot(133, projection='3d')
        errors = (gt_labels != pred_labels)
        error_colors = np.zeros((len(errors), 3))
        error_colors[~errors] = [0, 1, 0]  # 正确 - 绿色
        error_colors[errors] = [1, 0, 0]   # 错误 - 红色
        ax3.scatter(gt_xyz[:, 0], gt_xyz[:, 1], gt_xyz[:, 2], c=error_colors, s=1, alpha=0.6)
        error_rate = errors.sum() / len(errors) * 100
        ax3.set_title(f'错误分布 (错误率: {error_rate:.2f}%)')
        ax3.set_xlabel('X')
        ax3.set_ylabel('Y')
        ax3.set_zlabel('Z')
        
        plt.tight_layout()
        plt.show()


def main():
    """主函数"""
    print("=" * 60)
    print("果树点云可视化工具（简化版）")
    print("=" * 60)
    
    if not MATPLOTLIB_AVAILABLE:
        print("\n错误: matplotlib未安装")
        print("安装方法: pip install matplotlib")
        print("\n只能显示统计信息，无法可视化")
    
    while True:
        print("\n请选择功能:")
        print("  1. 查看原始标注数据 (data/pointcloud_seg)")
        print("  2. 查看预处理数据 (original_ply)")
        print("  3. 查看下采样数据 (input_0.040)")
        print("  4. 查看预测结果 (test)")
        print("  5. 对比真实标签和预测结果")
        print("  6. 查看指定PLY文件")
        print("  0. 退出")
        print()
        
        choice = input("请输入选择 (0-6): ").strip()
        
        if choice == '0':
            print("再见！")
            break
        
        elif choice == '1':
            folder = 'data/pointcloud_seg'
            if not exists(folder):
                print(f"错误: 文件夹不存在: {folder}")
                continue
            
            files = [f for f in os.listdir(folder) if f.endswith('.ply')]
            if not files:
                print(f"错误: 未找到PLY文件")
                continue
            
            print(f"\n找到 {len(files)} 个文件:")
            for i, f in enumerate(files, 1):
                print(f"  {i}. {f}")
            
            idx = input(f"请选择文件 (1-{len(files)}): ").strip()
            try:
                idx = int(idx) - 1
                if 0 <= idx < len(files):
                    visualize_ply_file(join(folder, files[idx]))
            except:
                print("无效输入")
        
        elif choice == '2':
            folder = 'original_ply'
            if not exists(folder):
                print(f"错误: 文件夹不存在: {folder}")
                continue
            
            files = [f for f in os.listdir(folder) if f.endswith('.ply')]
            if not files:
                print(f"错误: 未找到PLY文件")
                continue
            
            print(f"\n找到 {len(files)} 个文件:")
            for i, f in enumerate(files, 1):
                print(f"  {i}. {f}")
            
            idx = input(f"请选择文件 (1-{len(files)}): ").strip()
            try:
                idx = int(idx) - 1
                if 0 <= idx < len(files):
                    visualize_ply_file(join(folder, files[idx]))
            except:
                print("无效输入")
        
        elif choice == '3':
            folder = 'input_0.040'
            if not exists(folder):
                print(f"错误: 文件夹不存在: {folder}")
                continue
            
            files = [f for f in os.listdir(folder) if f.endswith('.ply')]
            if not files:
                print(f"错误: 未找到PLY文件")
                continue
            
            print(f"\n找到 {len(files)} 个文件:")
            for i, f in enumerate(files, 1):
                print(f"  {i}. {f}")
            
            idx = input(f"请选择文件 (1-{len(files)}): ").strip()
            try:
                idx = int(idx) - 1
                if 0 <= idx < len(files):
                    visualize_ply_file(join(folder, files[idx]))
            except:
                print("无效输入")
        
        elif choice == '4':
            folder = 'test'
            if not exists(folder):
                print(f"错误: 文件夹不存在: {folder}")
                continue
            
            log_folders = [f for f in os.listdir(folder) if f.startswith('Log_')]
            if not log_folders:
                print(f"错误: 未找到测试结果")
                continue
            
            latest_log = sorted(log_folders)[-1]
            pred_folder = join(folder, latest_log, 'val_preds')
            
            if not exists(pred_folder):
                print(f"错误: 未找到预测结果文件夹")
                continue
            
            files = [f for f in os.listdir(pred_folder) if f.endswith('.ply')]
            if not files:
                print(f"错误: 未找到预测结果文件")
                continue
            
            print(f"\n最新测试结果: {latest_log}")
            print(f"找到 {len(files)} 个预测文件:")
            for i, f in enumerate(files, 1):
                print(f"  {i}. {f}")
            
            idx = input(f"请选择文件 (1-{len(files)}): ").strip()
            try:
                idx = int(idx) - 1
                if 0 <= idx < len(files):
                    visualize_ply_file(join(pred_folder, files[idx]))
            except:
                print("无效输入")
        
        elif choice == '5':
            gt_folder = 'original_ply'
            test_folder = 'test'
            
            if not exists(gt_folder):
                print(f"错误: 真实标签文件夹不存在: {gt_folder}")
                continue
            
            if not exists(test_folder):
                print(f"错误: 测试结果文件夹不存在: {test_folder}")
                continue
            
            log_folders = [f for f in os.listdir(test_folder) if f.startswith('Log_')]
            if not log_folders:
                print(f"错误: 未找到测试结果")
                continue
            
            latest_log = sorted(log_folders)[-1]
            pred_folder = join(test_folder, latest_log, 'val_preds')
            
            if not exists(pred_folder):
                print(f"错误: 未找到预测结果文件夹")
                continue
            
            pred_files = [f for f in os.listdir(pred_folder) if f.endswith('.ply')]
            if not pred_files:
                print(f"错误: 未找到预测结果文件")
                continue
            
            print(f"\n找到 {len(pred_files)} 个预测文件:")
            for i, f in enumerate(pred_files, 1):
                print(f"  {i}. {f}")
            
            idx = input(f"请选择文件 (1-{len(pred_files)}): ").strip()
            try:
                idx = int(idx) - 1
                if 0 <= idx < len(pred_files):
                    pred_file = join(pred_folder, pred_files[idx])
                    gt_file = join(gt_folder, pred_files[idx])
                    
                    if not exists(gt_file):
                        print(f"错误: 未找到对应的真实标签文件: {gt_file}")
                        continue
                    
                    compare_prediction(gt_file, pred_file)
            except:
                print("无效输入")
        
        elif choice == '6':
            file_path = input("请输入PLY文件路径: ").strip()
            if exists(file_path):
                visualize_ply_file(file_path)
            else:
                print(f"错误: 文件不存在: {file_path}")
        
        else:
            print("无效选择，请重新输入")


if __name__ == '__main__':
    main()





