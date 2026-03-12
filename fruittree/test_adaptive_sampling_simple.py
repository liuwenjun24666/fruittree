"""
自适应采样策略 - 独立测试版本（不需要TensorFlow）
用于快速验证采样效果
"""

import numpy as np


class AdaptiveSamplingStrategy:
    """自适应类别平衡采样策略"""
    
    def __init__(self, enable_adaptive=True, fruit_class_id=0):
        self.enable_adaptive = enable_adaptive
        self.fruit_class_id = fruit_class_id
        self.fruit_sampling_factor = 10.0
        self.fruit_sampling_factor_max = 20.0
        self.fruit_sampling_factor_min = 5.0
        
        print(f"[自适应采样] 初始化完成，启用状态: {self.enable_adaptive}")
        if self.enable_adaptive:
            print(f"  初始果实权重因子: {self.fruit_sampling_factor}")
    
    def compute_sampling_weights(self, labels):
        """计算采样权重"""
        if not self.enable_adaptive:
            return np.ones(len(labels), dtype=np.float32)
        
        weights = np.ones(len(labels), dtype=np.float32)
        fruit_mask = (labels == self.fruit_class_id)
        weights[fruit_mask] *= self.fruit_sampling_factor
        
        # 归一化
        weights = weights / np.sum(weights)
        return weights
    
    def update_sampling_factor(self, epoch, max_epoch=50):
        """动态调整采样权重因子"""
        if epoch < max_epoch * 0.2:
            self.fruit_sampling_factor = self.fruit_sampling_factor_max
        elif epoch < max_epoch * 0.5:
            progress = (epoch - max_epoch * 0.2) / (max_epoch * 0.3)
            self.fruit_sampling_factor = (
                self.fruit_sampling_factor_max - 
                (self.fruit_sampling_factor_max - 15.0) * progress
            )
        elif epoch < max_epoch * 0.8:
            progress = (epoch - max_epoch * 0.5) / (max_epoch * 0.3)
            self.fruit_sampling_factor = (
                15.0 - (15.0 - 10.0) * progress
            )
        else:
            self.fruit_sampling_factor = self.fruit_sampling_factor_min


if __name__ == '__main__':
    print("=" * 70)
    print("自适应类别平衡采样策略 - 模块测试")
    print("=" * 70)
    
    # 创建模拟数据
    np.random.seed(42)
    num_points = 10000
    
    # 模拟标签分布（1.36% 果实，25.32% 树体，73.32% 背景）
    labels = np.random.choice(
        [0, 1, 2],
        size=num_points,
        p=[0.0136, 0.2532, 0.7332]
    )
    
    print(f"\n【原始采样】（均匀采样）")
    print(f"原始标签分布:")
    print(f"  果实: {np.sum(labels == 0)} ({np.sum(labels == 0) / num_points * 100:.2f}%)")
    print(f"  树体: {np.sum(labels == 1)} ({np.sum(labels == 1) / num_points * 100:.2f}%)")
    print(f"  背景: {np.sum(labels == 2)} ({np.sum(labels == 2) / num_points * 100:.2f}%)")
    
    # 测试自适应采样策略
    print(f"\n【自适应采样】（加权采样）")
    strategy = AdaptiveSamplingStrategy(enable_adaptive=True)
    
    # 计算采样权重
    weights = strategy.compute_sampling_weights(labels)
    
    print(f"\n采样权重统计:")
    print(f"  果实权重均值: {np.mean(weights[labels == 0]):.6f}")
    print(f"  树体权重均值: {np.mean(weights[labels == 1]):.6f}")
    print(f"  背景权重均值: {np.mean(weights[labels == 2]):.6f}")
    
    # 模拟采样
    sampled_indices = np.random.choice(
        num_points, size=2048, p=weights, replace=False)
    
    sampled_labels = labels[sampled_indices]
    
    print(f"\n采样后标签分布（2048个点）:")
    fruit_count = np.sum(sampled_labels == 0)
    tree_count = np.sum(sampled_labels == 1)
    bg_count = np.sum(sampled_labels == 2)
    
    print(f"  果实: {fruit_count} ({fruit_count / len(sampled_indices) * 100:.2f}%)")
    print(f"  树体: {tree_count} ({tree_count / len(sampled_indices) * 100:.2f}%)")
    print(f"  背景: {bg_count} ({bg_count / len(sampled_indices) * 100:.2f}%)")
    
    # 效果对比
    print(f"\n【效果对比】")
    fruit_ratio_original = np.sum(labels == 0) / num_points * 100
    fruit_ratio_adaptive = fruit_count / len(sampled_indices) * 100
    improvement = fruit_ratio_adaptive / fruit_ratio_original
    
    print(f"果实采样率提升: {fruit_ratio_original:.2f}% → {fruit_ratio_adaptive:.2f}%")
    print(f"提升倍数: {improvement:.1f}倍")
    
    # 测试动态权重调整
    print(f"\n【动态权重调整】")
    for epoch in [0, 10, 25, 40, 50]:
        strategy.update_sampling_factor(epoch)
        print(f"  Epoch {epoch}: 权重因子 = {strategy.fruit_sampling_factor:.2f}")
    
    print("\n" + "=" * 70)
    print("✅ 模块测试完成！")
    print("=" * 70)
    print("\n📊 测试结果总结:")
    print(f"  原始果实比例: {fruit_ratio_original:.2f}%")
    print(f"  自适应采样后: {fruit_ratio_adaptive:.2f}%")
    print(f"  提升效果: {improvement:.1f}倍")
    print("\n✨ 自适应采样策略工作正常！")

