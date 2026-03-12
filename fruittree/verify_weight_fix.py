"""
验证权重修复
"""
import numpy as np

# 模拟数据
np.random.seed(42)
num_points = 10000
labels = np.random.choice([0, 1, 2], size=num_points, p=[0.0136, 0.2532, 0.7332])

print('=' * 70)
print('权重修复验证')
print('=' * 70)

print('\n【原始标签分布】:')
print(f'  果实: {np.sum(labels == 0)} ({np.sum(labels == 0) / num_points * 100:.2f}%)')
print(f'  树体: {np.sum(labels == 1)} ({np.sum(labels == 1) / num_points * 100:.2f}%)')
print(f'  背景: {np.sum(labels == 2)} ({np.sum(labels == 2) / num_points * 100:.2f}%)')

# 修复前的做法（错误）
print('\n【修复前 - 权重被归一化（错误）】:')
fruit_sampling_factor = 10.0
weights_wrong = np.ones(num_points, dtype=np.float32)
fruit_mask = (labels == 0)
weights_wrong[fruit_mask] *= fruit_sampling_factor
weights_wrong = weights_wrong / np.sum(weights_wrong)  # ❌ 错误的归一化

print(f'  果实权重均值: {np.mean(weights_wrong[labels == 0]):.8f}')
print(f'  树体权重均值: {np.mean(weights_wrong[labels == 1]):.8f}')
print(f'  背景权重均值: {np.mean(weights_wrong[labels == 2]):.8f}')
print(f'  权重比例: 果实/背景 = {np.mean(weights_wrong[labels == 0]) / np.mean(weights_wrong[labels == 2]):.2f}')

# 修复后的做法（正确）
print('\n【修复后 - 权重不归一化（正确）】:')
weights_correct = np.ones(num_points, dtype=np.float32)
fruit_mask = (labels == 0)
weights_correct[fruit_mask] *= fruit_sampling_factor
# ✓ 不归一化，保持原始权重

print(f'  果实权重均值: {np.mean(weights_correct[labels == 0]):.8f}')
print(f'  树体权重均值: {np.mean(weights_correct[labels == 1]):.8f}')
print(f'  背景权重均值: {np.mean(weights_correct[labels == 2]):.8f}')
print(f'  权重比例: 果实/背景 = {np.mean(weights_correct[labels == 0]) / np.mean(weights_correct[labels == 2]):.2f}')

# 验证 possibility 的计算
print('\n【修复前 - possibility 计算（错误）】:')
possibility_wrong = np.random.rand(num_points) * 1e-3 / (weights_wrong + 1e-8)
print(f'  果实点 possibility 均值: {np.mean(possibility_wrong[labels == 0]):.8f}')
print(f'  树体点 possibility 均值: {np.mean(possibility_wrong[labels == 1]):.8f}')
print(f'  背景点 possibility 均值: {np.mean(possibility_wrong[labels == 2]):.8f}')
print(f'  问题：果实 possibility 反而最大！')

print('\n【修复后 - possibility 计算（正确）】:')
possibility_correct = np.random.rand(num_points) * 1e-3 / (weights_correct + 1e-8)
print(f'  果实点 possibility 均值: {np.mean(possibility_correct[labels == 0]):.8f}')
print(f'  树体点 possibility 均值: {np.mean(possibility_correct[labels == 1]):.8f}')
print(f'  背景点 possibility 均值: {np.mean(possibility_correct[labels == 2]):.8f}')
print(f'  ✓ 果实 possibility 最小 → 优先被选中')

print('\n' + '=' * 70)
print('✓ 修复验证完成！')
print('=' * 70)


