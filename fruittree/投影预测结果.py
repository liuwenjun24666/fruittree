"""
将预测结果投影回原始点云
生成包含坐标、颜色和预测标签的完整PLY文件
"""

import numpy as np
import os
import sys
import argparse


def read_ply_binary(filename):
    """读取二进制PLY文件"""
    with open(filename, 'rb') as f:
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
        
        f.seek(header_end)
        data = np.fromfile(f, dtype=np.dtype(dtype_list), count=vertex_count)
        
        return data, properties


def write_ply_binary(filename, data, properties):
    """写入二进制PLY文件"""
    with open(filename, 'wb') as f:
        f.write(b'ply\n')
        f.write(b'format binary_little_endian 1.0\n')
        f.write(f'element vertex {len(data)}\n'.encode('utf-8'))
        
        for name, ptype in properties:
            f.write(f'property {ptype} {name}\n'.encode('utf-8'))
        
        f.write(b'end_header\n')
        data.tofile(f)


def merge_prediction_with_original(original_file, prediction_file, output_file):
    """
    将预测结果合并到原始点云
    
    Args:
        original_file: 原始点云文件（包含坐标和颜色）
        prediction_file: 预测结果文件（只有pred和label）
        output_file: 输出文件（完整点云+预测标签）
    """
    
    print(f"\n{'='*70}")
    print(f"合并预测结果到原始点云")
    print(f"{'='*70}\n")
    
    # 读取原始点云
    print(f"读取原始点云: {os.path.basename(original_file)}")
    try:
        original_data, original_props = read_ply_binary(original_file)
        print(f"  ✓ 点数: {len(original_data):,}")
        print(f"  ✓ 字段: {[name for name, _ in original_props]}")
    except Exception as e:
        print(f"  ✗ 读取失败: {e}")
        return False
    
    # 读取预测结果
    print(f"\n读取预测结果: {os.path.basename(prediction_file)}")
    try:
        pred_data, pred_props = read_ply_binary(prediction_file)
        print(f"  ✓ 点数: {len(pred_data):,}")
        print(f"  ✓ 字段: {[name for name, _ in pred_props]}")
    except Exception as e:
        print(f"  ✗ 读取失败: {e}")
        return False
    
    # 检查点数是否一致
    if len(original_data) != len(pred_data):
        print(f"\n✗ 错误: 点数不一致！")
        print(f"  原始点云: {len(original_data):,} 点")
        print(f"  预测结果: {len(pred_data):,} 点")
        return False
    
    # 构建新的数据结构
    print(f"\n合并数据...")
    
    # 新的属性列表
    new_properties = []
    dtype_list = []
    
    # 添加原始点云的坐标和颜色
    for name, ptype in original_props:
        if name in ['x', 'y', 'z', 'red', 'green', 'blue']:
            new_properties.append((name, ptype))
            if ptype in ['float', 'float32']:
                dtype_list.append((name, '<f4'))
            elif ptype in ['uchar', 'uint8']:
                dtype_list.append((name, 'u1'))
    
    # 添加预测标签
    new_properties.append(('pred', 'uchar'))
    dtype_list.append(('pred', 'u1'))
    
    # 添加真实标签（如果有）
    if 'label' in [name for name, _ in pred_props]:
        new_properties.append(('label', 'uchar'))
        dtype_list.append(('label', 'u1'))
    
    # 创建新数据
    new_data = np.zeros(len(original_data), dtype=np.dtype(dtype_list))
    
    # 复制坐标和颜色
    for name, _ in new_properties:
        if name in original_data.dtype.names:
            new_data[name] = original_data[name]
    
    # 复制预测标签
    new_data['pred'] = pred_data['pred']
    if 'label' in pred_data.dtype.names:
        new_data['label'] = pred_data['label']
    
    # 保存
    print(f"\n保存合并结果: {output_file}")
    try:
        # 确保输出目录存在
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        write_ply_binary(output_file, new_data, new_properties)
        
        file_size = os.path.getsize(output_file) / (1024 * 1024)
        
        print(f"  ✓ 保存成功")
        print(f"  ✓ 文件大小: {file_size:.2f} MB")
        print(f"  ✓ 点数: {len(new_data):,}")
        print(f"  ✓ 字段: {[name for name, _ in new_properties]}")
        
        # 统计预测结果
        print(f"\n预测结果统计:")
        unique, counts = np.unique(new_data['pred'], return_counts=True)
        label_names = {0: '果实', 1: '果树', 2: '背景'}
        for label, count in zip(unique, counts):
            percentage = count / len(new_data) * 100
            label_name = label_names.get(int(label), f'未知({int(label)})')
            print(f"  {label_name}: {count:,} 点 ({percentage:.2f}%)")
        
        return True
        
    except Exception as e:
        print(f"  ✗ 保存失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description='将预测结果投影回原始点云',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python 投影预测结果.py \\
    --original original_ply/sfm1_seg.ply \\
    --prediction test/Log_xxx/val_preds/sfm1_seg.ply \\
    --output test/Log_xxx/val_preds/sfm1_seg_visual.ply
        """
    )
    parser.add_argument('--original', type=str, required=True,
                       help='原始点云文件路径（包含坐标和颜色）')
    parser.add_argument('--prediction', type=str, required=True,
                       help='预测结果文件路径（只有pred和label）')
    parser.add_argument('--output', type=str, required=True,
                       help='输出文件路径（完整点云+预测标签）')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.original):
        print(f"错误: 原始文件不存在: {args.original}")
        return 1
    
    if not os.path.exists(args.prediction):
        print(f"错误: 预测文件不存在: {args.prediction}")
        return 1
    
    success = merge_prediction_with_original(args.original, args.prediction, args.output)
    
    if success:
        print(f"\n{'='*70}")
        print(f"✓ 完成！")
        print(f"{'='*70}")
        print(f"\n现在可以用CloudCompare打开查看:")
        print(f"  {args.output}")
        print(f"\n在CloudCompare中:")
        print(f"  - 'pred' 字段是预测标签")
        print(f"  - 'label' 字段是真实标签")
        print(f"  - 可以对比两者的差异")
        print(f"{'='*70}\n")
        return 0
    else:
        return 1


if __name__ == '__main__':
    sys.exit(main())


