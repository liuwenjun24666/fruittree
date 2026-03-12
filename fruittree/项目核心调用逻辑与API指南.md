# 果树点云分割项目 - 核心调用逻辑与API快速指南

## 项目概述

基于RandLA-Net的果树点云语义分割系统，实现三分类：**果实、树体、背景**

---

## 核心文件与功能

### 1. main_FruitTree.py - 训练/测试入口

**功能**：数据加载、模型训练、模型测试

**核心类**：`FruitTree`

```python
# 初始化数据集
dataset = FruitTree(test_tree_idx=1)

# 初始化数据管道
dataset.init_input_pipeline()

# 获取批次生成器
gen_func, gen_types, gen_shapes = dataset.get_batch_gen('training')
```

**关键属性**：
- `input_trees` - KDTree索引（用于快速邻域查询）
- `input_colors` - RGB颜色信息
- `input_labels` - 点云标签（0=果实, 1=树体, 2=背景）
- `adaptive_strategy` - 自适应采样策略对象

**使用方式**：
```bash
# 训练
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train

# 测试
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test --model_path "path/to/model"
```

---

### 2. RandLANet.py - 模型核心

**功能**：构建RandLA-Net模型，执行训练/验证循环

**核心类**：`Network`

```python
# 初始化模型
model = Network(dataset, cfg)

# 训练
model.train(dataset)

# 评估
mIoU = model.evaluate(dataset)
```

**关键方法**：
- `inference()` - 前向推理
- `train()` - 训练循环（包含自适应采样权重动态调整）
- `evaluate()` - 验证集评估

**训练流程**：
```
每个epoch:
  ├─ 加载训练数据
  ├─ 前向推理
  ├─ 计算加权损失
  ├─ 反向传播
  ├─ 验证集评估
  └─ 动态调整自适应采样权重
```

---

### 3. adaptive_sampling.py - 自适应采样策略

**功能**：解决类别不平衡问题（果实仅1.36%）

**核心类**：`AdaptiveSamplingStrategy`

```python
# 初始化采样策略
strategy = AdaptiveSamplingStrategy(enable_adaptive=True, fruit_class_id=0)

# 计算采样权重
weights = strategy.compute_sampling_weights(labels)

# 动态调整权重因子
strategy.update_sampling_factor(epoch)
```

**工作原理**：
```
原始采样 (1.36% 果实)
    ↓
计算权重: 果实×10.0, 树体×1.0, 背景×1.0
    ↓
概率重采样
    ↓
自适应采样 (5.71% 果实) ← 提升4.3倍
```

**动态权重调整**：
- 0-20% epoch：权重因子 = 20.0（最高）
- 20-50% epoch：权重因子 = 20→15（递减）
- 50-80% epoch：权重因子 = 15→10（递减）
- 80-100% epoch：权重因子 = 5.0（最低）

---

### 4. helper_tool_fruittree.py - 配置文件

**功能**：训练参数配置

**关键参数**：
```python
batch_size = 4              # 批大小
num_points = 20480          # 每个样本的点数
train_steps = 300           # 每个epoch的步数
max_epoch = 50              # 最大训练轮数
learning_rate = 0.001       # 初始学习率
```

**修改方式**：
```python
# 直接编辑文件或通过脚本修改
import re
content = re.sub(r'batch_size = \d+', 'batch_size = 2', content)
```

---

### 5. helper_tool.py - 数据处理工具

**功能**：点云数据处理、KNN搜索、数据增强

**关键函数**：
```python
# KNN搜索
neighbors = DP.knn_search(points, query_points, k=16)

# 数据增强
aug_xyz, aug_colors, aug_labels, aug_idx = DP.data_aug(
    xyz, colors, labels, idx, num_points)

# 获取类别权重
weights = DP.get_class_weights(dataset_name)
```

---

### 6. tester_S3DIS.py - 测试模块

**功能**：模型测试、结果评估

**核心类**：`ModelTester`

```python
# 初始化测试器
tester = ModelTester(model, dataset, restore_snap=model_path)

# 执行测试
tester.test(model, dataset, num_votes=100)
```

**输出**：
- 逐点预测结果
- 混淆矩阵
- 各类别IoU
- 整体mIoU

---

## 数据流向

```
原始PLY文件
    ↓
data_prepare_fruittree.py (预处理)
    ├─ 下采样到指定分辨率
    ├─ 构建KDTree
    └─ 保存预处理数据
    ↓
main_FruitTree.py (加载数据)
    ├─ 读取预处理数据
    ├─ 初始化KDTree
    └─ 划分训练/验证集
    ↓
get_batch_gen() (生成批次)
    ├─ 空间规则采样
    ├─ 【新增】自适应采样权重计算
    ├─ 【新增】基于权重重采样
    └─ 数据增强
    ↓
RandLANet.py (模型训练)
    ├─ 前向推理
    ├─ 计算加权损失
    ├─ 反向传播
    └─ 【新增】动态调整采样权重
    ↓
evaluate() (验证)
    ├─ 验证集推理
    ├─ 计算混淆矩阵
    └─ 输出mIoU
```

---

## 关键API调用链

### 训练流程

```python
# 1. 初始化
dataset = FruitTree(test_tree_idx=1)
dataset.init_input_pipeline()

# 2. 创建模型
model = Network(dataset, cfg)

# 3. 训练
model.train(dataset)
#   ├─ 每个batch:
#   │  ├─ dataset.get_batch_gen() → 生成批次（含自适应采样）
#   │  ├─ model.inference() → 前向推理
#   │  ├─ model.get_loss() → 计算损失
#   │  └─ 反向传播
#   │
#   └─ 每个epoch:
#      ├─ model.evaluate() → 验证
#      └─ dataset.adaptive_strategy.update_sampling_factor() → 调整权重

# 4. 测试
tester = ModelTester(model, dataset, restore_snap=model_path)
tester.test(model, dataset, num_votes=100)
```

### 自适应采样流程

```python
# 在 get_batch_gen() 中
if split == 'training' and self.adaptive_strategy.enable_adaptive:
    # 1. 计算采样权重
    weights = self.adaptive_strategy.compute_sampling_weights(labels)
    
    # 2. 转换为概率分布
    probs = weights / np.sum(weights)
    
    # 3. 基于概率重采样
    indices = np.random.choice(len(labels), size=len(labels), p=probs)
    
    # 4. 应用采样索引
    xyz = xyz[indices]
    colors = colors[indices]
    labels = labels[indices]
```

---

## 快速配置修改

### 快速测试（5个epoch）
```bash
# 方式1：直接修改配置文件
batch_size = 2
num_points = 10240
train_steps = 50
max_epoch = 5

# 方式2：使用快速验证脚本
fruittree\快速验证.bat
```

### 启用/禁用自适应采样
```python
# 在 main_FruitTree.py 中
self.adaptive_strategy = create_adaptive_sampling_strategy(
    cfg, enable_adaptive=True)   # True=启用, False=禁用
```

### 对比两个模型效果
```bash
fruittree\对比自适应采样效果.bat
# 自动训练两个模型（启用/禁用自适应采样）
# 生成对比报告
```

---

## 输出文件说明

```
fruittree/
├── results/
│   └── Log_YYYY-MM-DD_HH-MM-SS/
│       ├── snapshots/
│       │   └── snap-[step]  # 模型检查点
│       └── events.out.tfevents  # TensorBoard日志
│
├── log_train_FruitTree*.txt  # 训练日志
│
└── comparison_results_*/
    ├── model_with_adaptive_sampling/
    ├── model_without_adaptive_sampling/
    └── 对比报告.txt
```

---

## 关键指标说明

| 指标 | 说明 | 目标 |
|------|------|------|
| mIoU | 平均交并比 | >50% |
| 果实IoU | 果实类别交并比 | >30% |
| Acc | 整体准确率 | >80% |
| L_out | 损失值 | 越小越好 |

---

## 常见操作

### 查看训练进度
```bash
tail -f log_train_FruitTree*.txt
```

### 查看TensorBoard
```bash
tensorboard --logdir=train_log
```

### 快速验证模型
```bash
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test \
  --model_path "results/Log_*/snapshots/snap-*"
```

### 对比模型效果
```bash
对比自适应采样效果.bat
```

---

## 项目改进点

### 模块1：级联框架（已集成）
- 小目标检测分割
- 两阶段级联推理

### 模块2：自适应采样（已集成）
- 解决类别不平衡
- 果实采样率提升4.3倍

### 模块3-5：待实现
- 颜色先验增强
- 多尺度注意力
- 动态加权损失

---

## 快速上手

1. **准备数据**
   ```bash
   python data_prepare_fruittree.py
   ```

2. **快速测试**
   ```bash
   fruittree\快速验证.bat
   ```

3. **对比效果**
   ```bash
   fruittree\对比自适应采样效果.bat
   ```

4. **查看结果**
   ```bash
   tail -f log_train_FruitTree*.txt
   ```

---

**核心理解**：
- 数据 → 采样 → 模型 → 损失 → 优化
- 自适应采样在"采样"阶段提高果实点比例
- 动态权重在"优化"阶段逐步减少采样偏差
- 最终提升果实分割精度


