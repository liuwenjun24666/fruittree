"""
果树点云语义分割训练主脚本 - 优化版
针对果实IoU偏低的问题进行优化
"""

# 在 main_FruitTree.py 中修改

def get_class_weights_fruittree():
    """
    计算果树数据集的类别权重
    根据训练结果优化：果实IoU偏低，增加权重
    """
    # 优化前: [3.0, 1.0, 1.0] → 果实IoU 52%
    # 优化后: [5.0, 1.0, 1.0] → 预期果实IoU 60%+
    return np.array([5.0, 1.0, 1.0], dtype=np.float32)
    
    # 如果还不够，可以尝试:
    # return np.array([8.0, 1.0, 1.0], dtype=np.float32)



