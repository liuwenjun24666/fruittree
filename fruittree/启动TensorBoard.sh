#!/bin/bash
# ========================================
# TensorBoard 服务器启动脚本
# ========================================

echo "========================================"
echo "TensorBoard 训练监控 (服务器版)"
echo "========================================"
echo ""

# 激活conda环境
source ~/anaconda3/bin/activate
conda activate randlanet

# 检查tensorboard是否安装
if ! python -c "import tensorboard" 2>/dev/null; then
    echo "TensorBoard未安装，正在安装..."
    pip install tensorboard==1.15.0
    echo ""
fi

# 获取服务器IP
SERVER_IP=$(hostname -I | awk '{print $1}')

echo "【TensorBoard 配置】"
echo "────────────────────────────────────────"
echo "日志目录: train_log"
echo "端口: 6006"
echo "访问地址:"
echo "  - 本地: http://localhost:6006"
echo "  - 远程: http://${SERVER_IP}:6006"
echo ""
echo "【SSH隧道访问（推荐）】"
echo "在本地电脑执行:"
echo "  ssh -L 6006:localhost:6006 $(whoami)@${SERVER_IP}"
echo "然后访问: http://localhost:6006"
echo "────────────────────────────────────────"
echo ""

# 检查日志目录
if [ ! -d "train_log" ]; then
    echo "⚠️  警告: train_log 目录不存在"
    echo "请先开始训练，训练会自动创建日志"
    echo ""
    read -p "是否创建空目录并启动? (y/n): " create
    if [ "$create" != "y" ]; then
        exit 0
    fi
    mkdir -p train_log
fi

echo "正在启动 TensorBoard..."
echo "按 Ctrl+C 停止"
echo ""

# 启动TensorBoard
tensorboard --logdir=train_log --port=6006 --host=0.0.0.0





