"""
果树点云数据预处理脚本（纯Python版本，不依赖C++扩展）
功能：将CloudCompare标注的PLY文件转换为RandLA-Net训练格式
标签映射：
  - 0: 果实 (Fruit)
  - 1: 果树 (Tree - 包括树干、树枝、树叶等)
  - 2: 背景 (Background)
"""

from sklearn.neighbors import KDTree
from os.path import join, exists, dirname, abspath, basename
import numpy as np
import os, pickle, sys

# 添加父目录到路径
BASE_DIR = dirname(abspath(__file__))
ROOT_DIR = dirname(BASE_DIR)
sys.path.append(ROOT_DIR)

from helper_ply import read_ply, write_ply

# 配置路径
input_folder = join(BASE_DIR, 'data', 'pointcloud_seg')  # CloudCompare标注的PLY文件
original_pc_folder = join(BASE_DIR, 'original_ply')      # 转换后的PLY文件
sub_grid_size = 0.04                                      # 下采样网格大小
sub_pc_folder = join(BASE_DIR, 'input_{:.3f}'.format(sub_grid_size))

# 类别定义（三分类）
label_to_names = {
    0: 'fruit',      # 果实
    1: 'tree',       # 果树（除果实外的所有部分）
    2: 'background'  # 背景
}

print("=" * 60)
print("果树点云数据预处理（纯Python版本）")
print("=" * 60)
print(f"输入文件夹: {input_folder}")
print(f"输出文件夹: {original_pc_folder}")
print(f"下采样文件夹: {sub_pc_folder}")
print(f"下采样网格大小: {sub_grid_size}")
print(f"类别数量: {len(label_to_names)}")
print("=" * 60)


def grid_subsampling_python(points, features, labels, grid_size):
    """
    纯Python实现的网格下采样
    """
    # 计算网格索引
    grid_indices = np.floor(points / grid_size).astype(np.int32)
    
    # 创建唯一的网格键
    grid_keys = {}
    for i, grid_idx in enumerate(grid_indices):
        key = tuple(grid_idx)
        if key not in grid_keys:
            grid_keys[key] = []
        grid_keys[key].append(i)
    
    # 对每个网格单元取平均
    sub_points = []
    sub_features = []
    sub_labels = []
    
    for key, indices in grid_keys.items():
        # 取该网格内所有点的平均
        sub_points.append(np.mean(points[indices], axis=0))
        sub_features.append(np.mean(features[indices], axis=0))
        # 标签取众数
        unique, counts = np.unique(labels[indices], return_counts=True)
        sub_labels.append(unique[np.argmax(counts)])
    
    return np.array(sub_points), np.array(sub_features), np.array(sub_labels)


def process_ply_file(input_file, output_file):
    """
    处理单个PLY文件
    """
    print(f"\n正在处理: {basename(input_file)}")
    
    # 读取PLY文件
    try:
        data = read_ply(input_file)
    except Exception as e:
        print(f"  错误: 无法读取文件 - {e}")
        return False
    
    # 提取坐标、颜色和标签
    try:
        xyz = np.vstack((data['x'], data['y'], data['z'])).T
        
        # 尝试读取颜色信息
        if 'red' in data.dtype.names:
            colors = np.vstack((data['red'], data['green'], data['blue'])).T
        elif 'r' in data.dtype.names:
            colors = np.vstack((data['r'], data['g'], data['b'])).T
        else:
            print("  警告: 未找到颜色信息，使用默认白色")
            colors = np.ones((xyz.shape[0], 3)) * 128
        
        # 确保颜色值在0-255范围内
        if colors.max() <= 1.0:
            colors = (colors * 255).astype(np.uint8)
        else:
            colors = colors.astype(np.uint8)
        
        # 读取标签
        if 'scalar_Constant' in data.dtype.names:
            labels = data['scalar_Constant'].astype(np.uint8)
        elif 'scalar_Classification' in data.dtype.names:
            labels = data['scalar_Classification'].astype(np.uint8)
        elif 'classification' in data.dtype.names:
            labels = data['classification'].astype(np.uint8)
        elif 'class' in data.dtype.names:
            labels = data['class'].astype(np.uint8)
        elif 'label' in data.dtype.names:
            labels = data['label'].astype(np.uint8)
        else:
            print(f"  可用字段: {data.dtype.names}")
            print("  错误: 未找到标签字段，请检查PLY文件")
            return False
        
    except Exception as e:
        print(f"  错误: 数据提取失败 - {e}")
        print(f"  可用字段: {data.dtype.names}")
        return False
    
    # 统计标签分布
    unique_labels, counts = np.unique(labels, return_counts=True)
    print(f"  原始点数: {xyz.shape[0]:,}")
    print(f"  标签分布:")
    for label, count in zip(unique_labels, counts):
        label_name = label_to_names.get(label, 'unknown')
        print(f"    {label_name}({label}): {count:,} 点 ({count/xyz.shape[0]*100:.2f}%)")
    
    # 验证标签是否正确（应该是0,1,2）
    if not all(label in [0, 1, 2] for label in unique_labels):
        print(f"  警告: 发现非预期的标签值: {unique_labels}")
        print(f"  期望标签: 0=果实, 1=果树, 2=背景")
        return False
    
    # 归一化坐标（移到原点附近）
    xyz_min = np.amin(xyz, axis=0)
    xyz = xyz - xyz_min
    
    print(f"  坐标范围: X[{xyz[:,0].min():.2f}, {xyz[:,0].max():.2f}] "
          f"Y[{xyz[:,1].min():.2f}, {xyz[:,1].max():.2f}] "
          f"Z[{xyz[:,2].min():.2f}, {xyz[:,2].max():.2f}]")
    
    # 保存原始PLY文件
    write_ply(output_file, (xyz, colors, labels), 
              ['x', 'y', 'z', 'red', 'green', 'blue', 'class'])
    print(f"  ✓ 保存原始PLY: {basename(output_file)}")
    
    # 网格下采样（使用纯Python实现）
    print(f"  正在进行网格下采样 (grid_size={sub_grid_size})...")
    sub_xyz, sub_colors, sub_labels = grid_subsampling_python(
        xyz, colors.astype(np.float32), labels, sub_grid_size)
    
    sub_colors = sub_colors / 255.0  # 归一化颜色到[0,1]
    sub_labels = sub_labels.astype(np.uint8)
    
    print(f"  下采样后点数: {sub_xyz.shape[0]:,} ({sub_xyz.shape[0]/xyz.shape[0]*100:.2f}%)")
    
    # 统计下采样后的标签分布
    unique_labels_sub, counts_sub = np.unique(sub_labels, return_counts=True)
    print(f"  下采样后标签分布:")
    for label, count in zip(unique_labels_sub, counts_sub):
        label_name = label_to_names.get(label, 'unknown')
        print(f"    {label_name}({label}): {count:,} 点 ({count/sub_xyz.shape[0]*100:.2f}%)")
    
    # 保存下采样后的PLY文件
    sub_ply_file = join(sub_pc_folder, basename(output_file))
    write_ply(sub_ply_file, [sub_xyz, sub_colors, sub_labels], 
              ['x', 'y', 'z', 'red', 'green', 'blue', 'class'])
    print(f"  ✓ 保存下采样PLY: {basename(sub_ply_file)}")
    
    # 构建KDTree用于快速检索
    print(f"  正在构建KDTree...")
    search_tree = KDTree(sub_xyz)
    kd_tree_file = join(sub_pc_folder, basename(output_file)[:-4] + '_KDTree.pkl')
    with open(kd_tree_file, 'wb') as f:
        pickle.dump(search_tree, f)
    print(f"  ✓ 保存KDTree: {basename(kd_tree_file)}")
    
    # 保存投影索引（用于测试时重建完整点云）
    print(f"  正在计算投影索引...")
    proj_idx = np.squeeze(search_tree.query(xyz, return_distance=False))
    proj_idx = proj_idx.astype(np.int32)
    proj_save = join(sub_pc_folder, basename(output_file)[:-4] + '_proj.pkl')
    with open(proj_save, 'wb') as f:
        pickle.dump([proj_idx, labels], f)
    print(f"  ✓ 保存投影索引: {basename(proj_save)}")
    
    print(f"  ✓ 处理完成!")
    return True


if __name__ == '__main__':
    # 检查输入文件夹
    if not exists(input_folder):
        print(f"错误: 输入文件夹不存在: {input_folder}")
        sys.exit(1)
    
    # 获取所有PLY文件
    import glob
    ply_files = sorted(glob.glob(join(input_folder, '*.ply')))
    
    if len(ply_files) == 0:
        print(f"错误: 在 {input_folder} 中未找到PLY文件")
        sys.exit(1)
    
    print(f"\n找到 {len(ply_files)} 个PLY文件:")
    for i, f in enumerate(ply_files, 1):
        print(f"  {i}. {basename(f)}")
    
    # 处理所有文件
    success_count = 0
    for ply_file in ply_files:
        output_file = join(original_pc_folder, basename(ply_file))
        if process_ply_file(ply_file, output_file):
            success_count += 1
    
    print("\n" + "=" * 60)
    print(f"数据预处理完成!")
    print(f"成功处理: {success_count}/{len(ply_files)} 个文件")
    print("=" * 60)
    print(f"\n输出文件位置:")
    print(f"  - 原始PLY: {original_pc_folder}")
    print(f"  - 下采样数据: {sub_pc_folder}")
    print(f"\n下一步: 运行训练脚本")
    print(f"  python main_FruitTree.py --gpu 0 --test_tree 1 --mode train")
    print("=" * 60)
