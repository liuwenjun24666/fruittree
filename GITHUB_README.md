# 果树点云语义分割改进方案

基于RandLA-Net的果树点云小目标分割改进项目

## 📋 项目概述

本项目针对果树点云语义分割任务中果实点数占比极低（约1.36%）但颜色特征明显的特点，提出了一套系统性的模型改进方案。

### 核心创新点

1. **✅ 级联式小目标检测分割框架** - 两阶段粗到细的分割
2. **✅ 自适应类别平衡采样策略** - 解决类别不平衡问题
3. **⏳ 基于颜色先验的特征增强网络** - 充分利用颜色信息
4. **⏳ 多尺度颜色感知注意力机制** - 提升小目标特征表达
5. **⏳ 动态加权损失函数** - 优化训练过程

## 🚀 快速开始

### 环境配置

```bash
# 克隆项目
git clone https://github.com/yourusername/randlanet-fruit-segmentation.git
cd randlanet-fruit-segmentation

# 创建虚拟环境
conda create -n randlanet python=3.5
conda activate randlanet

# 安装依赖
pip install -r requirements.txt
sh compile_op.sh
```

### 数据准备

```bash
# 预处理果树点云数据
cd fruittree
python data_prepare_fruittree.py
```

### 训练模型

```bash
# 使用原始RandLA-Net
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train

# 使用改进方案（启用自适应采样）
# 需要先集成模块2（见下文）
```

### 模型测试

```bash
python main_FruitTree.py --gpu 0 --test_tree 1 --mode test --num_votes 100
```

## 📁 项目结构

```
randlanet-fruit-segmentation/
├── fruittree/                          # 果树分割模块
│   ├── main_FruitTree.py              # 训练主脚本
│   ├── helper_tool_fruittree.py       # 配置文件
│   ├── data_prepare_fruittree.py      # 数据预处理
│   ├── cascade_fruit_segmentation.py  # 【新增】级联框架
│   ├── adaptive_sampling.py           # 【新增】自适应采样
│   ├── 创新点.md                       # 完整改进方案设计
│   ├── 级联框架集成说明.md             # 级联框架使用指南
│   ├── 自适应采样集成说明.md           # 自适应采样使用指南
│   └── 集成进度总结.md                 # 整体进度报告
├── RandLANet.py                        # RandLA-Net网络实现
├── tester_S3DIS.py                     # 测试器
├── helper_tool.py                      # 工具函数
├── helper_tf_util.py                   # TensorFlow工具
├── helper_ply.py                       # PLY文件处理
├── requirements.txt                    # 依赖列表
├── .gitignore                          # Git忽略文件
└── README.md                           # 本文件
```

## 📊 改进效果

### 预期性能提升

| 模块 | 果实IoU提升 | 整体mIoU | 计算开销 |
|------|-----------|---------|---------|
| 模块1（级联框架） | +2-4% | 保持 | +15-25% |
| 模块2（自适应采样） | +5-8% | 保持 | +5-10% |
| 模块3（颜色先验） | +8-12% | +1-2% | +10-15% |
| 模块4（多尺度注意力） | +3-5% | +1-2% | +5-10% |
| 模块5（动态损失） | +2-3% | +1-2% | <5% |

### 完整方案预期

```
Baseline (原始RandLA-Net):
  果实IoU: ~52%
  整体mIoU: ~81%

完整改进方案 (5个模块):
  果实IoU: 65-75% (提升13-23个百分点)
  整体mIoU: 82-85% (提升1-4个百分点)
```

## 🔧 集成指南

### 模块2：自适应类别平衡采样（已完成）

#### 快速验证

```bash
cd fruittree
python adaptive_sampling.py
```

#### 集成到训练流程

1. **修改 `main_FruitTree.py`**

在第20行后添加：
```python
from adaptive_sampling import create_adaptive_sampling_strategy
```

在 `FruitTree.__init__()` 中添加：
```python
self.adaptive_strategy = create_adaptive_sampling_strategy(cfg, enable_adaptive=True)
```

2. **修改 `init_input_pipeline()` 方法**

```python
def init_input_pipeline(self, use_adaptive=True):
    """初始化输入数据管道"""
    if use_adaptive and hasattr(self, 'adaptive_strategy'):
        from adaptive_sampling import create_adaptive_batch_generator
        adaptive_gen = create_adaptive_batch_generator(self, cfg, self.adaptive_strategy)
        gen_function, gen_types, gen_shapes = adaptive_gen.get_batch_gen_adaptive('training')
    else:
        gen_function, gen_types, gen_shapes = self.get_batch_gen('training')
    # ... 后续代码保持不变 ...
```

3. **修改 `RandLANet.py` 的 `train()` 方法**

在训练循环中添加：
```python
if hasattr(dataset, 'adaptive_strategy'):
    dataset.adaptive_strategy.update_sampling_factor(self.training_epoch)
```

### 模块1：级联式小目标检测分割框架（已完成）

详见 `fruittree/级联框架集成说明.md`

## 📚 文档

- **`创新点.md`** - 完整的改进方案设计文档
- **`级联框架集成说明.md`** - 级联框架详细使用指南
- **`自适应采样集成说明.md`** - 自适应采样详细使用指南
- **`集成进度总结.md`** - 整体项目进度和集成状态
- **`模块2集成完成总结.md`** - 模块2的详细总结

## 🎯 项目进度

```
已完成: 2/5 模块 (40%)
├─ ✅ 模块1: 级联式小目标检测分割框架 (470行代码)
└─ ✅ 模块2: 自适应类别平衡采样策略 (450行代码)

待实现: 3/5 模块 (60%)
├─ ⏳ 模块3: 基于颜色先验的特征增强网络
├─ ⏳ 模块4: 多尺度颜色感知注意力机制
└─ ⏳ 模块5: 动态加权损失函数
```

## 💡 使用建议

### 快速开始（3步）

1. **验证模块**
```bash
cd fruittree
python adaptive_sampling.py
```

2. **集成代码**
按上面的集成指南修改 `main_FruitTree.py`

3. **训练模型**
```bash
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train
```

### 监控效果

```python
# 在训练过程中监控采样效果
if epoch % 10 == 0:
    dataset.adaptive_strategy.print_sampling_statistics()
```

### 对比性能

```bash
# 原始采样训练
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train > baseline.log

# 自适应采样训练
python main_FruitTree.py --gpu 0 --test_tree 1 --mode train > adaptive.log

# 对比果实IoU
grep "fruit" baseline.log
grep "fruit" adaptive.log
```

## 🔒 安全约束

所有改进模块都遵循以下原则：

- ✅ **独立模块设计** - 不修改原RandLA-Net核心逻辑
- ✅ **配置开关控制** - 通过参数启用/禁用
- ✅ **向后兼容** - 原代码完全保留
- ✅ **代码质量** - 所有代码通过语法检查
- ✅ **详细注释** - 每个函数都有完整说明

## 📖 参考文献

### 原始RandLA-Net

```bibtex
@article{hu2019randla,
  title={RandLA-Net: Efficient Semantic Segmentation of Large-Scale Point Clouds},
  author={Hu, Qingyong and Yang, Bo and Xie, Linhai and Rosa, Stefano and Guo, Yulan and Wang, Zhihua and Trigoni, Niki and Markham, Andrew},
  journal={Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition},
  year={2020}
}
```

## 📝 许可证

本项目基于原RandLA-Net项目，遵循CC BY-NC-SA 4.0许可证。

## 👥 贡献

欢迎提交Issue和Pull Request！

## 📞 联系方式

如有问题，请提交Issue或联系项目维护者。

---

**项目进度: 40% 完成** 🚀

下一步：实现模块3（基于颜色先验的特征增强网络）

