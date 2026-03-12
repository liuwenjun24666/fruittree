"""
自适应类别平衡采样策略模块
创新点2：自适应类别平衡采样

【新增模块】2024-XX-XX
【修改人】AI Assistant
【修改原因】解决果实点数占比极低（1.36%）导致的类别不平衡问题

功能：
1. 基于标签的加权采样（提高果实点采样率）
2. 动态采样权重调整（根据训练进度调整）
3. 困难样本挖掘（基于预测不确定性）
4. 采样统计与监控

安全约束：
- 所有功能封装为独立类/函数，不修改原代码
- 通过配置开关控制是否启用自适应采样
- 原采样逻辑保留，新采样作为可选替代方案
"""

import numpy as np
import tensorflow as tf
from os.path import join, exists
import time


class AdaptiveSamplingStrategy:
    """
    自适应类别平衡采样策略
    
    【新增类】2024-XX-XX
    【功能】实现基于标签权重和不确定性的自适应采样
    """
    
    def __init__(self, enable_adaptive=True, fruit_class_id=0):
        """
        初始化自适应采样策略
        
        参数:
            enable_adaptive: 是否启用自适应采样（默认True）
            fruit_class_id: 果实类别ID（默认0）
        """
        self.enable_adaptive = enable_adaptive
        self.fruit_class_id = fruit_class_id
        
        # 采样权重参数
        self.fruit_sampling_factor = 1.5  # 初始果实权重因子（最温和，1.5倍）
        self.fruit_sampling_factor_max = 2.0  # 最大权重因子（2倍）
        self.fruit_sampling_factor_min = 1.2  # 最小权重因子（1.2倍）
        
        # 训练进度相关
        self.current_epoch = 0
        self.max_epoch = 50
        
        # 采样统计
        self.sampling_stats = {
            'total_samples': 0,
            'fruit_samples': 0,
            'tree_samples': 0,
            'background_samples': 0,
            'fruit_sample_ratio': 0.0
        }
        
        # 困难样本挖掘参数
        self.use_uncertainty_mining = True
        self.uncertainty_threshold = 0.5
        self.uncertainty_weight_factor = 2.0
        
        print(f"[自适应采样] 初始化完成，启用状态: {self.enable_adaptive}")
        if self.enable_adaptive:
            print(f"  初始果实权重因子: {self.fruit_sampling_factor}")
            print(f"  困难样本挖掘: {self.use_uncertainty_mining}")
    
    def compute_sampling_weights(self, labels, use_uncertainty=False, predictions=None):
        """
        计算采样权重
        
        【新增函数】2024-XX-XX
        【功能】基于标签和不确定性计算每个点的采样权重
        
        参数:
            labels: 点云标签 [N]
            use_uncertainty: 是否使用不确定性权重
            predictions: 预测概率（用于计算不确定性）[N, num_classes]
        
        返回:
            sampling_weights: 采样权重 [N]
        """
        if not self.enable_adaptive:
            # 未启用自适应采样时，返回均匀权重
            return np.ones(len(labels), dtype=np.float32)
        
        # 初始化权重
        weights = np.ones(len(labels), dtype=np.float32)
        
        # 基于标签的权重调整
        fruit_mask = (labels == self.fruit_class_id)
        weights[fruit_mask] *= self.fruit_sampling_factor
        
        # 基于不确定性的权重调整
        if use_uncertainty and predictions is not None:
            uncertainty_weights = self._compute_uncertainty_weights(predictions)
            weights *= uncertainty_weights
        
        # 【修复】不要归一化权重！
        # 权重应该保持原始的相对大小关系
        # 果实权重 = 10.0, 其他权重 = 1.0
        # 不要改变这个比例
        
        return weights
    
    def _compute_uncertainty_weights(self, predictions):
        """
        计算基于预测不确定性的权重
        
        【新增函数】2024-XX-XX
        【功能】高不确定性区域增加采样权重
        
        参数:
            predictions: 预测概率 [N, num_classes]
        
        返回:
            uncertainty_weights: 不确定性权重 [N]
        """
        # 计算预测熵（不确定性度量）
        probs = predictions / np.sum(predictions, axis=1, keepdims=True)
        entropy = -np.sum(probs * np.log(probs + 1e-8), axis=1)
        
        # 归一化熵到[0, 1]
        entropy_normalized = entropy / np.log(predictions.shape[1])
        
        # 转换为权重：高熵（高不确定性）→ 高权重
        uncertainty_weights = 1.0 + entropy_normalized * self.uncertainty_weight_factor
        
        return uncertainty_weights
    
    def update_sampling_factor(self, epoch):
        """
        根据训练进度动态调整采样权重因子
        
        【新增函数】2024-XX-XX
        【功能】前期高权重充分学习，后期逐步降低避免过拟合
        
        参数:
            epoch: 当前训练轮数
        """
        self.current_epoch = epoch
        
        # 分段调整策略
        if epoch < self.max_epoch * 0.2:
            # 前20%：最高权重
            self.fruit_sampling_factor = self.fruit_sampling_factor_max
        elif epoch < self.max_epoch * 0.5:
            # 20%-50%：线性递减
            progress = (epoch - self.max_epoch * 0.2) / (self.max_epoch * 0.3)
            self.fruit_sampling_factor = (
                self.fruit_sampling_factor_max - 
                (self.fruit_sampling_factor_max - 15.0) * progress
            )
        elif epoch < self.max_epoch * 0.8:
            # 50%-80%：继续递减
            progress = (epoch - self.max_epoch * 0.5) / (self.max_epoch * 0.3)
            self.fruit_sampling_factor = (
                15.0 - (15.0 - 10.0) * progress
            )
        else:
            # 80%+：最低权重
            self.fruit_sampling_factor = self.fruit_sampling_factor_min
        
        print(f"[自适应采样] Epoch {epoch}: 果实权重因子 = {self.fruit_sampling_factor:.2f}")
    
    def create_weighted_possibility(self, labels, num_points):
        """
        创建加权的可能性数组（用于空间采样）
        
        【新增函数】2024-XX-XX
        【功能】基于权重初始化可能性数组，影响空间采样概率
        
        参数:
            labels: 点云标签 [N]
            num_points: 点数
        
        返回:
            weighted_possibility: 加权可能性 [N]
        """
        # 计算采样权重
        weights = self.compute_sampling_weights(labels)
        
        # 初始化可能性
        # possibility越小，被选中概率越高（通过argmin选择）
        # 权重高 → possibility小 → 被选中概率高
        # 因此：possibility = random / weights（权重高时possibility小）
        weighted_possibility = np.random.rand(num_points) * 1e-3 / (weights + 1e-8)
        
        return weighted_possibility
    
    def update_sampling_statistics(self, labels, sampled_indices):
        """
        更新采样统计信息
        
        【新增函数】2024-XX-XX
        【功能】记录采样统计，用于监控和调试
        
        参数:
            labels: 完整点云标签 [N]
            sampled_indices: 采样点索引 [M]
        """
        sampled_labels = labels[sampled_indices]
        
        self.sampling_stats['total_samples'] = len(sampled_indices)
        self.sampling_stats['fruit_samples'] = np.sum(sampled_labels == self.fruit_class_id)
        self.sampling_stats['tree_samples'] = np.sum(sampled_labels == 1)
        self.sampling_stats['background_samples'] = np.sum(sampled_labels == 2)
        
        if len(sampled_indices) > 0:
            self.sampling_stats['fruit_sample_ratio'] = (
                self.sampling_stats['fruit_samples'] / len(sampled_indices) * 100
            )
    
    def print_sampling_statistics(self):
        """
        打印采样统计信息
        
        【新增函数】2024-XX-XX
        【功能】输出采样统计，便于监控
        """
        print(f"\n[自适应采样] 采样统计:")
        print(f"  总采样点数: {self.sampling_stats['total_samples']}")
        print(f"  果实点数: {self.sampling_stats['fruit_samples']} "
              f"({self.sampling_stats['fruit_sample_ratio']:.2f}%)")
        print(f"  树体点数: {self.sampling_stats['tree_samples']}")
        print(f"  背景点数: {self.sampling_stats['background_samples']}")


class AdaptiveBatchGenerator:
    """
    自适应批次生成器
    
    【新增类】2024-XX-XX
    【功能】集成自适应采样的批次数据生成
    """
    
    def __init__(self, dataset, config, adaptive_strategy=None):
        """
        初始化自适应批次生成器
        
        参数:
            dataset: 数据集对象
            config: 配置对象
            adaptive_strategy: AdaptiveSamplingStrategy 实例
        """
        self.dataset = dataset
        self.config = config
        self.adaptive_strategy = adaptive_strategy or AdaptiveSamplingStrategy()
        
        # 缓存采样权重
        self.sampling_weights_cache = {}
    
    def get_batch_gen_adaptive(self, split='training'):
        """
        生成自适应批次数据
        
        【新增函数】2024-XX-XX
        【功能】使用自适应采样生成训练/验证批次
        
        参数:
            split: 'training' 或 'validation'
        
        返回:
            gen_func: 生成器函数
            gen_types: TensorFlow数据类型
            gen_shapes: 数据形状
        """
        if split == 'training':
            num_per_epoch = self.config.train_steps * self.config.batch_size
        elif split == 'validation':
            num_per_epoch = self.config.val_steps * self.config.val_batch_size
        else:
            raise ValueError(f"Unknown split: {split}")
        
        # 初始化可能性和权重
        self.possibility = {}
        self.min_possibility = {}
        self.sampling_weights = {}
        
        for i, tree in enumerate(self.dataset.input_colors[split]):
            labels = self.dataset.input_labels[split][i]
            
            # 计算采样权重
            weights = self.adaptive_strategy.compute_sampling_weights(labels)
            self.sampling_weights[split] = weights
            
            # 创建加权可能性
            weighted_possibility = self.adaptive_strategy.create_weighted_possibility(
                labels, len(labels))
            
            self.possibility[split] = [weighted_possibility]
            self.min_possibility[split] = [float(np.min(weighted_possibility))]
        
        def spatially_regular_gen_adaptive():
            """自适应空间采样生成器"""
            for i in range(num_per_epoch):
                # 选择最小可能性的点云
                cloud_idx = int(np.argmin(self.min_possibility[split]))
                point_ind = np.argmin(self.possibility[split][cloud_idx])
                
                points = np.array(self.dataset.input_trees[split][cloud_idx].data, copy=False)
                center_point = points[point_ind, :].reshape(1, -1)
                
                # 添加噪声
                noise = np.random.normal(scale=self.config.noise_init / 10, size=center_point.shape)
                pick_point = center_point + noise.astype(center_point.dtype)
                
                # KNN查询
                if len(points) < self.config.num_points:
                    queried_idx = self.dataset.input_trees[split][cloud_idx].query(
                        pick_point, k=len(points))[1][0]
                else:
                    queried_idx = self.dataset.input_trees[split][cloud_idx].query(
                        pick_point, k=self.config.num_points)[1][0]
                
                # 随机打乱
                from helper_tool import DataProcessing as DP
                queried_idx = DP.shuffle_idx(queried_idx)
                
                # 提取数据
                queried_pc_xyz = points[queried_idx]
                queried_pc_xyz = queried_pc_xyz - pick_point
                queried_pc_colors = self.dataset.input_colors[split][cloud_idx][queried_idx]
                queried_pc_labels = self.dataset.input_labels[split][cloud_idx][queried_idx]
                
                # 更新可能性
                dists = np.sum(np.square((points[queried_idx] - pick_point).astype(np.float32)), axis=1)
                delta = np.square(1 - dists / np.max(dists))
                self.possibility[split][cloud_idx][queried_idx] += delta
                self.min_possibility[split][cloud_idx] = float(np.min(self.possibility[split][cloud_idx]))
                
                # 数据增强
                if len(points) < self.config.num_points:
                    queried_pc_xyz, queried_pc_colors, queried_idx, queried_pc_labels = \
                        DP.data_aug(queried_pc_xyz, queried_pc_colors, queried_pc_labels, 
                                   queried_idx, self.config.num_points)
                
                yield (queried_pc_xyz.astype(np.float32),
                       queried_pc_colors.astype(np.float32),
                       queried_pc_labels,
                       queried_idx.astype(np.int32),
                       np.array([cloud_idx], dtype=np.int32))
        
        gen_func = spatially_regular_gen_adaptive
        gen_types = (tf.float32, tf.float32, tf.int32, tf.int32, tf.int32)
        gen_shapes = ([None, 3], [None, 3], [None], [None], [None])
        
        return gen_func, gen_types, gen_shapes


# ============================================================================
# 辅助函数：用于集成到现有代码
# ============================================================================

def create_adaptive_sampling_strategy(config, enable_adaptive=True):
    """
    创建自适应采样策略实例
    
    【新增函数】2024-XX-XX
    【功能】便捷函数，用于在main_FruitTree.py中创建采样策略
    
    参数:
        config: 配置对象
        enable_adaptive: 是否启用自适应采样
    
    返回:
        AdaptiveSamplingStrategy 实例
    """
    return AdaptiveSamplingStrategy(
        enable_adaptive=enable_adaptive,
        fruit_class_id=0  # 果实类别ID
    )


def create_adaptive_batch_generator(dataset, config, adaptive_strategy=None):
    """
    创建自适应批次生成器
    
    【新增函数】2024-XX-XX
    【功能】便捷函数，用于在main_FruitTree.py中创建批次生成器
    
    参数:
        dataset: 数据集对象
        config: 配置对象
        adaptive_strategy: AdaptiveSamplingStrategy 实例（可选）
    
    返回:
        AdaptiveBatchGenerator 实例
    """
    if adaptive_strategy is None:
        adaptive_strategy = create_adaptive_sampling_strategy(config)
    
    return AdaptiveBatchGenerator(dataset, config, adaptive_strategy)


# ============================================================================
# 模块测试代码
# ============================================================================

if __name__ == '__main__':
    """
    模块测试
    """
    print("=" * 70)
    print("自适应类别平衡采样策略 - 模块测试")
    print("=" * 70)
    
    # 创建模拟数据
    np.random.seed(42)
    num_points = 10000
    
    # 模拟标签分布（1.36% 果实，25.32% 树体，73.32% 背景）
    # 注意：概率必须精确相加为1.0
    labels = np.random.choice(
        [0, 1, 2],
        size=num_points,
        p=[0.0136, 0.2532, 0.7332]
    )
    
    print(f"\n[测试] 原始标签分布:")
    print(f"  果实: {np.sum(labels == 0)} ({np.sum(labels == 0) / num_points * 100:.2f}%)")
    print(f"  树体: {np.sum(labels == 1)} ({np.sum(labels == 1) / num_points * 100:.2f}%)")
    print(f"  背景: {np.sum(labels == 2)} ({np.sum(labels == 2) / num_points * 100:.2f}%)")
    
    # 测试自适应采样策略
    strategy = AdaptiveSamplingStrategy(enable_adaptive=True)
    
    # 计算采样权重
    weights = strategy.compute_sampling_weights(labels)
    
    print(f"\n[测试] 采样权重统计:")
    print(f"  果实权重均值: {np.mean(weights[labels == 0]):.4f}")
    print(f"  树体权重均值: {np.mean(weights[labels == 1]):.4f}")
    print(f"  背景权重均值: {np.mean(weights[labels == 2]):.4f}")
    
    # 模拟采样
    sampled_indices = np.random.choice(
        num_points, size=2048, p=weights, replace=False)
    
    sampled_labels = labels[sampled_indices]
    
    print(f"\n[测试] 采样后标签分布（2048个点）:")
    print(f"  果实: {np.sum(sampled_labels == 0)} ({np.sum(sampled_labels == 0) / len(sampled_indices) * 100:.2f}%)")
    print(f"  树体: {np.sum(sampled_labels == 1)} ({np.sum(sampled_labels == 1) / len(sampled_indices) * 100:.2f}%)")
    print(f"  背景: {np.sum(sampled_labels == 2)} ({np.sum(sampled_labels == 2) / len(sampled_indices) * 100:.2f}%)")
    
    # 测试动态权重调整
    print(f"\n[测试] 动态权重调整:")
    for epoch in [0, 10, 25, 40, 50]:
        strategy.update_sampling_factor(epoch)
        print(f"  Epoch {epoch}: 权重因子 = {strategy.fruit_sampling_factor:.2f}")
    
    # 测试不确定性权重
    print(f"\n[测试] 不确定性权重计算:")
    predictions = np.random.dirichlet([1, 1, 1], size=num_points)
    uncertainty_weights = strategy._compute_uncertainty_weights(predictions)
    print(f"  不确定性权重范围: [{np.min(uncertainty_weights):.4f}, {np.max(uncertainty_weights):.4f}]")
    print(f"  不确定性权重均值: {np.mean(uncertainty_weights):.4f}")
    
    print("\n" + "=" * 70)
    print("模块测试完成！")
    print("=" * 70)

