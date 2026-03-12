"""
果树点云模型配置文件
"""
import numpy as np

class ConfigFruitTree:
    """果树点云分割模型配置"""
    
    # 网络结构参数
    k_n = 16  # KNN邻域点数
    num_layers = 5  # 网络层数
    num_points = 20480  # 每次输入的点数
    num_classes = 3  # 类别数（果实、果树、背景）
    sub_grid_size = 0.04  # 预处理网格大小

    # 训练参数 - 针对7个点云优化（标准训练推荐）
    batch_size = 4  # 增加批次大小，提高训练稳定性
    val_batch_size = 4  # 增加验证批次
    train_steps = 300  # 增加训练步数，充分学习
    val_steps = 50  # 减少验证步数（验证集只有1个点云）

    # 网络层配置
    sub_sampling_ratio = [4, 4, 4, 4, 2]  # 各层下采样比例
    d_out = [16, 64, 128, 256, 512]  # 各层特征维度

    # 优化器参数 - 针对小数据集优化
    noise_init = 3.5  # 初始噪声参数
    max_epoch = 50  # 增加训练轮数，数据少需要更多epoch
    learning_rate = 1e-2  # 初始学习率
    lr_decays = {i: 0.95 for i in range(0, 500)}  # 学习率衰减策略

    # 保存路径
    train_sum_dir = 'train_log'
    saving = True
    saving_path = None
    
    # 忽略的标签索引（空列表表示不忽略任何标签）
    ignored_label_inds = []


class ConfigFruitTreeQuick:
    """快速验证配置（用于快速测试流程）"""
    
    # 网络结构参数
    k_n = 12  # 减少邻域点数
    num_layers = 4  # 减少层数
    num_points = 20480  # 减少采样点数
    num_classes = 3
    sub_grid_size = 0.06  # 增大网格，减少点数

    # 训练参数（大幅减少）
    batch_size = 4  # 增加批次，收敛更稳
    val_batch_size = 4
    train_steps = 300  # 快速测试
    val_steps = 20  # 验证20步

    # 网络层配置（简化）
    sub_sampling_ratio = [4, 4, 4, 2]  # 4层
    d_out = [16, 64, 128, 256]  # 减少特征维度

    # 优化器参数
    noise_init = 3.5
    max_epoch = 50  # 只训练10个epoch
    learning_rate = 1e-2
    lr_decays = {i: 0.95 for i in range(0, 500)}

    # 保存路径
    train_sum_dir = 'train_log'
    saving = True
    saving_path = None
    
    ignored_label_inds = []
