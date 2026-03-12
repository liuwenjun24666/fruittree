# 果树点云模型训练操作指南

## 📁 项目结构

```
C:\Users\24366\Desktop\randlanet\fruittree\
├── data\
│   └── pointcloud_seg\          # CloudCompare标注的原始PLY文件
│       ├── sfm1_seg.ply
│       ├── sfm2_seg.ply
│       ├── sfm3_seg.ply
│       ├── sfm4_seg.ply
│       ├── sfm5_seg.ply
│       ├── sfm6_seg.ply
│       └── sfm7_seg.ply
├── original_ply\                # 转换后的PLY文件
├── input_0.040\                 # 预处理后的训练数据
├── results\                     # 训练结果和模型
├── test\                        # 测试结果
├── train_log\                   # TensorBoard训练日志
├── data_prepare_fruittree.py   # 数据预处理脚本
├── helper_tool_fruittree.py    # 配置文件
└── main_FruitTree.py           # 训练主脚本
```

## 🎯 三分类标签说明

- **类别 0**: 果实 (Fruit)
- **类别 1**: 果树 (Tree - 包括树干、树枝、树叶等所有非果实部分)
- **类别 2**: 背景 (Background)

## 📋 操作步骤

### 步骤1: 数据预处理

将CloudCompare标注的PLY文件转换为训练格式：

```bash
cd C:\Users\24366\Desktop\randlanet\fruittree
python data_prepare_fruittree.py
```

**预期输出：**
- 处理7个PLY文件
- 生成下采样数据
- 构建KDTree索引
- 计算投影索引

**注意事项：**
- 确保PLY文件包含标签字段（classification/class/label）
- 脚本会自动进行标签映射
- 检查输出的标签分布是否合理

### 步骤2: 开始训练

使用第1个果树作为验证集进行训练：

```bash
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train
```

**参数说明：**
- `--gpu 0`: 使用第0号GPU
- `--test_tree 1`: 使用sfm1_seg.ply作为验证集
- `--mode train`: 训练模式

**训练过程：**
- 默认训练100个epoch
- 每50步输出一次训练信息
- 每个epoch结束后进行验证
- 自动保存最佳模型（mIoU最高）

### 步骤3: 监控训练

在新的命令行窗口中启动TensorBoard：

```bash
cd C:\Users\24366\Desktop\randlanet\fruittree
tensorboard --logdir=train_log
```

然后在浏览器中打开：http://localhost:6006

可以查看：
- 训练损失曲线
- 准确率变化
- 学习率衰减

### 步骤4: 模型测试

训练完成后，测试模型性能：

```bash
# 测试最新训练的模型
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test --num_votes 100

# 或指定特定模型
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test --model_path results\Log_2026-03-08_15-00-00\snapshots\snap-50000
```

**测试结果：**
- 总体准确率 (Overall Accuracy)
- 平均IoU (Mean IoU)
- 各类别IoU（果实、果树、背景）
- 预测结果保存在 `test\` 文件夹

### 步骤5: 交叉验证（可选）

对所有7个果树进行交叉验证：

```bash
# 使用不同的果树作为验证集
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train
python main_FruitTree.py --gpu 0 --test_tree 2 --mode train
python main_FruitTree.py --gpu 0 --test_tree 3 --mode train
python main_FruitTree.py --gpu 0 --test_tree 4 --mode train
python main_FruitTree.py --gpu 0 --test_tree 5 --mode train
python main_FruitTree.py --gpu 0 --test_tree 6 --mode train
python main_FruitTree.py --gpu 0 --test_tree 7 --mode train
```

## ⚙️ 参数调整

### 修改训练参数

编辑 `helper_tool_fruittree.py`：

```python
class ConfigFruitTree:
    # 如果显存不足，减小这些参数
    batch_size = 4          # 默认6，减小到4或2
    num_points = 20480      # 默认40960，减半
    
    # 如果某个类别效果不好，调整权重
    class_weights = [5.0, 1.0, 1.0]  # 增加果实权重
    
    # 调整学习率
    learning_rate = 5e-3    # 默认1e-2
    
    # 调整训练轮数
    max_epoch = 150         # 默认100
```

### 常见问题解决

**1. 显存不足 (OOM)**
```python
# 在 helper_tool_fruittree.py 中修改
batch_size = 2
num_points = 20480
```

**2. 训练不收敛**
- 检查数据标注是否正确
- 降低学习率：`learning_rate = 5e-3`
- 增加训练轮数：`max_epoch = 150`

**3. 果实类别IoU很低**
- 增加果实权重：`class_weights = [5.0, 1.0, 1.0]`
- 检查果实点的数量是否太少
- 考虑数据增强

**4. 过拟合**
- 使用更多训练数据
- 减少训练轮数
- 使用交叉验证

## 📊 结果可视化

### 使用CloudCompare查看

1. 打开CloudCompare
2. 加载预测结果：`test\Log_xxx\val_preds\sfm1_seg.ply`
3. 查看分割效果

### 使用Python可视化

```python
import open3d as o3d
import numpy as np
from helper_ply import read_ply

# 读取预测结果
data = read_ply('test/Log_xxx/val_preds/sfm1_seg.ply')
xyz = np.vstack((data['x'], data['y'], data['z'])).T
pred = data['preds']

# 定义颜色
color_map = {
    0: [1, 0, 0],      # 果实 - 红色
    1: [0, 1, 0],      # 果树 - 绿色
    2: [0.5, 0.5, 0.5] # 背景 - 灰色
}

colors = np.array([color_map[p] for p in pred])

# 可视化
pcd = o3d.geometry.PointCloud()
pcd.points = o3d.utility.Vector3dVector(xyz)
pcd.colors = o3d.utility.Vector3dVector(colors)
o3d.visualization.draw_geometries([pcd])
```

## 🔍 检查点

### 数据预处理后检查

```bash
# 检查生成的文件
dir original_ply
dir input_0.040
```

应该看到：
- `original_ply\`: 7个PLY文件
- `input_0.040\`: 21个文件（每个点云3个文件：.ply, _KDTree.pkl, _proj.pkl）

### 训练过程检查

训练日志应该显示：
```
Step 00000050 L_out=1.234 Acc=0.65 ---123.45 ms/batch
Step 00000100 L_out=0.987 Acc=0.72 ---120.12 ms/batch
...
eval accuracy: 0.85
mean IOU: 0.75
Mean IoU = 75.0%
```

### 模型文件检查

```bash
dir results\Log_2026-03-08_xx-xx-xx\snapshots
```

应该看到模型文件：
- `snap-xxxxx.data-00000-of-00001`
- `snap-xxxxx.index`
- `snap-xxxxx.meta`

## 📝 标签映射说明

如果CloudCompare标注的标签不是0,1,2，需要在 `data_prepare_fruittree.py` 中修改映射：

```python
# 当前映射（根据实际情况调整）
label_mapping = {
    0: 2,  # CloudCompare的0 -> 背景(2)
    1: 1,  # CloudCompare的1 -> 果树(1)
    2: 0,  # CloudCompare的2 -> 果实(0)
}
```

运行预处理脚本时会显示标签分布，确认映射是否正确。

## 🎓 最佳实践

1. **首次训练**：使用默认参数，训练1-2个epoch查看效果
2. **调整参数**：根据初步结果调整类别权重和学习率
3. **完整训练**：使用调整后的参数训练100个epoch
4. **交叉验证**：对所有果树进行交叉验证，选择最佳模型
5. **结果分析**：查看混淆矩阵，分析哪些类别容易混淆

## 📞 问题排查

如果遇到问题，请检查：

1. **数据预处理是否成功**
   - 检查 `original_ply\` 和 `input_0.040\` 文件夹
   - 查看预处理脚本的输出日志

2. **标签是否正确**
   - 在预处理输出中查看标签分布
   - 确认三个类别都有足够的点

3. **路径是否正确**
   - 所有操作都在 `fruittree\` 文件夹中进行
   - 使用相对路径或完整路径

4. **依赖是否安装**
   - TensorFlow 1.13-1.15
   - sklearn, numpy, open3d等

## 🚀 快速开始

```bash
# 1. 进入项目目录
cd C:\Users\24366\Desktop\randlanet\fruittree

# 2. 数据预处理
python data_prepare_fruittree.py

# 3. 开始训练
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train

# 4. 测试模型
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test
```

祝训练顺利！🎉



