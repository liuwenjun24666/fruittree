"""
PLY文件修复工具（独立版本）
不依赖helper_ply，直接读写PLY文件
"""

import numpy as np
import os
from os.path import join, exists, basename
import argparse
import struct


def read_ply_header(filename):
    """读取PLY文件头部"""
    with open(filename, 'rb') as f:
        # 检查文件格式
        line = f.readline().decode('utf-8').strip()
        if line != 'ply':
            raise ValueError('不是有效的PLY文件')
        
        # 解析头部
        properties = []
        vertex_count = 0
        format_type = None
        
        while True:
            line = f.readline().decode('utf-8').strip()
            
            if line.startswith('format'):
                format_type = line.split()[1]
            elif line.startswith('element vertex'):
                vertex_count = int(line.split()[-1])
            elif line.startswith('property'):
                parts = line.split()
                prop_type = parts[1]
                prop_name = parts[2]
                properties.append((prop_name, prop_type))
            elif line == 'end_header':
                header_end = f.tell()
                break
        
        return vertex_count, properties, format_type, header_end


def read_ply_data(filename):
    """读取PLY文件数据"""
    vertex_count, properties, format_type, header_end = read_ply_header(filename)
    
    # 构建numpy dtype
    dtype_list = []
    for name, ptype in properties:
        if ptype in ['float', 'float32']:
            dtype_list.append((name, '<f4'))
        elif ptype in ['double', 'float64']:
            dtype_list.append((name, '<f8'))
        elif ptype in ['uchar', 'uint8']:
            dtype_list.append((name, 'u1'))
        elif ptype in ['char', 'int8']:
            dtype_list.append((name, 'i1'))
        elif ptype in ['ushort', 'uint16']:
            dtype_list.append((name, '<u2'))
        elif ptype in ['short', 'int16']:
            dtype_list.append((name, '<i2'))
        elif ptype in ['uint', 'uint32']:
            dtype_list.append((name, '<u4'))
        elif ptype in ['int', 'int32']:
            dtype_list.append((name, '<i4'))
        else:
            dtype_list.append((name, '<f4'))  # 默认float
    
    # 读取数据
    with open(filename, 'rb') as f:
        f.seek(header_end)
        
        if format_type == 'binary_little_endian':
            data = np.fromfile(f, dtype=np.dtype(dtype_list), count=vertex_count)
        elif format_type == 'ascii':
            # ASCII格式
            lines = f.read().decode('utf-8').strip().split('\n')
            data = np.zeros(vertex_count, dtype=np.dtype(dtype_list))
            for i, line in enumerate(lines[:vertex_count]):
                values = line.split()
                for j, (name, _) in enumerate(dtype_list):
                    data[name][i] = float(values[j])
        else:
            raise ValueError(f'不支持的格式: {format_type}')
    
    return data, properties


def write_ply_data(filename, data, properties):
    """写入PLY文件"""
    with open(filename, 'wb') as f:
        # 写入头部
        f.write(b'ply\n')
        f.write(b'format binary_little_endian 1.0\n')
        f.write(f'element vertex {len(data)}\n'.encode('utf-8'))
        
        # 写入属性
        for name, ptype in properties:
            f.write(f'property {ptype} {name}\n'.encode('utf-8'))
        
        f.write(b'end_header\n')
        
        # 写入数据
        data.tofile(f)


def view_ply_info(filename):
    """查看PLY文件信息"""
    print(f"\n{'='*80}")
    print(f"文件: {basename(filename)}")
    print(f"{'='*80}")
    
    try:
        data, properties = read_ply_data(filename)
        
        print(f"\n总点数: {len(data):,}")
        print(f"\n字段列表 ({len(properties)} 个):")
        print("-" * 80)
        print(f"{'字段名':<30} {'数据类型':<15} {'示例值':<20}")
        print("-" * 80)
        
        for name, ptype in properties:
            if len(data) > 0:
                example = data[name][0]
            else:
                example = "N/A"
            print(f"{name:<30} {ptype:<15} {str(example):<20}")
        
        # 检查标签字段
        label_fields = [name for name, _ in properties if 'class' in name.lower() or 'scalar' in name.lower() or 'label' in name.lower()]
        
        if label_fields:
            print(f"\n标签字段:")
            for field in label_fields:
                labels = data[field]
                
                # 检查NaN
                if np.issubdtype(labels.dtype, np.floating):
                    nan_count = np.isnan(labels).sum()
                    if nan_count > 0:
                        print(f"  ⚠️ {field}: 包含 {nan_count:,} 个NaN值 ({nan_count/len(labels)*100:.2f}%)")
                    else:
                        print(f"  ✅ {field}: 无NaN值")
                    
                    # 统计非NaN的标签
                    valid_labels = labels[~np.isnan(labels)]
                    if len(valid_labels) > 0:
                        unique, counts = np.unique(valid_labels, return_counts=True)
                        print(f"     唯一值: {unique}")
                        print(f"     数量: {counts}")
        else:
            print(f"\n⚠️ 未找到标签字段")
        
        return data, properties
        
    except Exception as e:
        print(f"\n❌ 读取失败: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def fix_ply_file(input_file, output_file=None, remove_nan=True, fill_value=0):
    """修复PLY文件"""
    print(f"\n正在修复: {basename(input_file)}")
    
    try:
        data, properties = read_ply_data(input_file)
        original_count = len(data)
        
        print(f"  原始点数: {original_count:,}")
        
        if original_count == 0:
            print(f"  ❌ 文件为空")
            return False
        
        # 查找标签字段
        label_field = None
        for name, _ in properties:
            if name == 'class' or 'scalar' in name.lower() and 'constant' in name.lower():
                label_field = name
                break
        
        if label_field is None:
            # 尝试其他可能的标签字段
            for name, _ in properties:
                if 'scalar' in name.lower() or 'label' in name.lower() or 'class' in name.lower():
                    label_field = name
                    break
        
        if label_field is None:
            print(f"  ⚠️ 未找到标签字段")
            print(f"  可用字段: {[name for name, _ in properties]}")
            return False
        
        print(f"  使用标签字段: {label_field}")
        
        labels = data[label_field].copy()
        
        # 检查NaN
        if np.issubdtype(labels.dtype, np.floating):
            nan_mask = np.isnan(labels)
            nan_count = nan_mask.sum()
            
            if nan_count > 0:
                print(f"  发现 {nan_count:,} 个NaN值 ({nan_count/original_count*100:.2f}%)")
                
                if remove_nan:
                    # 删除包含NaN的点
                    valid_mask = ~nan_mask
                    data = data[valid_mask]
                    print(f"  已删除NaN点，剩余: {len(data):,} 点")
                else:
                    # 填充NaN值
                    labels[nan_mask] = fill_value
                    data[label_field] = labels
                    print(f"  已将NaN填充为 {fill_value}")
            else:
                print(f"  ✅ 未发现NaN值")
        
        # 保存
        if output_file is None:
            output_file = input_file
        
        write_ply_data(output_file, data, properties)
        print(f"  ✅ 已保存到: {basename(output_file)}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 修复失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def fix_folder(folder_path, output_folder=None, remove_nan=True, fill_value=0):
    """修复文件夹中的所有PLY文件"""
    if not exists(folder_path):
        print(f"错误: 文件夹不存在: {folder_path}")
        return
    
    ply_files = sorted([f for f in os.listdir(folder_path) if f.endswith('.ply')])
    
    if not ply_files:
        print(f"错误: 在 {folder_path} 中未找到PLY文件")
        return
    
    print("=" * 80)
    print("PLY文件修复工具")
    print("=" * 80)
    print(f"\n找到 {len(ply_files)} 个PLY文件")
    print(f"修复模式: {'删除NaN点' if remove_nan else f'填充NaN为{fill_value}'}")
    
    if output_folder:
        if not exists(output_folder):
            os.makedirs(output_folder)
        print(f"输出文件夹: {output_folder}")
    else:
        print(f"输出: 覆盖原文件")
    
    # 修复每个文件
    success_count = 0
    for ply_file in ply_files:
        input_path = join(folder_path, ply_file)
        output_path = join(output_folder, ply_file) if output_folder else None
        
        if fix_ply_file(input_path, output_path, remove_nan, fill_value):
            success_count += 1
    
    print("\n" + "=" * 80)
    print(f"修复完成: {success_count}/{len(ply_files)} 个文件成功")
    print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='PLY文件修复工具')
    parser.add_argument('--input', type=str, help='输入PLY文件或文件夹路径')
    parser.add_argument('--output', type=str, help='输出PLY文件或文件夹路径（不指定则覆盖原文件）')
    parser.add_argument('--folder', type=str, default='data/pointcloud_seg', help='默认文件夹路径')
    parser.add_argument('--mode', type=str, choices=['remove', 'fill', 'view'], default='fill', 
                       help='处理模式: remove(删除NaN), fill(填充NaN), view(仅查看)')
    parser.add_argument('--fill-value', type=int, default=0, 
                       help='填充NaN时使用的值（默认0）')
    
    args = parser.parse_args()
    
    # 确定输入路径
    if args.input:
        input_path = args.input
    else:
        input_path = args.folder
    
    if not exists(input_path):
        print(f"错误: 路径不存在: {input_path}")
        return
    
    # 查看模式
    if args.mode == 'view':
        if os.path.isfile(input_path):
            view_ply_info(input_path)
        else:
            ply_files = sorted([join(input_path, f) for f in os.listdir(input_path) if f.endswith('.ply')])
            for ply_file in ply_files:
                view_ply_info(ply_file)
        return
    
    # 修复模式
    remove_nan = (args.mode == 'remove')
    
    if os.path.isfile(input_path):
        fix_ply_file(input_path, args.output, remove_nan, args.fill_value)
    else:
        fix_folder(input_path, args.output, remove_nan, args.fill_value)


if __name__ == '__main__':
    main()
