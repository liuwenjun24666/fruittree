#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
将二进制 PLY 文件转换为 ASCII 格式，方便查看内容
完全独立版本，不依赖其他模块
"""

import os
import sys
import numpy as np
import argparse


def read_ply_binary(filename):
    """读取二进制PLY文件"""
    with open(filename, 'rb') as f:
        # 读取头部
        line = f.readline().decode('utf-8').strip()
        if line != 'ply':
            raise ValueError('不是有效的PLY文件')
        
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
        
        # 构建dtype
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
                dtype_list.append((name, '<f4'))
        
        # 读取数据
        f.seek(header_end)
        data = np.fromfile(f, dtype=np.dtype(dtype_list), count=vertex_count)
        
        return data, properties


def convert_to_ascii(input_file, output_file, max_points=None):
    """
    将二进制 PLY 转换为 ASCII 格式
    
    Args:
        input_file: 输入二进制 PLY 文件
        output_file: 输出 ASCII PLY 文件
        max_points: 最大显示点数（None 表示全部，用于预览）
    """
    print(f"\n{'='*70}")
    print(f"转换 PLY 文件为 ASCII 格式")
    print(f"{'='*70}\n")
    
    # 读取二进制文件
    try:
        data, properties = read_ply_binary(input_file)
        print(f"✓ 读取成功: {os.path.basename(input_file)}")
        print(f"  点数: {len(data):,}")
        print(f"  字段: {[name for name, _ in properties]}")
    except Exception as e:
        print(f"✗ 读取失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 确定要写入的点数
    if max_points and max_points < len(data):
        print(f"⚠ 仅转换前 {max_points:,} 个点（预览模式）")
        num_points = max_points
    else:
        num_points = len(data)
    
    # 确保输出目录存在
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"✓ 创建输出目录: {output_dir}")
    
    # 写入 ASCII 格式
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            # 写入头部
            f.write("ply\n")
            f.write("format ascii 1.0\n")
            f.write(f"element vertex {num_points}\n")
            
            # 写入属性
            for name, ptype in properties:
                f.write(f"property {ptype} {name}\n")
            
            f.write("end_header\n")
            
            # 写入数据
            print(f"正在写入数据...")
            for i in range(num_points):
                values = []
                for name, ptype in properties:
                    val = data[name][i]
                    # 处理NaN
                    if np.isnan(val):
                        val = 0
                    # 根据类型格式化
                    if ptype in ['float', 'float32', 'double', 'float64']:
                        values.append(f"{val:.6f}")
                    else:
                        values.append(f"{int(val)}")
                
                f.write(" ".join(values) + "\n")
                
                # 显示进度
                if (i + 1) % 10000 == 0:
                    print(f"  已写入 {i + 1:,}/{num_points:,} 个点...")
        
        file_size = os.path.getsize(output_file) / (1024 * 1024)
        
        print(f"\n✓ 转换完成！")
        print(f"  输出文件: {output_file}")
        print(f"  点数: {num_points:,}")
        print(f"  文件大小: {file_size:.2f} MB")
        print(f"  格式: ASCII")
        
        # 显示前几行内容预览
        if num_points <= 1000:  # 只有小文件才显示预览
            print(f"\n文件内容预览（前 10 行数据）:")
            print("-" * 70)
            with open(output_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                # 跳过头部，显示数据
                data_start = False
                count = 0
                for i, line in enumerate(lines):
                    if line.strip() == 'end_header':
                        data_start = True
                        continue
                    if data_start and count < 10:
                        print(f"  {count+1:3d}: {line.rstrip()}")
                        count += 1
                    if count >= 10:
                        break
        
        return True
        
    except Exception as e:
        print(f"\n✗ 写入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description='将二进制 PLY 文件转换为 ASCII 格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 完整转换
  python PLY转ASCII格式.py data/pointcloud_seg/sfm1_seg.ply -o data/pointcloud_seg_ascii/sfm1_seg_ascii.ply
  
  # 仅转换前 100 个点（预览）
  python PLY转ASCII格式.py data/pointcloud_seg/sfm1_seg.ply -o data/pointcloud_seg_ascii/preview.ply --max-points 100
        """
    )
    parser.add_argument('input', type=str, help='输入二进制 PLY 文件路径')
    parser.add_argument('-o', '--output', type=str, help='输出 ASCII PLY 文件路径（默认：输入文件名_ascii.ply）')
    parser.add_argument('-m', '--max-points', type=int, default=None,
                        help='最大转换点数（用于预览，默认：全部转换）')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"错误：输入文件不存在: {args.input}")
        return 1
    
    if args.output:
        output_file = args.output
    else:
        base_name = os.path.splitext(args.input)[0]
        output_file = base_name + '_ascii.ply'
    
    success = convert_to_ascii(args.input, output_file, args.max_points)
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
