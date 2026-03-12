"""
验证自适应采样修复
"""
import numpy as np

# 模拟数据
np.random.seed(42)
num_points = 10000
labels = np.random.choice([0, 1, 2], size=num_points, p=[0.0136, 0.2532, 0.7332])

print('=' * 70)
print('自适应采样修复验证')
print('=' * 70)

print('\n【原始标签分布】:')
print(f'  果实: {np.sum(labels == 0)} ({np.sum(labels == 0) / num_points * 100:.2f}%)')
print(f'  树体: {np.sum(labels == 1)} ({np.sum(labels == 1) / num_points * 100:.2f}%)')
print(f'  背景: {np.sum(labels == 2)} ({np.sum(labels == 2) / num_points * 100:.2f}%)')

# 模拟采样权重计算
fruit_sampling_factor = 10.0
weights = np.ones(num_points, dtype=np.float32)
fruit_mask = (labels == 0)
weights[fruit_mask] *= fruit_sampling_factor

print('\n【采样权重统计】:')
print(f'  果实权重均值: {np.mean(weights[labels == 0]):.6f}')
print(f'  树体权重均值: {np.mean(weights[labels == 1]):.6f}')
print(f'  背景权重均值: {np.mean(weights[labels == 2]):.6f}')

# 测试possibility初始化（修复后的方式）
possibility = np.random.rand(num_points) * 1e-3 / (weights + 1e-8)

print('\n【修复后的possibility统计】:')
print(f'  果实点possibility均值: {np.mean(possibility[labels == 0]):.8f}')
print(f'  树体点possibility均值: {np.mean(possibility[labels == 1]):.8f}')
print(f'  背景点possibility均值: {np.mean(possibility[labels == 2]):.8f}')

# 验证逻辑
fruit_poss = np.mean(possibility[labels == 0])
tree_poss = np.mean(possibility[labels == 1])
bg_poss = np.mean(possibility[labels == 2])

print('\n【验证结果】:')
if fruit_poss < tree_poss and fruit_poss < bg_poss:
    print('✓ 正确: 果实点possibility最小 → 被选中概率最高')
    print(f'  果实 < 树体: {fruit_poss:.8f} < {tree_poss:.8f}')
    print(f'  果实 < 背景: {fruit_poss:.8f} < {bg_poss:.8f}')
else:
    print('✗ 错误: possibility顺序不对')

# 模拟采样过程
print('\n【模拟采样过程】:')
print('  在空间采样中，每次选择min_possibility对应的点作为中心')
print('  由于果实点possibility最小，会优先选择果实点附近的区域')
print('  这样可以增加采样中果实点的比例')

print('\n' + '=' * 70)


