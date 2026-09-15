# Wuji20 tracking 迁移文件清单

检查日期：2026-09-07。目标：`/root/meta_ar/emg2pose`。
本清单来自远端源码、Hydra 继承关系、Python import 和资源路径的只读检查。
更新（2026-09-08）：代码/资源与环境迁移、正式 baseline 和 NFS 运行验证均已完成；测试产物已清理。
结果与默认数据路径见 changelog.md 第 21.13、21.15 节。
环境版本已对齐原项目实际使用的 153 个有效 Python 包；
实际交付和限制统一记录在 [changelog.md](changelog.md) 第 21.12 节及新项目来源说明中。

当前统一遵循最小实现：后续实验只需记录实际配置、代码版本、数据/归一化路径、日志
和结果。“冻结”指一轮对比保持条件不变，不要求全量文件 hash 或额外审计系统。
本清单已记录的迁移 hash 为既有来源信息，不代表每次训练都要重复这些检查。

## 1. 来源和基线状态

- 已检查源码：`47.93.213.3:/root/meta/emg2pose`，分支 `main`。
- 当前 HEAD：`a2003d1a0cef319f499e647c0c7311bd4c70cf11`。
- 以下工作区文件已修改但未提交：
  - `manifests/data_splits/rawdata_weili_new.yaml`
  - `emg2pose/wuji_mesh_visualization.py`
  - `scripts/visualize_frozen_wuji_checkpoints.py`
- 新增但未跟踪：`emg2pose/tests/test_wuji_mesh_visualization_defaults.py`；另有生成目录。
- 因此，不能把“当前工作区内容”全部归于 HEAD。迁移时分别记录源 commit、采用的
  工作区文件及其 hash；不得为了整理来源而擅自提交或清理原项目。

用户补充：9 月 4 日启动的 baseline 出现低速解；更换归一化系数或随机种子后观察到
可以避免该现象，9 月 7 日已用其他归一化参数重启 baseline。此为用户提供的实验观察，
本次未验证原因或新 run 的最终效果。

**已确认：新项目迁移后从头训练生成自身 baseline，不复制旧 run 的权重，不要求旧
checkpoint 对照，也不等待原项目训练完成。** 今天的新 run 可作为代码与参数参考，
无需将其 run ID 或 checkpoint 作为迁移前置材料。新训练实际使用的源码、resolved
config、归一化文件和 seed 仍需明确，不能从旧文件默认值或文件名推断。
文件清单依据已检查的 tracking 实现整理；若选用的源码不同，再核对相应差异。

## 2. 核心 Python 文件

以下路径相对于源仓库；默认保留同名路径和完整文件，避免改变 checkpoint 类路径。

| 文件 | 用途 | 迁移处理 |
| --- | --- | --- |
| `emg2pose/__init__.py` | package 入口 | 原样保留 |
| `emg2pose/train.py` | Hydra 入口、模块构造、checkpoint 加载、训练 | 保留；调整 Validation/Test 执行边界和结果输出 |
| `emg2pose/test_analysis.py` | Test 按泛化类别、动作、用户的详细评测 | 参考原分组分析流程做最小适配；复用本次 Test 预测，结果统一写入 `result.json`，支持独立 checkpoint 评测 |
| `emg2pose/lightning.py` | DataModule、LightningModule、loss/指标调用 | 保留；修正按 stage 建 Dataset 及独立 Validation 的分组统计入口 |
| `emg2pose/data.py` | HDF5、窗口、mask、canonicalization | 完整保留，复用现有逻辑 |
| `emg2pose/transforms.py` | 固定归一化、噪声、通道 dropout | 完整保留，归一化 artifact 另行固定 |
| `emg2pose/handedness.py` | 左右手 EMG 通道映射 | 原样保留 |
| `emg2pose/wuji_handedness.py` | physical-side qpos → canonical-right | 原样保留 |
| `emg2pose/wuji_contract.py` | 唯一运行时 contract | 保留，作为 FK 所需常量的来源 |
| `emg2pose/constants.py` | 采样率、手指等共享常量 | 完整保留 |
| `emg2pose/networks.py` | TDS、SequentialLSTM | 完整保留，暂不逐类裁剪 |
| `emg2pose/pose_modules.py` | `BoundedWujiVelocityTrackingPoseModule` | 完整保留，维持类路径 |
| `emg2pose/metrics.py` | angle、FK、fingertip、velocity、per-finger 指标 | 完整保留，保持公式与聚合含义 |
| `emg2pose/wuji_torch_kinematics.py` | 可微 Wuji FK | 改为直接从 contract 读取常量，解除 retarget 导入链 |
| `emg2pose/generalization_metrics.py` | user/user-stage 分组及统计 | 原样复用 |
| `emg2pose/utils.py` | split 读取、mask、优化器与 scheduler 实例化 | 完整保留 |
| `emg2pose/early_stopping.py` | `MinEpochEarlyStopping` | 作为当前配置依赖保留；实际启用以新 run 为准 |
| `emg2pose/validation_visualization.py` | 候选数据结构、周期回调与视频输出 | Wuji 已改用 MuJoCo 3D 骨架，本地输出不依赖 W&B，保留 FFmpeg 编码 |
| `emg2pose/wuji_skeleton_visualization.py` | 原 `WujiPalmSkeleton3DRenderer` | 已提取骨架类及必要常量，使用新项目 URDF，默认 EGL 离屏渲染 |

### 为避免大幅裁剪而暂留的依赖

| 文件 | 暂留原因 |
| --- | --- |
| `emg2pose/stratified_sampling.py` | `train.py` 和 `lightning.py` 顶层 import；baseline 不必启用采样功能 |
| `emg2pose/kinematics.py` | `metrics.py` 顶层 import，即使实际使用 Wuji 指标也要能导入 |
| `emg2pose/mujoco_replay.py` | `validation_visualization.py` 只需其 `BONE_PAIRS`；MuJoCo import 位于函数内部 |
| `emg2pose/UmeTrack/__init__.py` | package 路径 |
| `emg2pose/UmeTrack/lib/__init__.py` | package 路径 |
| `emg2pose/UmeTrack/lib/common/__init__.py` | package 路径 |
| `emg2pose/UmeTrack/lib/common/hand.py` | `kinematics.py` 的类型依赖 |
| `emg2pose/UmeTrack/lib/common/hand_skinning.py` | `kinematics.py` 的导入依赖 |
| `emg2pose/UmeTrack/lib/common/pytorch3d_transforms_so3.py` | `hand_skinning.py` 的实际依赖，已是本地精简实现 |
| `emg2pose/UmeTrack/LICENSE` | 上述代码的许可证 |

无需复制整个 UmeTrack，也无需为上述导入安装完整 PyTorch3D。
`UmeTrack/dataset/generic_hand_model.json` 是官方手模型运行资源；显式使用当前 Wuji
metric 列表时不需要它。首版禁止回落到官方 default metrics，不为未启用的任务补资源。

## 3. Hydra 配置文件（10 文件结构已确认）

2026-09-07 用户确认：沿用官方按职责分组的组织方式，保留独立的 network、pose module、
decoder、optimizer、datamodule、split 和 transforms；移除历史实验的多层继承。
依据：[官方 config 目录](https://github.com/facebookresearch/emg2pose/tree/main/config)、
[官方 tracking 配置](https://github.com/facebookresearch/emg2pose/blob/main/config/experiment/tracking_vemg2pose.yaml)。

新项目目标结构如下，共 10 个 YAML 文件；其中新文件名表示迁移时整理生成，并非
全部在源仓库中已有同名文件：

```text
config/base.yaml
config/experiment/wuji_qpos20_tracking.yaml
config/network/tds_8ch.yaml
config/pose_module/wuji_velocity_tracking.yaml
config/pose_module/decoder/lstm.yaml
config/datamodule/wuji_qpos20.yaml
config/data_split/full_split.yaml
config/transforms/fixed_channel_norm_noise_dropout.yaml
config/optimizer/adamw.yaml
config/contracts/wuji_qpos20.yaml
```

| 目标配置 | 内容与来源处理 |
| --- | --- |
| `base.yaml` | 总入口、通用运行参数及 Hydra 输出设置，默认选择唯一 tracking 任务 |
| `experiment/wuji_qpos20_tracking.yaml` | 直接选择 pose module、decoder、network，记录任务条件、loss/指标、训练预算、scheduler 和 callbacks；合并历史实验链的最终有效覆盖值 |
| `network/tds_8ch.yaml` | 保留 TDS encoder 结构 |
| `pose_module/wuji_velocity_tracking.yaml` | 直接配置 `BoundedWujiVelocityTrackingPoseModule`、状态条件、速度积分和关节范围，不再继承 regression pose 模板 |
| `pose_module/decoder/lstm.yaml` | 保留 LSTM 输入输出维度、hidden size、层数、scale |
| `datamodule/wuji_qpos20.yaml` | 合并 default DataModule 的必要字段与 Wuji target/canonicalization 设置 |
| `data_split/full_split.yaml` | 保留 metadata 驱动的 split 加载方式 |
| `transforms/fixed_channel_norm_noise_dropout.yaml` | 保留输入变换组织；normalization 使用为新项目明确选定的 artifact |
| `optimizer/adamw.yaml` | 直接记录实际 AdamW 配置，去掉先选 Adam 再覆盖类型的过程 |
| `contracts/wuji_qpos20.yaml` | 保留唯一 Wuji 关节/坐标定义，这是相对官方目录新增的任务配置 |

下面的继承链和 16 文件列表仅记录**源项目依赖与参数来源**，不再作为新项目需要
逐一保留的配置清单。

已检查的 `experiment=wuji_qpos20_tracking` 实际继承链为：

```text
wuji_qpos20_tracking
→ wuji_qpos20_t0_latest_all_200ep_earlystop
→ wuji_qpos20_w1_latest_all_200ep_earlystop
→ wuji_qpos20_w1
→ wuji_qpos20_common
→ regression_vemg2pose_8ch
```

迁移时读取以下源文件的组合结果，将最终有效参数整理到上述 10 个文件，不保留
五个历史实验祖先文件、通用 regression pose 模板、DataModule default 继承层或 Adam 占位配置。

```text
config/base.yaml
config/experiment/wuji_qpos20_tracking.yaml
config/experiment/wuji_qpos20_t0_latest_all_200ep_earlystop.yaml
config/experiment/wuji_qpos20_w1_latest_all_200ep_earlystop.yaml
config/experiment/wuji_qpos20_w1.yaml
config/experiment/wuji_qpos20_common.yaml
config/experiment/regression_vemg2pose_8ch.yaml
config/network/tds_8ch.yaml
config/pose_module/vemg_with_initial_state.yaml
config/pose_module/decoder/lstm.yaml
config/datamodule/default.yaml
config/datamodule/wuji_qpos20.yaml
config/data_split/full_split.yaml
config/transforms/fixed_channel_norm_noise_dropout.yaml
config/optimizer/adam.yaml
config/contracts/wuji_qpos20.yaml
```

迁移时仅调整必要配置：

- 参数以为新项目选定的 resolved config 为依据，可参考今天的新 run，但不依赖其权重或完成状态。整理后做一次最终有效
  配置对照，路径、日志标识、Validation/Test 边界等有意改动单独列出；不为配置整理
  额外启动完整训练，不恢复官方的 16 通道或默认训练超参数。
- `base.yaml` 的默认 experiment/transforms 指向保留的 Wuji tracking 配置组，避免引用
  已排除的 `tracking_vemg2pose` 和 `rotation_augmentation`。
- 数据和 normalization 路径改为新项目固定材料；保留 `EMG2POSE_NORM_STATS_PATH`
  的明确传入方式或等价的显式配置，保存实际解析结果。
- logger 的个人 entity、历史 run/group 名改成当前运行值；本地 smoke 不依赖 W&B。
- 继承配置中的 seed 42、每卡 batch 256、2 GPU、min 100/max 200 epoch 和 patience 20
  已用于新项目正式 baseline；结果见 changelog.md 第 21.13 节。
- Wuji contract 的右手 URDF 路径改为 `assets/wuji/urdf/right.urdf`，保持关节顺序、
  limits、符号映射和 URDF 文件内容不变。历史生成字段仅作 provenance，不触发 retarget。

可仅作为来源档案保留 `config/contracts/provenance/wuji_qpos20_generation_v1.yaml`，
它不是第二套运行时 contract，也不是训练必需配置。

## 4. 资源和环境文件

| 来源 | 新项目路径/处理 |
| --- | --- |
| `LICENSE` | 原样保留 |
| `setup.py` | 原样保留 package 名 `emg2pose` |
| `setup.cfg` | 保留已有配置，不额外建立检查体系 |
| `pixi.toml`、`pixi.lock` | 作为源环境基准复制；安装前核对二者与候选 run 环境的一致性，不随意升级 |
| `.gitignore` | 复用并补充数据、checkpoint、日志和结果目录 |
| `third_party/wuji-retargeting/wuji_retargeting/wuji-description/hand/body/urdf/right.urdf` | `assets/wuji/urdf/right.urdf` |
| `third_party/wuji-retargeting/wuji_retargeting/wuji-description/LICENSE` | `assets/wuji/LICENSE` |

右手 URDF 已读取并核对 SHA-256：
`47aa811f1657ad236a1e22f009128d58a7e38045eca59fce0cca08c65a949b74`，与当前 contract 一致。

用户已指定效果参考：本机
`/home/current-robot/emg2pose_visualizations/strictsplit_best4_all16_actions_continuous15s_highres_20260906`
中的 `individual/T0_Wuji20.mp4`。已查看示例帧，并核对 manifest：黑色背景、绿色 GT、
红色预测、球形关节点和有厚度的骨骼连线，使用 **MuJoCo 3D skeleton**，不显示手掌表面。
单视频为 960×540、20 fps；参考导出为 15 秒连续推理。

因此，原先的 Wuji OpenCV 二维投影已替换。本次最小补迁移范围是：

```text
emg2pose/wuji_skeleton_visualization.py（提取原 WujiPalmSkeleton3DRenderer 及必要常量）
third_party/wuji-retargeting/wuji_retargeting/wuji-description/hand/body/meshes/right/right_palm_link.STL
third_party/wuji-retargeting/wuji_retargeting/wuji-description/hand/body/meshes/right/right_finger{1..5}_link{1..4}.STL
third_party/wuji-retargeting/wuji_retargeting/wuji-description/hand/body/meshes/right/right_finger{1..5}_tip_link.STL
```

最后三行表示实际存在的 26 个 STL：1 个 palm、20 个 link、5 个 tip。迁到
`assets/wuji/meshes/right/` 保持 URDF 的相对路径，修改 renderer 的硬编码 URDF 路径。
**现有 `WujiPalmSkeleton3DRenderer` 也用 MuJoCo 加载完整 URDF，不能因为只显示骨架
就省略 STL。** 这些资源是复用现有加载方式的依赖，画面中仍隐藏 mesh。原 renderer
含工作区修改，取用户参考效果对应的实际代码；不搬入独立 mesh 展示类、四模型对比
或 16 动作批量脚本，也不重写 renderer。

沿用参考参数：`show_palm=false`、`white_background=false`、关节点半径 0.006、
骨骼半径 0.0025、相机距离 0.38，方位角 180°、仰角 -20°。
周期预览已接入现有 callback 并解除其 W&B 依赖，配置已启用本地视频；训练开关仍关闭。
在当前 max_epochs=200、target_num_steps=40 配置下，每 5 个 epoch 以及最终/早停时生成，
每次最多 2 个固定和 2 个高误差片段，每段最多 5 秒；保存到本次日志目录的
`validation_videos/epoch_XXXX/`。预览按实际采样率取连续有效片段，不拉伸或拼接窗口。
模块导入、回调配置和 26 个 URDF mesh 引用检查已通过。
只参考画面效果，不将参考目录的旧 Test 样本或四模型结果用于本项目搜索。
视频时长须对应真实预测时长；15 秒版本需连续预测 15 秒，不能把现有短窗口拉长播放。

## 5. 复用的测试文件

不增加原项目全套测试作为迁移门槛。下列是后续需要时可复用的测试来源；本次前四步
未迁移测试目录，只对改动执行了五个无真实数据的边界检查。训练运行不依赖这些测试文件。

| 文件（均在 `emg2pose/tests/`） | 保留范围 |
| --- | --- |
| `test_handedness_data.py` | 左右手 Dataset、qpos convention、有效 mask、DataModule 传参 |
| `test_wuji_handedness.py` | qpos 符号、右手不变和往返映射 |
| `test_emg_input_transforms.py` | 固定 normalization、noise 和 dropout |
| `test_norm_noise_dropout_data_pipeline.py` | 归一化顺序、Validation 确定性；experiment 改为唯一 tracking |
| `test_wuji_velocity_tracking.py` | GT 初始姿态、速度积分、joint limits、唯一 tracking 配置 |
| `test_wuji_training_losses.py` | FK 固定数值/梯度、相同序列零误差、速度时间尺度；去掉 W0/W1/V0 对照配置断言，limits 直接从 contract 取 |
| `test_wuji_fk_moving_landmarks.py` | 15 个移动 landmarks 和 5 个指尖的聚合口径 |
| `test_wuji_qpos_loader_config.py` | 仅检查唯一 tracking 的 canonical DataModule |
| `test_generalization_metrics.py` | 现有分组标签、校验和汇总逻辑 |
| `test_min_epoch_early_stopping.py` | 若沿用该 callback，保留行为断言并只检查唯一 tracking 配置 |

`test_validation_visualization.py` 可只选 20 维视频编码用例，与一次 smoke 合并验证。
`test_wuji_contract.py` 仅提取 canonical-right、20 维/limits 与右手 URDF 对应断言；
不为通过其左右手 retarget/provenance 全量测试而迁移整个转换工程。

不照搬 `test_wuji_offline_evaluation.py`，它依赖 `test_analysis.py` 和历史 Test 对比脚本。
补充后的入口验证显式关闭 Test 的边界、默认训练后 Test、分组计数与用户等权汇总。现有测试已自行生成
小型 HDF5 fixture 的部分可直接沿用，不要求额外复制官方测试数据集。

## 6. 运行材料：与源码分开迁移

| 材料 | 已定位路径/状态 | 用途 |
| --- | --- | --- |
| 完整 Wuji 数据 | `/root/meta/emg2pose_weili_new_wuji/` | 正式 snapshot 的候选来源；复制当前 metadata 引用且通过审计的 HDF5，不按目录所有文件盲拷 |
| metadata | `/root/meta/emg2pose_weili_new_wuji/metadata.csv`，1,733,398 bytes | 固定 split/file list 的来源；本次仅确认路径和大小 |
| 转换来源记录 | `/root/meta/emg2pose_weili_new_wuji/conversion_inventory.csv`，3,724,463 bytes | 保留审计引用，无需带转换实现 |
| split manifest | 源仓库 `manifests/data_splits/rawdata_weili_new.yaml` | 当前工作区有修改，保存实际版本，不能只引用旧 HEAD |
| 新 normalization 候选文件 | `/root/meta/emg2pose_artifacts/normalization/emg2pose_weili_new_wuji_strict_user_train_canonical_right_20260904.json` | 仅确认存在；**不能据文件名认定今天的 run 正在使用它** |
| 另一个现存 normalization | `/root/meta/emg2pose_artifacts/normalization/emg2pose_weili_new_strict_user_train_canonical_right_20260904.json` | 仅作为路径线索，不自动替代 Wuji baseline 的实际参数 |
| 小样本 | 等现有训练结束后，直接读取原项目 Train/Validation 中的少量左右手样本，暂不复制 | 精确 session 清单须结合当前 metadata 确认；源数据只读，输出和可写缓存放到新项目 |
| 新项目训练参数 | 明确源码版本、配置、normalization 和 seed，可参考今天的 run | 新项目从头训练使用，不需要原 run 的权重或完成结果 |

已有 `/root/meta/emg2pose_weili_new_wuji_smoke/` 和 `..._smoke16/` 目录，但其文件名
包含 `gesture4`、`motionwithwrist`，本次未核对当前 split，不能直接当成 Train/Validation
验证集。迁移样本以当前 metadata 的实际归属为准，不为凑 smoke 使用 Test 样本。

已定位的**历史 checkpoint 路径，仅留作记录，不属于迁移材料**：

```text
/root/meta/emg2pose/.worktrees/wuji-native-qpos/logs/2026-09-03/wuji_qpos20_tracking_corrected_20260903_211306/emg2pose_new/xsyspyov/checkpoints/best-angle-epoch=0109-step=00015070.ckpt
```

文件存在，71,513,745 bytes。本次仅核对路径和大小，未加载权重或重新验证最佳指标。
不复制它，也不要求用它进行迁移行为对照。新项目的小规模检查和正式训练均从随机
初始化开始，保存与重新加载新项目自身生成的 checkpoint。Checkpoint、HDF5、日志和
视频不进入 Git。

## 7. 迁移中确实需要的少量调整

1. **解除 FK 到转换工程的导入链。** 当前链为
   `wuji_torch_kinematics → wuji_qpos → wuji_raw_source → data_trans_conversion → handled_new_conversion`。
   FK 实际只取 `CANONICAL_JOINT_NAMES` 和 `CONTRACT_PATH`，改从 `wuji_contract` 读取即可。
   因此不迁移这些 retarget/conversion 模块，也不重写 FK 数学实现。
2. **Validation/Test 分离。** `train.py` 的 `eval=true` 会调用 `trainer.validate`
   和 `trainer.test`；`test_every_n_epochs=null` 只关闭周期 Test。`lightning.py`
   的 `setup(stage)` 当前还会无条件构建三个 split，单设 `eval=false` 也不足以避免
   打开 Test 文件。需小幅调整 setup 的 stage 分支和训练后评测入口。
3. **保留独立 Validation 的分组指标。** 当前 `_is_fitting_validation()` 限制在
   FITTING 阶段，直接 `trainer.validate()` 不会生成 `val_user_loss`/`val_user_stage_loss`。
   新入口需复用相同 tracker 和权重口径，让独立 Validation 也能汇总；不能以旧日志中
   其他 checkpoint 的指标补齐结果。
4. **本地结果与固定片段输出。** 现有训练函数只打印结果；视频 callback 依赖 W&B，
   历史对比脚本还会计算 Test 或重新挑 failure 样本。新增一个短的 Validation 导出入口，
   复用已有 model/DataModule、metric 和 renderer，写 `result.json`、少量 NPZ 和 MP4。
   固定片段按 session/窗口记录并复用，不对每个模型重新选样本。

上述第 1–3 项及本地结果输出已在前四步中实现；固定片段导出留到真实数据 smoke 阶段。
无需创建通用 Adapter、
数据库、Scheduler、多 Agent 服务或自动恢复系统。当前 `checkpoint` 参数在训练入口
中主要用于加载模块，未向 `trainer.fit` 传入 `ckpt_path`；不能把它宣传为完整优化器/
scheduler 状态续训，完整恢复留到后续需要时处理。

## 8. 不迁移的内容

- 独立 MANUS75、IMU、Meta16、EmgFormer、regression 和历史 ablation 入口/配置；
  旧 tracking 配置祖先仅用于提取最终参数，不进入新配置结构。共享 Python 文件中的
  未启用逻辑允许暂留。
- `wuji_pose_modules.py`：属于 direct-sequence 路线，当前 tracking 类实际位于 `pose_modules.py`。
- retarget、raw source、qpos artifact、batch conversion、collision repair/audit 代码和 CLI。
- 整个 `third_party/wuji-retargeting` 子模块及 `.gitmodules`；只抽取所需 URDF/许可证。
- `scripts/compare_wuji_checkpoints.py` 和整套历史 Test 报表脚本；`test_analysis.py` 已按新需求精简接入，不照搬历史窗口步长或 CSV 工作流。
- 原 `.git/` 历史、`.pixi/` 环境目录、缓存、日志、历史 checkpoint 和生成视频。
- 原 `AGENTS.md` 与 README 不直接套用到新项目：保留来源记录，新项目写简短用途、命令
  和边界说明；原仓库文件不修改。

## 9. 本次检查的限制

源码导入链、配置文件存在性、URDF 内容/hash、资源和参考 checkpoint 路径已检查。
已完成配置解析、CPU 模型/指标构造、五个边界检查、正式 baseline 和完整 NFS 数据的
运行验证。数据副本已核对文件清单和大小，并按日期完成 210 条原始 EMG 的
数值复算抽查；未进行全量波形审计或 NFS/本地盘严格性能对照。
