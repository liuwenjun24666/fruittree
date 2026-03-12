"""
果树点云语义分割训练主脚本
基于RandLA-Net实现三分类：果实、果树、背景
"""

from os.path import join, exists, dirname, abspath, basename
from os import makedirs
import numpy as np
import time, pickle, argparse, glob, os, sys

# 添加父目录到路径
BASE_DIR = dirname(abspath(__file__))
ROOT_DIR = dirname(BASE_DIR)
sys.path.append(ROOT_DIR)

from RandLANet import Network
from tester_S3DIS import ModelTester
from helper_ply import read_ply
from helper_tool_fruittree import ConfigFruitTree as cfg
from helper_tool import DataProcessing as DP
from adaptive_sampling import AdaptiveSamplingStrategy, create_adaptive_sampling_strategy
import tensorflow as tf


def get_class_weights_fruittree():
    """
    计算果树数据集的类别权重
    根据数据分布，果实点较少，给予更高权重
    """
    # 根据实际数据分布调整
    # 果实约1.36%，果树约25.32%，背景约73.31%
    # 给果实更高的权重以平衡类别
    return np.array([3.0, 1.0, 1.0], dtype=np.float32)


class FruitTree:
    def __init__(self, test_tree_idx=1):
        self.name = 'FruitTree'
        self.path = BASE_DIR  # 使用fruittree文件夹作为根目录
        self.class_weights = get_class_weights_fruittree()  # 设置类别权重
        
        # 类别定义
        self.label_to_names = {
            0: 'fruit',      # 果实
            1: 'tree',       # 果树（除果实外的所有部分）
            2: 'background'  # 背景
        }
        self.num_classes = len(self.label_to_names)
        self.label_values = np.sort([k for k, v in self.label_to_names.items()])
        self.label_to_idx = {l: i for i, l in enumerate(self.label_values)}
        self.ignored_labels = np.array([])

        # 【步骤2】初始化自适应采样策略
        self.adaptive_strategy = create_adaptive_sampling_strategy(
            cfg, enable_adaptive=False)

        # 获取所有PLY文件
        self.all_files = glob.glob(join(self.path, 'original_ply', '*.ply'))
        self.all_files = sorted(self.all_files)
        
        if len(self.all_files) == 0:
            raise ValueError(f"错误: 在 {join(self.path, 'original_ply')} 中未找到PLY文件\n"
                           f"请先运行数据预处理脚本: python data_prepare_fruittree.py")
        
        print(f"找到 {len(self.all_files)} 个点云文件:")
        for i, f in enumerate(self.all_files, 1):
            print(f"  {i}. {basename(f)}")
        
        # 划分训练集和验证集
        if test_tree_idx > len(self.all_files):
            raise ValueError(f"错误: test_tree_idx={test_tree_idx} 超出范围，"
                           f"只有 {len(self.all_files)} 个文件")
        
        self.val_file = self.all_files[test_tree_idx - 1]
        self.val_split = basename(self.val_file)[:-4]
        
        print(f"\n数据集划分:")
        print(f"  验证集: {basename(self.val_file)}")
        print(f"  训练集: {len(self.all_files) - 1} 个文件")
        
        # 初始化容器
        self.val_proj = []
        self.val_labels = []
        self.possibility = {}
        self.min_possibility = {}
        self.input_trees = {'training': [], 'validation': []}
        self.input_colors = {'training': [], 'validation': []}
        self.input_labels = {'training': [], 'validation': []}
        self.input_names = {'training': [], 'validation': []}
        
        self.load_sub_sampled_clouds(cfg.sub_grid_size)

    def load_sub_sampled_clouds(self, sub_grid_size):
        """加载预处理后的点云数据"""
        tree_path = join(self.path, 'input_{:.3f}'.format(sub_grid_size))
        
        if not exists(tree_path):
            raise ValueError(f"错误: 预处理数据文件夹不存在: {tree_path}\n"
                           f"请先运行数据预处理脚本: python data_prepare_fruittree.py")
        
        print(f"\n加载预处理数据...")
        
        for i, file_path in enumerate(self.all_files):
            t0 = time.time()
            cloud_name = basename(file_path)[:-4]
            
            # 判断是训练集还是验证集
            if cloud_name == self.val_split:
                cloud_split = 'validation'
            else:
                cloud_split = 'training'

            # 读取文件
            kd_tree_file = join(tree_path, f'{cloud_name}_KDTree.pkl')
            sub_ply_file = join(tree_path, f'{cloud_name}.ply')

            if not exists(kd_tree_file) or not exists(sub_ply_file):
                raise ValueError(f"错误: 缺少预处理文件: {cloud_name}\n"
                               f"请先运行数据预处理脚本: python data_prepare_fruittree.py")

            data = read_ply(sub_ply_file)
            sub_colors = np.vstack((data['red'], data['green'], data['blue'])).T
            sub_labels = data['class']

            # 读取KDTree
            with open(kd_tree_file, 'rb') as f:
                search_tree = pickle.load(f)

            self.input_trees[cloud_split] += [search_tree]
            self.input_colors[cloud_split] += [sub_colors]
            self.input_labels[cloud_split] += [sub_labels]
            self.input_names[cloud_split] += [cloud_name]

            size = sub_colors.shape[0] * 4 * 7
            print(f'  [{cloud_split:11s}] {cloud_name:20s} '
                  f'{size * 1e-6:.1f} MB, {sub_colors.shape[0]} 点, '
                  f'耗时 {time.time() - t0:.1f}s')

        print(f'\n准备验证集投影索引...')
        
        # 准备验证集投影
        for i, file_path in enumerate(self.all_files):
            t0 = time.time()
            cloud_name = basename(file_path)[:-4]

            if cloud_name == self.val_split:
                proj_file = join(tree_path, f'{cloud_name}_proj.pkl')
                with open(proj_file, 'rb') as f:
                    proj_idx, labels = pickle.load(f)
                self.val_proj += [proj_idx]
                self.val_labels += [labels]
                print(f'  {cloud_name} 完成于 {time.time() - t0:.1f}s')

    def get_batch_gen(self, split):
        """生成训练/验证批次数据"""
        if split == 'training':
            num_per_epoch = cfg.train_steps * cfg.batch_size
        elif split == 'validation':
            num_per_epoch = cfg.val_steps * cfg.val_batch_size

        self.possibility[split] = []
        self.min_possibility[split] = []
        
        for i, tree in enumerate(self.input_colors[split]):
            # 【修复】在初始化possibility时就应用自适应权重
            if split == 'training' and self.adaptive_strategy.enable_adaptive:
                # 获取该点云的标签
                labels = self.input_labels[split][i]
                # 计算采样权重
                weights = self.adaptive_strategy.compute_sampling_weights(labels)
                # 权重高的点 → possibility小 → 被选中概率高
                # possibility = random / weights
                possibility = np.random.rand(tree.data.shape[0]) * 1e-3 / (weights + 1e-8)
            else:
                # 验证集或未启用自适应采样：使用均匀初始化
                possibility = np.random.rand(tree.data.shape[0]) * 1e-3
            
            self.possibility[split] += [possibility]
            self.min_possibility[split] += [float(np.min(self.possibility[split][-1]))]

        def spatially_regular_gen():
            for i in range(num_per_epoch):
                cloud_idx = int(np.argmin(self.min_possibility[split]))
                point_ind = np.argmin(self.possibility[split][cloud_idx])
                points = np.array(self.input_trees[split][cloud_idx].data, copy=False)
                center_point = points[point_ind, :].reshape(1, -1)
                noise = np.random.normal(scale=cfg.noise_init / 10, size=center_point.shape)
                pick_point = center_point + noise.astype(center_point.dtype)

                if len(points) < cfg.num_points:
                    queried_idx = self.input_trees[split][cloud_idx].query(pick_point, k=len(points))[1][0]
                else:
                    queried_idx = self.input_trees[split][cloud_idx].query(pick_point, k=cfg.num_points)[1][0]

                queried_idx = DP.shuffle_idx(queried_idx)
                queried_pc_xyz = points[queried_idx]
                queried_pc_xyz = queried_pc_xyz - pick_point
                queried_pc_colors = self.input_colors[split][cloud_idx][queried_idx]
                queried_pc_labels = self.input_labels[split][cloud_idx][queried_idx]

                dists = np.sum(np.square((points[queried_idx] - pick_point).astype(np.float32)), axis=1)
                delta = np.square(1 - dists / np.max(dists))
                self.possibility[split][cloud_idx][queried_idx] += delta
                self.min_possibility[split][cloud_idx] = float(np.min(self.possibility[split][cloud_idx]))

                if len(points) < cfg.num_points:
                    queried_pc_xyz, queried_pc_colors, queried_idx, queried_pc_labels = \
                        DP.data_aug(queried_pc_xyz, queried_pc_colors, queried_pc_labels, queried_idx, cfg.num_points)

                yield (queried_pc_xyz.astype(np.float32),
                       queried_pc_colors.astype(np.float32),
                       queried_pc_labels,
                       queried_idx.astype(np.int32),
                       np.array([cloud_idx], dtype=np.int32))

        gen_func = spatially_regular_gen
        gen_types = (tf.float32, tf.float32, tf.int32, tf.int32, tf.int32)
        gen_shapes = ([None, 3], [None, 3], [None], [None], [None])
        return gen_func, gen_types, gen_shapes

    @staticmethod
    def get_tf_mapping2():
        """TensorFlow数据映射函数"""
        def tf_map(batch_xyz, batch_features, batch_labels, batch_pc_idx, batch_cloud_idx):
            batch_features = tf.concat([batch_xyz, batch_features], axis=-1)
            input_points = []
            input_neighbors = []
            input_pools = []
            input_up_samples = []

            for i in range(cfg.num_layers):
                neighbour_idx = tf.py_func(DP.knn_search, [batch_xyz, batch_xyz, cfg.k_n], tf.int32)
                sub_points = batch_xyz[:, :tf.shape(batch_xyz)[1] // cfg.sub_sampling_ratio[i], :]
                pool_i = neighbour_idx[:, :tf.shape(batch_xyz)[1] // cfg.sub_sampling_ratio[i], :]
                up_i = tf.py_func(DP.knn_search, [sub_points, batch_xyz, 1], tf.int32)
                input_points.append(batch_xyz)
                input_neighbors.append(neighbour_idx)
                input_pools.append(pool_i)
                input_up_samples.append(up_i)
                batch_xyz = sub_points

            input_list = input_points + input_neighbors + input_pools + input_up_samples
            input_list += [batch_features, batch_labels, batch_pc_idx, batch_cloud_idx]
            return input_list

        return tf_map

    def init_input_pipeline(self):
        """初始化输入数据管道"""
        print('\n初始化输入管道...')
        cfg.ignored_label_inds = [self.label_to_idx[ign_label] for ign_label in self.ignored_labels]
        gen_function, gen_types, gen_shapes = self.get_batch_gen('training')
        gen_function_val, _, _ = self.get_batch_gen('validation')
        
        self.train_data = tf.data.Dataset.from_generator(gen_function, gen_types, gen_shapes)
        self.val_data = tf.data.Dataset.from_generator(gen_function_val, gen_types, gen_shapes)

        self.batch_train_data = self.train_data.batch(cfg.batch_size)
        self.batch_val_data = self.val_data.batch(cfg.val_batch_size)
        
        map_func = self.get_tf_mapping2()
        self.batch_train_data = self.batch_train_data.map(map_func=map_func)
        self.batch_val_data = self.batch_val_data.map(map_func=map_func)

        self.batch_train_data = self.batch_train_data.prefetch(cfg.batch_size)
        self.batch_val_data = self.batch_val_data.prefetch(cfg.val_batch_size)

        iter = tf.data.Iterator.from_structure(self.batch_train_data.output_types, 
                                               self.batch_train_data.output_shapes)
        self.flat_inputs = iter.get_next()
        self.train_init_op = iter.make_initializer(self.batch_train_data)
        self.val_init_op = iter.make_initializer(self.batch_val_data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='果树点云语义分割训练')
    parser.add_argument('--gpu', type=int, default=0, help='GPU编号 [默认: 0]')
    parser.add_argument('--test_tree', type=int, default=1, 
                       help='用于验证的果树编号（1-7）[默认: 1]')
    parser.add_argument('--mode', type=str, default='train', 
                       help='运行模式: train, test [默认: train]')
    parser.add_argument('--model_path', type=str, default='None', 
                       help='预训练模型路径（用于测试）')
    parser.add_argument('--num_votes', type=int, default=100, 
                       help='测试时的投票次数 [默认: 100]')
    FLAGS = parser.parse_args()

    # 设置GPU
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ['CUDA_VISIBLE_DEVICES'] = str(FLAGS.gpu)
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

    print("=" * 70)
    print("果树点云语义分割 - RandLA-Net")
    print("=" * 70)
    print(f"模式: {FLAGS.mode}")
    print(f"GPU: {FLAGS.gpu}")
    print(f"验证集: 第 {FLAGS.test_tree} 个果树")
    print("=" * 70)

    # 初始化数据集
    try:
        dataset = FruitTree(FLAGS.test_tree)
        dataset.init_input_pipeline()
    except Exception as e:
        print(f"\n错误: {e}")
        sys.exit(1)

    # 设置保存路径到fruittree文件夹
    if cfg.saving_path is None:
        cfg.saving_path = join(BASE_DIR, 'results', 
                              time.strftime('Log_%Y-%m-%d_%H-%M-%S', time.localtime()))
    cfg.train_sum_dir = join(BASE_DIR, 'train_log')

    if FLAGS.mode == 'train':
        print("\n开始训练...")
        print(f"结果保存路径: {cfg.saving_path}")
        print(f"TensorBoard日志: {cfg.train_sum_dir}")
        print(f"最大训练轮数: {cfg.max_epoch}")
        print(f"初始学习率: {cfg.learning_rate}")
        print("=" * 70)
        
        model = Network(dataset, cfg)
        model.train(dataset)
        
    elif FLAGS.mode == 'test':
        cfg.saving = False
        model = Network(dataset, cfg)
        
        if FLAGS.model_path != 'None':
            chosen_snap = FLAGS.model_path
        else:
            # 自动选择最新的模型
            results_dir = join(BASE_DIR, 'results')
            logs = np.sort([join(results_dir, f) for f in os.listdir(results_dir) 
                          if f.startswith('Log') and os.path.isdir(join(results_dir, f))])
            
            if len(logs) == 0:
                print("错误: 未找到训练好的模型")
                sys.exit(1)
            
            chosen_folder = logs[-1]
            snap_path = join(chosen_folder, 'snapshots')
            snap_steps = [int(f[:-5].split('-')[-1]) for f in os.listdir(snap_path) 
                         if f.endswith('.meta')]
            chosen_step = np.sort(snap_steps)[-1]
            chosen_snap = join(snap_path, f'snap-{chosen_step}')
        
        print(f"\n加载模型: {chosen_snap}")
        print(f"投票次数: {FLAGS.num_votes}")
        print("=" * 70)
        
        tester = ModelTester(model, dataset, restore_snap=chosen_snap)
        tester.test(model, dataset, num_votes=FLAGS.num_votes)

