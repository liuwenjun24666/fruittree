"""
级联式小目标检测分割框架
创新点4：级联式小目标检测分割框架

【新增模块】2024-XX-XX
【修改人】AI Assistant
【修改原因】实现两阶段级联分割：先粗分割定位候选区域，再精细分割提高小目标精度

功能：
1. 第一阶段：粗分割网络（低分辨率，快速定位候选区域）
2. 第二阶段：精细分割网络（高分辨率，精确分割候选区域）
3. 基于颜色相似度的候选区域扩展
4. 两阶段结果融合

安全约束：
- 所有功能封装为独立类/函数，不修改原代码
- 通过配置开关控制是否启用级联框架
"""

import numpy as np
from sklearn.cluster import DBSCAN
from scipy.spatial import cKDTree
import tensorflow as tf
from os.path import join, exists
import pickle
import time


class CascadeFruitSegmentation:
    """
    级联式果实分割框架
    
    【新增类】2024-XX-XX
    【功能】实现两阶段级联分割策略
    """
    
    def __init__(self, coarse_config, fine_config, enable_cascade=True):
        """
        初始化级联框架
        
        参数:
            coarse_config: 粗分割网络配置（低分辨率）
            fine_config: 精细分割网络配置（高分辨率）
            enable_cascade: 是否启用级联框架（默认True）
        """
        self.enable_cascade = enable_cascade
        self.coarse_config = coarse_config
        self.fine_config = fine_config
        
        # 级联框架参数
        self.confidence_threshold = 0.3  # 果实候选区域置信度阈值
        self.expansion_radius = 0.1  # 候选区域扩展半径（米）
        self.color_similarity_threshold = 0.7  # 颜色相似度阈值
        self.min_candidate_points = 10  # 最小候选点数
        
        print(f"[级联框架] 初始化完成，启用状态: {self.enable_cascade}")
        if self.enable_cascade:
            print(f"  粗分割配置: sub_grid={coarse_config.sub_grid_size}, num_points={coarse_config.num_points}")
            print(f"  精细分割配置: sub_grid={fine_config.sub_grid_size}, num_points={fine_config.num_points}")
    
    def extract_fruit_candidates(self, point_cloud, predictions, colors=None):
        """
        提取果实候选区域
        
        【新增函数】2024-XX-XX
        【功能】基于预测置信度和空间连续性提取果实候选区域
        
        参数:
            point_cloud: 点云数据 [N, 3] (xyz) 或 [N, 6] (xyz+RGB)
            predictions: 预测概率 [N, num_classes]
            colors: 颜色信息 [N, 3] (RGB)，可选
        
        返回:
            candidate_indices: 候选区域点索引列表
        """
        if not self.enable_cascade:
            return []
        
        # 获取果实类别概率（假设类别0为果实）
        fruit_probs = predictions[:, 0]
        
        # 高置信度果实点
        high_conf_mask = fruit_probs > self.confidence_threshold
        high_conf_indices = np.where(high_conf_mask)[0]
        
        if len(high_conf_indices) < self.min_candidate_points:
            return []
        
        # 提取高置信度点
        candidate_points = point_cloud[high_conf_indices]
        
        # 空间聚类（DBSCAN）去除噪声点
        if len(candidate_points) > 0:
            clustering = DBSCAN(eps=0.05, min_samples=3).fit(candidate_points[:, :3])
            cluster_labels = clustering.labels_
            
            # 保留属于有效聚类的点（排除噪声点 label=-1）
            valid_cluster_mask = cluster_labels >= 0
            if np.sum(valid_cluster_mask) < self.min_candidate_points:
                return []
            
            valid_candidate_indices = high_conf_indices[valid_cluster_mask]
        else:
            valid_candidate_indices = high_conf_indices
        
        return valid_candidate_indices
    
    def expand_neighborhood_by_color(self, point_cloud, seed_indices, colors, kdtree=None):
        """
        基于颜色相似度扩展候选区域
        
        【新增函数】2024-XX-XX
        【功能】根据颜色相似度自适应扩展候选区域范围
        
        参数:
            point_cloud: 完整点云 [N, 3] (xyz) 或 [N, 6] (xyz+RGB)
            seed_indices: 种子点索引
            colors: 颜色信息 [N, 3] (RGB)
            kdtree: 预构建的KDTree（可选，用于加速）
        
        返回:
            expanded_indices: 扩展后的候选区域点索引
        """
        if not self.enable_cascade or len(seed_indices) == 0:
            return seed_indices
        
        # 构建KDTree（如果未提供）
        if kdtree is None:
            kdtree = cKDTree(point_cloud[:, :3])
        
        expanded_indices_set = set(seed_indices)
        
        # 对每个种子点进行扩展
        for seed_idx in seed_indices:
            seed_point = point_cloud[seed_idx, :3]
            seed_color = colors[seed_idx, :] if colors is not None else None
            
            # KNN搜索邻域点
            k = min(100, len(point_cloud))
            query_result = kdtree.query(
                seed_point, 
                k=k, 
                distance_upper_bound=self.expansion_radius
            )
            
            # 处理查询结果（cKDTree.query可能返回不同格式）
            if k == 1:
                # 单个结果时返回标量
                distances = np.array([query_result[0]]) if np.isfinite(query_result[0]) else np.array([])
                neighbor_indices = np.array([query_result[1]]) if np.isfinite(query_result[0]) else np.array([], dtype=np.int64)
            else:
                # 多个结果时返回数组
                distances, neighbor_indices = query_result
            
            # 处理查询结果（可能包含inf）
            valid_mask = np.isfinite(distances)
            neighbor_indices = neighbor_indices[valid_mask]
            distances = distances[valid_mask]
            
            if len(neighbor_indices) == 0:
                continue
            
            # 基于颜色相似度过滤
            if seed_color is not None and colors is not None:
                neighbor_colors = colors[neighbor_indices, :]
                
                # 计算颜色相似度（欧氏距离）
                color_diff = neighbor_colors - seed_color
                color_distance = np.sqrt(np.sum(color_diff ** 2, axis=1))
                color_similarity = np.exp(-color_distance / (2 * 50**2))  # 高斯核
                
                # 保留颜色相似且距离近的点
                valid_mask = (distances < self.expansion_radius) & \
                            (color_similarity > self.color_similarity_threshold)
                valid_neighbors = neighbor_indices[valid_mask]
            else:
                # 无颜色信息时，仅基于距离
                valid_mask = distances < self.expansion_radius
                valid_neighbors = neighbor_indices[valid_mask]
            
            expanded_indices_set.update(valid_neighbors)
        
        return np.array(list(expanded_indices_set))
    
    def fuse_predictions(self, coarse_pred, fine_pred, candidate_indices, full_point_num):
        """
        融合两阶段预测结果
        
        【新增函数】2024-XX-XX
        【功能】将粗分割和精细分割的结果融合为最终预测
        
        参数:
            coarse_pred: 粗分割预测 [N_coarse, num_classes]
            fine_pred: 精细分割预测 [N_fine, num_classes]（仅候选区域）
            candidate_indices: 候选区域在完整点云中的索引
            full_point_num: 完整点云的点数
        
        返回:
            fused_pred: 融合后的预测 [N_full, num_classes]
        """
        if not self.enable_cascade:
            return coarse_pred
        
        # 初始化融合结果（使用粗分割结果）
        fused_pred = coarse_pred.copy()
        
        # 在候选区域使用精细分割结果
        if len(candidate_indices) > 0 and len(fine_pred) > 0:
            # 确保索引不越界
            valid_mask = (candidate_indices >= 0) & (candidate_indices < full_point_num)
            valid_indices = candidate_indices[valid_mask]
            
            if len(valid_indices) > 0:
                # 确保精细预测的点数与候选区域点数匹配
                if len(fine_pred) >= len(valid_indices):
                    # 使用精细分割结果替换候选区域的预测
                    fused_pred[valid_indices] = fine_pred[:len(valid_indices)]
                else:
                    # 如果精细预测点数不足，只替换部分点
                    fused_pred[valid_indices[:len(fine_pred)]] = fine_pred
        
        return fused_pred
    
    def create_coarse_config(self, base_config):
        """
        创建粗分割网络配置
        
        【新增函数】2024-XX-XX
        【功能】基于基础配置创建低分辨率粗分割配置
        """
        class CoarseConfig:
            def __init__(self, base_config):
                # 复制基础配置
                for attr in dir(base_config):
                    if not attr.startswith('_'):
                        setattr(self, attr, getattr(base_config, attr))
                
                # 修改为粗分割参数
                self.sub_grid_size = 0.08  # 更大的网格，降低分辨率
                self.num_points = 10240    # 更少的点数
                self.name = 'coarse'       # 标识为粗分割
        
        return CoarseConfig(base_config)
    
    def create_fine_config(self, base_config):
        """
        创建精细分割网络配置
        
        【新增函数】2024-XX-XX
        【功能】基于基础配置创建高分辨率精细分割配置
        """
        class FineConfig:
            def __init__(self, base_config):
                # 复制基础配置
                for attr in dir(base_config):
                    if not attr.startswith('_'):
                        setattr(self, attr, getattr(base_config, attr))
                
                # 修改为精细分割参数
                self.sub_grid_size = 0.04  # 更小的网格，提高分辨率
                self.num_points = 20480    # 更多的点数
                self.name = 'fine'         # 标识为精细分割
        
        return FineConfig(base_config)
    
    def process_cascade_inference(self, coarse_model, fine_model, dataset, point_cloud_full, 
                                  colors_full, kdtree_full=None):
        """
        执行级联推理流程
        
        【新增函数】2024-XX-XX
        【功能】完整的级联推理：粗分割 -> 候选提取 -> 精细分割 -> 结果融合
        
        参数:
            coarse_model: 粗分割网络模型
            fine_model: 精细分割网络模型
            dataset: 数据集对象
            point_cloud_full: 完整点云 [N, 3] 或 [N, 6]
            colors_full: 完整颜色信息 [N, 3]
            kdtree_full: 完整点云的KDTree（可选）
        
        返回:
            final_predictions: 最终融合的预测结果 [N, num_classes]
            candidate_info: 候选区域信息（用于调试）
        """
        if not self.enable_cascade:
            # 未启用级联时，直接使用粗分割结果
            return None, {}
        
        candidate_info = {}
        
        # 第一阶段：粗分割
        print("[级联框架] 第一阶段：粗分割...")
        # 注意：这里需要根据实际模型接口调整
        # 假设模型有 predict 方法或通过其他方式获取预测
        # coarse_predictions = coarse_model.predict(...)
        # 这里需要根据实际实现调整
        
        # 第二阶段：提取候选区域
        print("[级联框架] 第二阶段：提取候选区域...")
        candidate_indices = self.extract_fruit_candidates(
            point_cloud_full, 
            None,  # 需要粗分割预测结果
            colors_full
        )
        candidate_info['num_candidates'] = len(candidate_indices)
        
        if len(candidate_indices) == 0:
            print("[级联框架] 未找到候选区域，使用粗分割结果")
            return None, candidate_info
        
        # 扩展候选区域（基于颜色相似度）
        print(f"[级联框架] 扩展候选区域（当前{len(candidate_indices)}个点）...")
        expanded_indices = self.expand_neighborhood_by_color(
            point_cloud_full,
            candidate_indices,
            colors_full,
            kdtree_full
        )
        candidate_info['num_expanded'] = len(expanded_indices)
        print(f"[级联框架] 扩展后候选区域：{len(expanded_indices)}个点")
        
        # 第三阶段：精细分割候选区域
        print("[级联框架] 第三阶段：精细分割候选区域...")
        candidate_points = point_cloud_full[expanded_indices]
        candidate_colors = colors_full[expanded_indices]
        
        # 注意：这里需要根据实际模型接口调整
        # fine_predictions = fine_model.predict(candidate_points, candidate_colors)
        # 这里需要根据实际实现调整
        
        # 第四阶段：融合结果
        print("[级联框架] 第四阶段：融合预测结果...")
        # final_predictions = self.fuse_predictions(
        #     coarse_predictions,
        #     fine_predictions,
        #     expanded_indices,
        #     len(point_cloud_full)
        # )
        
        # 返回占位符（需要根据实际实现填充）
        return None, candidate_info


def compute_color_similarity_simple(color1, color2):
    """
    计算颜色相似度（简化版）
    
    【新增函数】2024-XX-XX
    【功能】计算两个颜色之间的相似度
    
    参数:
        color1: 颜色1 [3] 或 [N, 3]
        color2: 颜色2 [3] 或 [N, 3]
    
    返回:
        similarity: 相似度值 [0, 1]
    """
    color1 = np.array(color1)
    color2 = np.array(color2)
    
    # 确保维度一致
    if color1.ndim == 1:
        color1 = color1.reshape(1, -1)
    if color2.ndim == 1:
        color2 = color2.reshape(1, -1)
    
    # 计算欧氏距离
    color_diff = color1 - color2
    color_distance = np.sqrt(np.sum(color_diff ** 2, axis=-1))
    
    # 转换为相似度（高斯核，sigma=50）
    similarity = np.exp(-color_distance / (2 * 50**2))
    
    return similarity


# ============================================================================
# 辅助函数：用于测试和调试
# ============================================================================

def visualize_candidates(point_cloud, candidate_indices, save_path=None):
    """
    可视化候选区域
    
    【新增函数】2024-XX-XX
    【功能】可视化提取的候选区域（用于调试）
    """
    try:
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d import Axes3D
        
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        # 绘制所有点（灰色）
        ax.scatter(point_cloud[:, 0], 
                  point_cloud[:, 1], 
                  point_cloud[:, 2], 
                  c='gray', s=1, alpha=0.3, label='All points')
        
        # 绘制候选点（红色）
        if len(candidate_indices) > 0:
            candidate_points = point_cloud[candidate_indices]
            ax.scatter(candidate_points[:, 0],
                      candidate_points[:, 1],
                      candidate_points[:, 2],
                      c='red', s=10, alpha=0.8, label='Candidates')
        
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('Z')
        ax.legend()
        ax.set_title('Fruit Candidate Regions')
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"[级联框架] 候选区域可视化已保存到: {save_path}")
        else:
            plt.show()
        
        plt.close()
        
    except ImportError:
        print("[级联框架] 警告：matplotlib未安装，无法可视化")


# ============================================================================
# 模块测试代码
# ============================================================================

if __name__ == '__main__':
    """
    模块测试
    """
    print("=" * 70)
    print("级联式小目标检测分割框架 - 模块测试")
    print("=" * 70)
    
    # 创建模拟配置
    class MockConfig:
        def __init__(self):
            self.sub_grid_size = 0.04
            self.num_points = 20480
            self.num_classes = 3
    
    base_config = MockConfig()
    
    # 测试级联框架初始化
    # 创建临时实例以调用配置创建方法
    temp_cascade = CascadeFruitSegmentation(None, None, False)
    coarse_config = temp_cascade.create_coarse_config(base_config)
    fine_config = temp_cascade.create_fine_config(base_config)
    
    cascade = CascadeFruitSegmentation(
        coarse_config=coarse_config,
        fine_config=fine_config,
        enable_cascade=True
    )
    
    print("\n[测试] 级联框架初始化成功")
    
    # 测试颜色相似度计算
    color1 = np.array([255, 50, 50])  # 红色
    color2 = np.array([250, 55, 55])  # 相似红色
    similarity = compute_color_similarity_simple(color1, color2)
    print(f"[测试] 颜色相似度计算: {similarity[0]:.4f} (预期 > 0.9)")
    
    print("=" * 70)