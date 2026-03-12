#!/bin/bash

echo "=========================================="
echo "果树点云分割模型 - 服务器环境配置"
echo "=========================================="

# 1. 检查CUDA
echo ""
echo "步骤1: 检查CUDA..."
if command -v nvcc &> /dev/null; then
    echo "✓ CUDA已安装"
    nvcc --version
else
    echo "✗ 错误: 未检测到CUDA，请先安装CUDA 10.0"
    exit 1
fi

# 2. 检查GPU
echo ""
echo "步骤2: 检查GPU..."
if command -v nvidia-smi &> /dev/null; then
    echo "✓ GPU驱动已安装"
    nvidia-smi --query-gpu=name,memory.total --format=csv
else
    echo "✗ 错误: 未检测到GPU驱动"
    exit 1
fi

# 3. 检查conda
echo ""
echo "步骤3: 检查conda..."
if command -v conda &> /dev/null; then
    echo "✓ conda已安装"
else
    echo "✗ 错误: 未检测到conda，请先安装Anaconda或Miniconda"
    exit 1
fi

# 4. 创建conda环境
echo ""
echo "步骤4: 创建conda环境..."
conda create -n randlanet python=3.6 -y
if [ $? -eq 0 ]; then
    echo "✓ conda环境创建成功"
else
    echo "✗ conda环境创建失败"
    exit 1
fi

# 5. 激活环境并安装依赖
echo ""
echo "步骤5: 安装依赖包..."
source $(conda info --base)/etc/profile.d/conda.sh
conda activate randlanet

echo "  安装TensorFlow-GPU 1.13.1..."
pip install tensorflow-gpu==1.13.1 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "  安装numpy..."
pip install numpy==1.16.4 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "  安装scikit-learn..."
pip install scikit-learn==0.21.2 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "  安装plyfile..."
pip install plyfile==0.7.1 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "  安装h5py..."
pip install h5py==2.9.0 -i https://pypi.tuna.tsinghua.edu.cn/simple

# 6. 验证安装
echo ""
echo "步骤6: 验证安装..."
python -c "import tensorflow as tf; print('TensorFlow版本:', tf.__version__)"
python -c "import tensorflow as tf; print('GPU可用:', tf.test.is_gpu_available())"
python -c "import numpy; print('NumPy版本:', numpy.__version__)"
python -c "import sklearn; print('scikit-learn版本:', sklearn.__version__)"
python -c "import plyfile; print('plyfile已安装')"
python -c "import h5py; print('h5py版本:', h5py.__version__)"

echo ""
echo "=========================================="
echo "✓ 环境配置完成！"
echo ""
echo "使用方法:"
echo "  1. 激活环境: conda activate randlanet"
echo "  2. 运行预处理: python data_prepare_fruittree.py"
echo "  3. 开始训练: python main_FruitTree.py --gpu 0 --test_tree 1 --mode train"
echo "=========================================="




















