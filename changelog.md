# EMG2Pose Autoresearch 框架设计记录

## GitHub 仓库范围

本仓库仅包含本地 autoresearch 框架：主控代码、角色说明、任务配置、模板、测试和设计记录。
`migration-work/` 中的训练源码副本、服务器训练项目、数据集、已安装环境和运行产物不上传。
`task.yaml` 保留本机部署配置；其他机器使用前需要调整 SSH 主机、路径及服务器代码基准。
运行依赖 Python、PyYAML、Codex CLI 和可访问训练服务器的 SSH 配置。
后文保留分阶段设计与历史验证记录，应结合实际配置和运行状态判断当前进度。

> 状态：英文 Main Agent 入口、目标配置、训练/分析单任务交接、状态/结果查询和暂停调度已实现，通过 42 项本地测试；尚未启动真实研究验证。旧自动实验产物已清理，当前没有活动目标或实验。\
> 最后更新：2026-09-14\
> 目标服务器：`47.93.213.3`\
> 目标项目：远端 `/root/meta_ar/emg2pose`；来源项目 `/root/meta/emg2pose`\
> 本文记录框架边界、实施决策和后续方向；已完成独立项目与环境迁移的前四步。

远端项目已建立于 `/root/meta_ar/emg2pose`，完成代码、环境及配置迁移。
正式 baseline 已于 2026-09-08 完成，环境与原项目实际版本一致。
两份数据集已复制到 `/mnt/nfs/zhangyf/meta/`，新项目默认读取其中的 Wuji 数据和归一化 JSON。
NFS 完整 Train/Validation 运行验证已通过；现有证据支持训练、评测、checkpoint
和周期骨架视频链路可运行，不代表所有场景均无问题或 NFS 性能等同本地磁盘。

**当前优先约定：所有实施、验证和记录均遵循最小实现原则。** 文中“冻结实验条件”
指一轮对比期间保持数据划分、归一化和评测口径不变，不要求 SHA 文件冻结系统。
当前保存实际配置、代码版本、数据/归一化路径、日志和结果即可；不强制全量 HDF5 hash、
逐实验重复 hash、独立审计报告或额外 Contract 服务。后文的 hash/schema/版本化示例
属于可选演进内容，不作为当前前置要求。已存在的来源记录保留，不继续扩展其体系。

2026-09-07 已确认：优先小规模实现与必要验证。当前已交付独立可运行项目、
一份 baseline 配置、运行命令、正式 baseline 结果及独立数据副本；下一步接入
串行实验。文中的多 Agent、并行调度、完整状态机、
Pareto、视觉评价和新指标研究属于后续演进，不作为当前迁移的验收条件。

文件级清单见 [MIGRATION_FILES.md](MIGRATION_FILES.md)：已根据 2026-09-07 远端
源码检查记录核心文件、配置继承、资源和必要局部调整。新项目迁移完成后从头训练，
生成自己的 baseline，不要求复制旧 checkpoint 或等待原项目训练结束。原项目今天
重启的 run 可作为参数参考；新训练使用的归一化和 seed 仍需明确记录。

### 最新框架决定：Agent 负责实验实现与启动（2026-09-08）

用户明确扩大 Agent 的实验修改范围，包括但不限于模型结构与 Python 实现、数据集输入
配比和采样策略、数据增强方式、损失及其他训练参数。首版不再限制为配置级实验。
权限以禁止事项和受保护测量边界为主，允许修改示例不是穷举白名单。用户进一步明确：
不得修改 Validation/Test，不得将其样本或派生信息用于训练，不得修改主要指标计算程序。
文件级保护与共享文件中的功能级保护结合，具体文件、函数和字段清单见第 10 节。
Agent 根据实际改动准备实验、进行必要的小规模验证，并通过 SSH 在服务器上启动和
检查训练；不采用固定 `runner.py` 作为统一实验执行入口，也不要求先把所有实验变化
封装成预设参数接口。

本机 `loop.py` 已实现；2026-09-13 已改为单实验状态机，只负责调用 Codex、传递任务与历史、
保存当前实验状态、等待结果及控制单次超时，核验后退出；实验命令和实现由 Agent 根据任务决定。训练、评测中的数值
计算仍由实际程序完成。Agent 的工作说明需要覆盖规划、实现、启动、检查和分析，
不能只要求返回配置提案。当前使用 scientist 和 verifier 两个独立、顺序调用的角色：
scientist 实现并启动实验，verifier 核验后编写记忆；loop 仅在通过核验后保存记忆。
保留串行、每实验独立记录和最小必要验证，不新增并行 Agent 编排或通用调度系统。本决定替代此前“仅配置白名单＋固定 runner 启动”的建议。

### 研究流程与 coordinator 改造（2026-09-14，最小主控链路已实现）

下一步将围绕问题分析、路线生成、实验验证与跨实验综合重整研究流程，并增加
coordinator 统筹研究问题、路线和任务选择。具体计划见第 20.1～20.7 节。
2026-09-13 已确认采用接近 Danus `codex` 分支的入口：以本仓库为工作目录启动的
交互式 Codex session 直接担任 Main Agent；由它讨论目标、调用框架执行工具并统筹研究。
当前后端已改为 scientist/等待/verifier 单实验状态机；2026-09-14 已接入英文 Main Agent 入口、
目标配置与方案快照，Scientist/Verifier 使用独立角色目录。实现与使用方式见第 21.19 节。
后文早期“全部延后”的描述不再代表本次
研究统筹改造的优先级；并行调度、完整假设树服务等仍按实际需要考虑。

## 1. 背景与目标

当前课题基于 Meta 官方 `emg2pose` 开源项目，使用自研 8 通道 EMG 设备和自采数据，已经形成了包含数据转换、训练、评测、可视化和多种实验分支的研究工程。现有主要任务包括：

- 8 通道 EMG 到 75 维 MANUS 关节位置；
- MANUS75 direct regression；
- MANUS75 velocity tracking；
- EMG-only 与 EMG+IMU；
- 20 维 Wuji qpos regression/tracking；
- 用户、动作和 user-stage 泛化评测；
- 固定 checkpoint、可视化和误差分析流程。

本项目希望在现有研究工程上增加 Autoresearch 能力，而不是从零生成一个新的 ML 项目。长期期望系统能够：

1. 读取当前研究状态和历史实验；
2. 提出明确、可验证的研究假设；
3. 将一批互相独立的实验交给不同 Worker；
4. 在隔离 worktree 中修改代码或 Hydra 配置；
5. 自动完成测试、smoke、训练、监控和固定评测；
6. 在训练结束后按需启动 Result Analyst；
7. 保存实验事实、失败原因和可复用 insight；
8. 由 Main Agent 综合一批可靠结果，判断改动有效性并规划下一轮；
9. 将来兼容 Visual Judge、Metric Researcher 和新的评测指标；
10. 长时间运行时能够暂停、恢复，并避免重复训练和污染主仓库。

## 2. 借鉴的系统思想

当前方案不直接复制某一个现有框架，而是选择性借鉴：

- `karpathy/autoresearch`：极小的“修改—训练—评测—保留/丢弃”闭环，以及固定评测器的思想；
- Arbor：Coordinator/Executor 分工、Hypothesis Tree、独立 Git worktree、dev/held-out discipline；
- Deep Researcher Agent：长训练状态机、无 LLM 训练监控、实验账本、SSH/Slurm 执行；
- Danus：角色权限分离，未经验证的内容不能进入可信事实层；
- ARK4piEval：执行角色与评估角色分离，按需启动短生命周期 Agent，并依靠外部记录恢复上下文。

## 3. 核心设计原则

### 3.1 从简单、可信的固定评测闭环开始

第一版先复用现有训练与评测实现，完成独立项目迁移和一次小规模闭环验证，再冻结
数据并运行正式 baseline。之后串行进行实验，保留完整指标并人工分析。
多 Agent 编排、模型源码搜索、视觉评价和新指标研究逐步增加。

### 3.2 固定的是 Campaign，不是整个框架

一轮研究对比期间，保持相同的数据和划分、归一化参数、评测方式以及约定的训练预算。
只改变该次假设涉及的变量。用实际训练配置与简短说明记录这些条件即可；若条件改变，
明确另起一轮对比，不混用旧结果。当前不要求创建单独的 Contract 文件或版本注册系统。

### 3.3 首版直接服务 Wuji20，通用引擎后续再抽取

首版允许少量脚本直接使用 EMG2Pose 的实际命令和路径配置，不实现插件系统或通用
Adapter 框架。任务定义集中在一份 YAML，避免在多个入口重复维护。
以下是后续抽取通用引擎时的原则：

“通用”不意味着 Main Agent 不知道 8/16 通道、MANUS75 或 Wuji20。正确含义是：

- 通用控制层的源代码不写死 EMG2Pose 细节；
- EMG2Pose Research Contract 提供任务、数据、指标和保护边界；
- EMG2Pose Adapter 把抽象动作翻译成真实 Hydra/Lightning 命令；
- Main Agent 每轮都读取 Contract 和实验历史后再做决策。

### 3.4 LLM 负责开放式判断，确定性代码负责可靠性

LLM Agent 负责：

- 提出 hypothesis；
- 实现模型、数据输入配比、增强方式及其他实验修改；
- 准备运行环境与命令，执行必要验证并启动、检查服务器训练；
- 解释结果；
- 提炼 insight；
- 规划下一轮。

实验准备和启动由 Agent 负责，不设置固定 runner 统一承接实验命令。训练和评测代码
负责数值计算与产物输出；本机循环程序只保留 Codex 调用、上下文传递、运行状态及预算
控制。GPU 显式指定，失败后依据日志处理；重试记录单独保存，不覆盖原失败记录。

后续按需要扩展为：

- worktree 和 GPU 分配；
- 参数、路径、hash 和 Hydra resolved config 校验；
- 训练进程启动、PID、超时和恢复；
- checkpoint 定位；
- hard metrics 计算；
- JSON Schema 验证；
- append-only 实验记录；
- protected-path enforcement。

### 3.5 无状态 Agent、有状态研究系统

首版每个实验一个结果目录，保存假设、配置、日志、checkpoint、指标和人工分析，
不建设数据库、Hypothesis Tree 或独立记忆服务。后续各 Worker、Result Analyst 和
Visual Judge 可以按需启动并退出，依靠这些外部记录恢复上下文。

## 4. 总体架构

当前最小流程：

```text
Agent 读取任务和历史，提出假设
→ Agent 修改代码或配置，准备并验证实际运行命令
→ Agent 通过 SSH 启动、检查服务器训练，运行固定 Validation 评测
→ 每实验目录保存配置、日志、checkpoint、result.json 和少量预测/可视化
→ 独立 verifier 检查合规性和实际结果，编写记忆
→ loop 保存通过核验的记忆，按预算决定是否调用下一轮 scientist
```

首版不部署独立 Scheduler、Worker 或 Result Analyst。以下为后续架构参考，
不要求在迁移或首次 baseline 前实现：

```text
Main Agent / Coordinator
  ├─ 读取 Research Contract、Hypothesis Tree 和 Experiment Ledger
  ├─ 分析当前 baseline、成功/失败路线和资源
  ├─ 提出一批互相独立的实验
  └─ 输出 batch_plan.json
                    │
                    ▼
Experiment Scheduler（确定性）
  ├─ 校验 ExperimentSpec
  ├─ 为每个实验创建独立 worktree/branch
  ├─ 分配不重叠 GPU
  └─ 启动 Experiment Worker
                    │
                    ▼
Experiment Worker（短生命周期 Agent）
  ├─ 阅读单一 hypothesis 和必要上下文
  ├─ 修改允许的代码或 Hydra 配置
  ├─ 添加/运行测试
  ├─ 解析最终 Hydra 配置
  ├─ 运行单 batch smoke
  └─ 输出 implementation.json / READY
                    │
                    ▼
Experiment Runner（确定性状态机）
  ├─ 提交正式训练
  ├─ 无 LLM 监控 PID/GPU/log/checkpoint
  ├─ 运行固定 Validation evaluator
  ├─ 导出 predictions 和标准可视化
  └─ 输出 result.json
                    │
             ┌──────┴────────┐
             ▼               ▼
      Result Analyst     Visual Judge（后续可选）
             │               │
             └──────┬────────┘
                    ▼
        Experiment Ledger / Hypothesis Tree
                    │
                    ▼
                Main Agent
```

## 5. Agent 与非 Agent 角色（后续演进）

以下角色分离、权限和状态机是后续参考，不是首版必需模块。当前 Agent 负责规划、
实现、实验启动与结果分析；数据、任务语义、评测和 Test 边界沿用已确认约定。

### 5.1 Main Agent / Coordinator

职责：

- 保持整个研究目标和路线组合；
- 读取已完成实验的可靠摘要；
- 识别当前瓶颈、混杂因素和未探索方向；
- 一次规划 1～4 个相互独立的实验；
- 指定每个实验的单一主要 hypothesis、预期机制、控制变量和成功标准；
- 综合整个 batch 的结果，而不是只追逐最新单一分数；
- 维护 Pareto frontier、dead ends 和下一轮计划。

首版 Agent 可以直接修改实验代码并通过 SSH 启动训练；Test 仍不参与搜索。
如后续拆分 Coordinator 与 Worker，再明确它们之间的职责，不预先限制启动必须经 runner。

### 5.2 Experiment Worker

每个实验创建一个新的 Worker。Worker 只负责忠实实现一个已经批准的 ExperimentSpec，不擅自改变研究问题。

Worker 可以：

- 阅读必要源码、配置和当前 baseline；
- 在自己的 worktree 中修改被允许的文件；
- 编写或更新测试；
- 运行静态检查、配置解析和 smoke；
- 记录实施说明，根据实际实现准备命令并启动、检查训练。

Worker 不可以：

- 修改 Test、split、hard evaluator 或坐标 contract；
- 修改其他实验 worktree；
- 自行 merge、push 或改动 main；
- 将自己的实验改成另一条未经 Main Agent 记录的研究路线；
- 根据 Test 结果调参。

### 5.3 Experiment Runner / Supervisor（旧架构参考，当前不采用）

2026-09-08 已决定由 Agent 启动实验，固定 `runner.py` 不作为首版模块。以下状态机
只供未来确有调度或恢复需求时参考，不要求提前实现。

建议状态：

```text
PLANNED
→ IMPLEMENTING
→ READY
→ QUEUED
→ RUNNING
→ TRAIN_DONE
→ EVALUATING
→ RESULT_READY
→ ANALYZING
→ COMPLETE
```

异常终态：

```text
INVALID_PROPOSAL
INVALID_PRECHECK
SMOKE_FAILED
TRAIN_FAILED
EVAL_FAILED
CANCELLED
```

### 5.4 Result Analyst

每个实验完成后按需启动。它不收集原始数值，确定性 collector 已经完成这项工作；它负责解释：

- 是否真正改善；
- hypothesis 是否被证据支持；
- 是否存在数据、训练预算、checkpoint 或任务定义混杂；
- 对不同用户、动作、手侧和泛化类型有什么影响；
- 改动是否值得保留；
- 得到了什么可复用 insight；
- 下一步有哪些有机制依据的实验。

Result Analyst 与实现该实验的 Worker 分离，减少确认偏差。

### 5.5 Visual Judge（后续）

Visual Judge 只看到匿名、标准化的 Validation 可视化和固定 rubric，不看到实验名称、hypothesis、指标和“新/旧模型”身份。它输出结构化视觉判断和具体失败时间段。

### 5.6 Metric Researcher（后续）

Metric Researcher 可以提出并实现新的 diagnostic metric，但只能追加，不得删除、改写或替代当前 hard metrics。候选指标需要经过离线回放、稳定性检查、视觉/人工校准和独立验证，才能进入新版本 Evaluation Contract。

## 6. 第一版唯一 Campaign（已决定）

第一版正式选择 **Wuji20 velocity tracking** 作为唯一研究主线，不同时混入
MANUS75、Wuji regression、EMG+IMU 或官方 Meta20。

固定任务定义：

```text
Campaign: wuji_qpos20_tracking
Input: 8-channel filtered EMG
Target: 20-dimensional Wuji qpos in radians
Stored target convention: physical side
Model-facing convention: canonical right
Left-hand qpos mapping: negate indices [5, 9, 13, 17]
Condition: provide ground-truth initial qpos
Prediction: velocity increment
Output constraint: Wuji joint limits
Baseline model: TDS encoder + 2-layer SequentialLSTM
Primary selection: minimize val_normalized_angle on Validation
Guardrails: FK MPJPE, fingertip error, velocity and generalization metrics
Test: final controlled gate only
```

9 月 3 日修正 handedness 后的 W&B run `xsyspyov` 可作为架构和效果参考：

- Validation normalized angle MAE：约 0.08877；
- Validation raw qpos MAE：约 0.14815 rad；
- Validation Wuji FK MPJPE：约 15.97 mm；
- Validation fingertip error：约 24.52 mm；
- Validation-best checkpoint：epoch 109 / step 15,070；
- 训练、Validation、Test 和可视化均使用相同 canonical-right target 口径。

该 run 只作为参考。正式 Autoresearch baseline 必须在新的不可变数据 snapshot
上重新训练，不能直接假设旧 checkpoint 与仍可能变化的数据目录完全可复现。

2026-09-07 用户补充：9 月 4 日启动的 baseline 出现低速解；更换归一化系数或随机
种子后观察到可避免该现象，今天已用其他归一化参数重启 baseline。该 run 可作为
代码与参数参考，不迁移其训练权重。新项目明确源码版本、resolved config、
normalization 文件/hash 和 seed 后，从头训练生成自身 baseline；不要求取得原 run
的 checkpoint。该观察不等于已验证原因或新 run 最终效果，不据此扩展为多 seed
或大规模对照验证任务。

以下方向不属于第一 Campaign，如需研究应另建 Campaign：

```text
wuji_qpos20_regression
emg_imu_wuji_qpos20_tracking
manus75_tracking_8ch
manus75_regression_8ch
meta_official_16ch_reference（只读参考）
```

## 7. Research Contract（后续可选结构）

当前通过实际训练配置和 README 记录实验条件即可，无需额外创建此结构。
已有 `config/contracts/wuji_qpos20.yaml` 是运行时需要的关节/左右手定义，继续保留；
它与本节设想的研究管理 Contract 不同。

首版使用一份 YAML 和少量关键字段检查，不建设复杂 JSON Schema 或注册系统。
主指标、所有 required metrics 和数据语义在正式 baseline 前冻结；初期人工分析
guardrail 指标，不启用自动判优。具体退化阈值在允许自动保留/淘汰实验前冻结并
记录为新的决策规则版本，不追溯改写旧结论。

下面仅是未来需要更严格自动化审计时的结构示例，snapshot/hash 字段不是当前启动要求：

```yaml
campaign:
  id: wuji_qpos20_tracking
  adapter: emg2pose
  baseline_id: frozen_baseline

task_signature:
  modality: emg
  input_channels: 8
  sampling_rate_hz: 2000
  target_kind: wuji_qpos20
  target_dimensions: 20
  target_unit: radian
  stored_qpos_convention: physical_side
  provide_initial_pose: true
  prediction_mode: velocity_increment
  canonical_side: right
  left_qpos_sign_flip_indices: [5, 9, 13, 17]
  include_imu: false

dataset:
  snapshot_id: frozen_snapshot_id
  metadata_sha256: required
  train_file_list_sha256: required
  normalization_sha256: required

evaluation:
  contract_version: wuji_tracking_eval_20260904
  primary_metric: val_normalized_angle
  direction: minimize
  required_metrics:
    - val_normalized_angle
    - val_mae
    - val_fk_mpjpe_mm
    - val_fingertip_mm
    - val_normalized_velocity
    - val_mae_thumb
    - val_mae_index
    - val_mae_middle
    - val_mae_ring
    - val_mae_pinky
    - val_user_loss
    - val_user_stage_loss
  decision_mode: manual_review
  guardrail_thresholds: null  # 自动判优前必须冻结具体阈值
  experimental_metrics: []

test_policy:
  accessible_during_search: false
  final_gate_only: true

visualization:
  contract_version: wuji_tracking_visual_20260904
  frozen_selection_manifest: required
```

这里的 `contract_version` 是冻结评测口径和 artifacts 的审计标识，不代表保留
错误 loader 或并行维护多套 Wuji 代码。运行时代码只允许一个正确的 Wuji contract。

## 8. EMG2Pose Adapter

首版只用少量脚本串起配置检查、训练、固定 Validation 评测和结果导出，复用原项目
入口，不要求为每一步建独立接口或类。结果优先从本地评测输出读取，W&B 可沿用但
不作为读取结果的唯一依赖。

后续若确有复用需要，再抽取确定性 Adapter。以下是职责参考，不是首版接口清单：

```text
prepare_campaign()
validate_proposal()
create_experiment_workspace()
resolve_config()
validate_resolved_config()
run_tests()
run_smoke()
submit_training()
poll_training()
select_checkpoint()
evaluate_validation()
export_predictions()
render_validation()
collect_result()
```

EMG2Pose Adapter 需要知道：

- `python -m emg2pose.train` 和 Pixi 环境；
- Hydra 配置位置和组合方式；
- DDP 中每卡 batch 与全局 batch 的关系；
- checkpoint 目录和 `val_normalized_angle:min` 规则；
- W&B summary 的读取方式；
- Wuji20 evaluator、FK 和可视化入口；
- metadata、normalization、handedness 和输出 contract；
- 哪些路径和配置在当前 Campaign 中不可变。

## 9. 第一版允许修改的范围

迁移阶段的模型与配置已验证；进入 Autoresearch 后，Agent 的实验权限不再局限于
配置白名单，可根据研究假设修改包括但不限于：

- 模型结构及 encoder、decoder、temporal module 的 Python 实现；
- 数据集输入配比、采样策略和 curriculum；
- 数据增强方式及其实现；
- loss 设计、权重及优化相关参数；
- learning rate、scheduler、weight decay、batch size / gradient accumulation；
- 实验所需的其他模型和训练配置。

每次实验记录主要假设、实际修改和运行命令，由 Agent 负责必要验证和启动，不为扩大
修改范围先建设参数适配器或通用执行框架。训练输入配比与固定评测划分分别记录；
更换任务定义或评测口径时须明确新的对比条件，不能直接混入原 baseline 排名。

## 10. 受保护文件、函数和配置字段（2026-09-08 已核对）

本节描述现有 Wuji 评测实现的保护边界。研究目的以用户确认的 goal.md 为准，
主评价配置从本实验输入快照读取；改变配置字段本身不会实现新的评价方法，若与
本节记载的实际 evaluator/checkpoint 选择冲突，应报告并先解决评测接入，不能绕过保护。
本节依据本机 `migration-work/emg2pose/` 当前实际调用链整理。它是 Agent 工作说明的
边界清单，尚不是已实现的自动权限检查；不新增 runner、不拆分训练代码或建立全量 hash 系统。
保护范围以禁止行为为准：文件移动、重命名、新增入口、子类覆盖、修改 import 或 Hydra
`_target_`，都不能用于绕过同一边界。以下可修改示例不是穷举允许清单。

### 10.1 固定主指标与数据边界

主指标为 `val_normalized_angle`，越小越好，由 `metrics.py` 中
`WujiNormalizedAngleMAE.__init__()` / `__call__()` 实现：

```text
在既定有效帧上，平均 abs(predicted_qpos - target_qpos) / (joint_upper - joint_lower)
```

这是关节角误差，计算本身不使用 FK；`AngleMAE` 输出的 `val_mae` 为未归一化的弧度误差。
FK、指尖和速度指标用于辅助比较。主指标公式、关节范围、标签语义、有效帧、时间对齐、
聚合权重及结果写出不可由实验 Agent 改变；模型预测本身是允许变化的实验输出。

禁止修改固定 Validation/Test 的成员、标签和评测样本范围，禁止其样本或派生数据进入
训练，包括复制改名、切片、伪标签、自监督训练，以及拟合训练归一化或增强统计量。
训练输入配比、采样和增强仅使用合法 Train 数据；须按实际源记录归属检查，不能只检查
文件路径是否包含 train。数据副本和既有 normalization JSON 不就地修改。
Validation 指标、可视化可用于实验分析、早停和模型选择；Test 不参与搜索，仅保留最终
受控评估用途。验证/测试推理不得更新模型参数或通过留出集拟合新的状态/统计量。
当前 tracking 允许使用既定起始时刻的一帧真实 qpos；后续真实姿态只供评分，不能用于
teacher forcing、重置预测或构造模型输入。

### 10.2 文件和公共依赖

路径相对于服务器项目 `/root/meta_ar/emg2pose`；本机同名文件位于 `migration-work/emg2pose/`。

| 保护对象 | 具体内容 |
|---|---|
| 固定数据与结果 | `/mnt/nfs/zhangyf/meta/` 的数据副本、`metadata.csv`、既定归一化 JSON；正式 baseline 及已有实验结果 |
| 指标实现 | `emg2pose/metrics.py`：保留当前角度、归一化角度、速度、FK、指尖及逐手指指标；新训练 loss 单独实现 |
| 评测分组 | `emg2pose/generalization_metrics.py`：`resolve_session_group_ids`、`GeneralizationLabelDataset`、`WeightedGroupLossTracker`，保护成员核对、组标签、加权计数和汇总 |
| 详细 Test 报告 | `emg2pose/test_analysis.py` 的元数据归属、窗口标记、重复计数排除、指标累计及用户等权汇总；`train.py` / `lightning.py` 中对应的 Test 接入点 |
| Wuji 语义与 FK | `emg2pose/wuji_contract.py`、`emg2pose/wuji_handedness.py`、`emg2pose/wuji_torch_kinematics.py`、`config/contracts/wuji_qpos20.yaml`、`assets/wuji/urdf/right.urdf` |
| 共享常量与左右手处理 | `emg2pose/constants.py` 中当前评测使用的采样率、关节数和手指索引；`emg2pose/handedness.py` 中 `normalize_side`、`mirror_emg` 及当前标签转换依赖 |
| 标准可视化 | `emg2pose/validation_visualization.py`、`emg2pose/wuji_skeleton_visualization.py` 的标准 GT/预测展示逻辑，保持已有可信观察口径 |

`networks.py` 的模型结构、`pose_modules.py` 的模型预测实现、训练采样和新增模型/增强/
损失模块可探索，但它们调用的公共评测接口仍受下表约束。

### 10.3 混合文件中的精确边界

使用类名/函数名定位，不固定行号；这里“评测分支”同时包括训练期间 Validation 和最终
独立 Validation/Test，不允许只保护训练结束后的评测。

| 文件与函数 | 受保护部分 | 可修改部分或实现方式 |
|---|---|---|
| `train.py`：`_active_generalization_config`、`make_data_module` | stage 与 Test gate、固定 val/test sessions、metadata 分组核对、`val_transforms` / `test_transforms` 构造；禁止借 `ood_validation` 切换到另一套评测数据 | 合法 Train 的输入配比、采样配置和训练增强接入 |
| `train.py`：`make_lightning_module` | `metrics_conf`、`provide_initial_pos` 和评测分组参数的真实传递 | 模型、优化器及独立训练 loss 的构造 |
| `train.py`：`train`、`load_trusted_module_from_checkpoint` | 禁止周期 Test；按 Validation 主指标取最佳 checkpoint、实际重载、`module.eval()`、`trainer.validate()`、评测失败处理、`val_metrics` / `required_metrics` 和 JSON 写出；不得用 last 或初始模型冒充最佳模型 | 实验启动、训练实现、日志位置和模型加载兼容性；兼容改动不能改换被评估权重或其输入语义 |
| `train.py`：`PeriodicTestCallback`、`namespace_periodic_test_metrics`、`update_weighted_metric_sums` | 搜索阶段不启用现存周期 Test 类，不通过新 callback 绕过；最终受控 Test 的指标累计和命名保留 | 新训练 callback 不得访问留出集更新模型或篡改评测结果 |
| `lightning.py`：`WindowedEmgDataModule.__init__`、`setup` | val/test 成员、窗口、padding、`jitter=False`、mask、canonicalization、组标签及 stage 分支；`_canonicalization_options` / `_imu_options` 在评测中的语义 | Train 分支和 `train_dataloader` 的采样、混合、训练窗口 |
| `lightning.py`：`val_dataloader`、`test_dataloader`、`_distributed_eval_sampler`、`_make_dataloader` | 评测样本覆盖、顺序、batch 划分、分布式 sampler 和 `drop_last=False`；不能丢弃尾 batch、重复加权简单样本或过滤困难样本 | workers、prefetch 等不改变评测样本与聚合结果的资源设置；训练 loader 可以另行实现 |
| `lightning.py`：`Emg2PoseModule.__init__`、`forward`、`_forward_metric_inputs`、`_metric_inputs`、`_step` | 固定 `metrics_list`，验证/测试所用真实 targets、mask、metric 输入选择、指标调用及 `self.log_dict(..., sync_dist=True)` 的累计语义；不能替换为伪造分数 | 模型构造和训练 loss；修改共享 `_step` 时，不能改变验证/测试的上述部分 |
| `lightning.py`：`validation_step`、`test_step`、`update_ik_failure_mask` | 真正执行固定评测；初始姿态无效时的排除规则，不得根据预测误差改变 mask | `training_step`、`configure_optimizers` 可探索；新训练逻辑不得回写评测状态 |
| `lightning.py`：`compute_loss_only`、`_is_group_validation`、`_update_validation_group_losses`、`on_validation_epoch_start` / `on_validation_epoch_end` | 组成员、计数、reset、分布式汇总及如实输出；`compute_loss_only` 也被验证分组调用，不能误当作纯训练函数 | 训练 loss 可以独立修改；共享 `loss_weights` 的可比性按第 10.5 节处理 |
| `data.py`：`Emg2PoseSessionData` 的 `__post_init__`、`__getitem__`、`slice`、`timestamps`、`no_ik_failure`、`_load_or_create_ik_mask_cache`、`_read_valid_mask_cache`；`canonicalize_window` | HDF5 只读及真实 EMG/标签/时间读取、mask 计算与缓存内容、physical-side → canonical-right；缓存目录可变但 mask 内容不可替换 | 需要不同训练输入时新增训练专用处理，保留评测读取路径和真实标签 |
| `data.py`：`WindowedEmgDataset.__post_init__`、`__len__`、`_get_block_len`、`session`、`blocks`、`precompute_windows`、`_get_window`、`__getitem__` | 用于 val/test 时的窗口枚举、切片、padding、有效帧、EMG/GT 转换及返回内容 | 训练窗口、jitter、采样可通过训练专用参数或类实现；不直接改变共享实现的评测行为 |
| `transforms.py`：`ExtractToTensor`、`PerChannelZScore`、`Compose` | 评测字段 `emg`、float32 转换、mean/std 来源、eps、计算公式和变换顺序；Train/Val 共用的类与实例化配置不能只按训练用途看待 | `RandomGaussianNoise`、`RandomChannelDropout` 和新增训练增强可改，但仅接入训练链 |
| `utils.py`：`load_splits`、`get_contiguous_ones`、`get_ik_failures_mask` | 固定评测 split 成员及 mask 语义；`load_splits.subsample` 同时作用于 Train/Val/Test，不能用于正式实验的训练配比控制 | `instantiate_optimizer_and_scheduler` 可改；Train 配比在 split 解析之后的训练专用路径实现 |
| `pose_modules.py`：`BasePoseModule.__init__`、`forward`、`forward_with_decoder_rate`、`_forward_unaligned`、`align_predictions`、`align_mask` | 预测/GT/mask 接口、唯一初始 GT 的提取位置、标签裁剪及时间重采样；GT 和 mask 必须来自固定数据。网络 `left_context` / `right_context` 会影响这里的评分区间 | encoder、decoder、`_predict_pose`、状态更新等模型实现可改；新架构须对齐同一评分区间，不得借更大 context 排除额外困难帧 |

### 10.4 共享 YAML 与命令行字段

以最终解析值检查，文件里的默认值、Hydra defaults、命令行覆盖和新入口均受同一规则约束。
不要求冻结整个 YAML；新模型可以使用不同 `_target_`，但不能替换固定评测或绕过隔离。

| 配置位置 | 当前受保护的值或行为 |
|---|---|
| `config/base.yaml` | 当前 `data_location` 与 `normalization_stats_path` 指向 NFS Wuji 副本；默认 `eval_test=true`，普通训练结束后执行 Test。Autoresearch 搜索显式覆盖 `eval_test=false`，`test_every_n_epochs=null`。输出目录须为本实验独立目录，不能覆盖 baseline/历史结果 |
| `config/data_split/full_split.yaml` | `_target_=emg2pose.utils.load_splits`、`metadata_file=${data_location}/metadata.csv`、`subsample=1`；不能用另一个 split 配置绕过。训练比例在合法 Train 内单独控制 |
| `config/datamodule/wuji_qpos20.yaml` | `val_test_window_length=11790`、评测 padding `(0,0)`、实际 `eval_skip_ik_failures=true`、`canonical_side=right`、`target_kind=wuji_qpos20`、`qpos_convention=physical_side`、`include_imu=false`；验证 jitter 为 false |
| `config/transforms/fixed_channel_norm_noise_dropout.yaml` | `transforms.val` 及 `transforms.test`、它们引用的 `to_tensor` / `fixed_channel_norm` 的 `_target_`、`field=emg`、`stats_path=${normalization_stats_path}`、`eps=1e-6` 和顺序。`transforms.train` 及仅被它引用的增强可改 |
| `config/experiment/wuji_qpos20_tracking.yaml` | `provide_initial_pos=true`、`wuji_joint_lower/upper`、当前 `metrics` 的类与参数（包括 FK `downsampling=40`、`reference_length_m=0.1`）、`monitor_metric=val_normalized_angle`、`monitor_mode=min` |
| 同上：callbacks 与分组 | ModelCheckpoint 与早停选择指标均为 `val_normalized_angle/min`，最佳模型来自完整 Validation；`generalization_metrics.enabled=true`、固定 metadata 和 `val_groups=[user,user_stage]`，最终 Test 组保持 `[stage,user,user_stage]`。不得追加 callback 覆盖这些指标 |
| `config/pose_module/*`、`config/network/*` | 网络内部结构可改，输入仍为既定 8 通道 EMG、输出仍为同序同单位 Wuji20，GT 初始姿态及上述评测对齐规则不变；输出维度和 joint limits 的重复配置须一致 |
| `trainer` 的评测限制与资源共享 | 正式比较使用完整 Validation（`limit_val_batches=1.0`），不以 `fast_dev_run` 或短评测结果排名；搜索不启用 Test。baseline 使用双卡、每卡评测 batch 256；共享 `batch_size` 和 `devices` 会改变验证 batch/分布式划分，不能当作纯训练参数无条件改动 |

模型规模、学习率、scheduler、weight decay、训练采样与 loss 权重仍可探索。
训练预算、检查频率和资源设置如有变化须记录可比条件，不通过本表把它们变成一个固定
参数 runner。训练专用窗口或 mask 应分别设置 `window_length` / `train_skip_ik_failures`，
并保持评测对应项不变；当前 `padding`、`batch_size` 等仍为共享参数，需要不同训练设置时，
先做最小的训练/评测参数分离。新架构如需不同上下文，必须保持相同目标帧和初始 GT 时刻，
不能直接依赖当前随网络 context 改变的裁剪结果进行同口径排名。

### 10.5 两个共享依赖的比较限制与落实方式

`val_loss`、`val_user_loss`、`val_user_stage_loss` 当前由 `loss_weights` 合成。
更改训练 loss 或权重后，它们可能随定义变化，即使计算程序未修改也不是固定评分，不能
把它们直接与旧 baseline 数字横比或据此自动判优。保留其真实日志并标明定义；主排名仍
使用固定 `val_normalized_angle`，辅助查看定义未变的 FK、指尖和速度指标。
如后续需要不随 loss 改变的分组主指标，再单独明确并实现该评测补充，不让实验 Agent
自行改变评判标准。

模型结构也会通过 context 改变评测裁剪范围，因此 `pose_modules.py` 和 `networks.py`
不是整文件无条件可改。共享评测接口受保护，模型预测实现可探索；必要时仅拆出具体
共享接口，不为整理边界立即重构全部模块。

实施时的最小检查是：核对实际数据来源与 Train 归属、受保护文件/函数及导入引用的
修改、最终评测配置，并确认主指标来自真实完整评测。失败/缺失结果如实记录，不伪造
成功或分数。Agent 工作说明已引用此清单；受保护评测代码与数据的自动审计、物理权限隔离尚未实现。
loop 仅检查本机控制文件是否被角色改动及交接格式，实际实验合规性由 verifier 核验。

## 11. ExperimentSpec、结果和分析格式

首版每个实验一个目录，保存简短假设说明、实际 resolved config、源 commit/diff、
数据 manifest 引用、日志、checkpoint、结果和退出状态。`result.json` 至少包含
实验标识、成功/失败与失败阶段、代码/数据/配置标识、checkpoint 路径、全部 required
metrics 及 artifact 路径。失败时明确记录错误，不伪造指标或 checkpoint。
人工分析用简短 Markdown 即可，不要求 batch plan、独立 ledger 服务或 schema 框架。
以下 JSON 是后续结构扩展参考；示例中的占位值不用于真实运行。

### 11.1 Main Agent 输出的 ExperimentSpec

```json
{
  "experiment_id": "E001",
  "batch_id": "B001",
  "campaign_id": "wuji_qpos20_tracking",
  "parent_experiment_id": "frozen_baseline",
  "hypothesis": "增加时序容量可以改善快速动作跟踪",
  "expected_mechanism": "更大的 recurrent state 表达更长时依赖",
  "changed_variables": ["decoder.hidden_size"],
  "controlled_variables": ["dataset", "training_budget", "augmentation"],
  "success_criteria": "Validation 主指标改善且 hard metrics 无关键退化",
  "budget": {}
}
```

### 11.2 训练与评测程序输出的 result.json

```json
{
  "experiment_id": "E001",
  "status": "completed",
  "code_commit": "...",
  "source_diff_sha256": "...",
  "dataset_snapshot_id": "...",
  "metadata_sha256": "...",
  "normalization_sha256": "...",
  "resolved_config_sha256": "...",
  "best_checkpoint": "...",
  "best_checkpoint_sha256": "...",
  "primary_metric": {
    "name": "val_normalized_angle",
    "value": 0.085,
    "direction": "minimize"
  },
  "required_metrics": {},
  "experimental_metrics": {},
  "runtime": {},
  "artifacts": {
    "train_log": "...",
    "predictions_manifest": "...",
    "visualization_manifest": "..."
  }
}
```

### 11.3 Result Analyst 输出

```json
{
  "experiment_id": "E001",
  "verdict": "improved|pareto_keep|diagnostic_keep|regressed|inconclusive|invalid",
  "mechanism_supported": true,
  "generalization_effect": "...",
  "possible_confounds": [],
  "reusable_insights": [],
  "suggested_followups": []
}
```

## 12. 多目标决策与 Pareto Frontier

第一版以 `val_normalized_angle` 作为排序主指标，保留全部 required metrics，由用户
与当前助手一起分析 FK、fingertip、velocity 和 user/user-stage 泛化的变化。
暂不实现 Pareto frontier 或自动 keep/discard；具体退化阈值不阻塞迁移和 baseline，
但必须在启用自动判优前冻结。

后续可采用的分析状态：

- `improved`：主指标改善，关键指标无不可接受退化；
- `pareto_keep`：改善了重要维度，但存在明确权衡；
- `diagnostic_keep`：性能未提升，但产生了可信新知识；
- `regressed`：无收益且没有新知识；
- `inconclusive`：噪声、预算或重复性不足；
- `invalid`：违反 Contract、数据或评测不可比较。

多个并行实验都成功时，不直接盲目合并。Main Agent 应提出新的 combination experiment，并重新完成完整评测。

## 13. Worktree、分支和 GPU 调度

迁移阶段先建立独立 Git 项目并记录源 commit，无需实现 worktree 管理器。
开始实验后，每个实验使用独立 branch/worktree，但不要求每个实验启动独立 Agent：

```text
.worktrees/autoresearch/<campaign>/<batch>-<experiment>
```

首版串行运行实验，显式指定可用 GPU，并记录 GPU 数量、全局 batch 和训练预算。
串行不等于必须单卡；沿用已验证配置，保持对照实验预算可比，不实现 GPU lease 或队列。

2026-09-09 用户明确的项目级资源约束：`task.yaml` 中统一设置
`allowed_gpu_ids: [4, 5, 6, 7]`，物理 GPU 0–3 预留，不得用于本项目 GPU 工作。
该约束适用于 scientist、verifier、手工启动的项目训练/测试/评测，以及 GPU 可视化，
不只约束某个角色的训练命令。`AGENTS.md` 规定共同规则，角色提示词仅引用这份配置。
从允许范围内选择空闲卡；不足时不能转用预留卡，也不停止其他任务。

例如使用物理 GPU 4、5 时，实际训练进程设置 `CUDA_VISIBLE_DEVICES=4,5`，
Lightning 的 `trainer.devices=2` 表示两个可见设备；进程内的 `cuda:0/1` 对应物理 4/5，
不能只根据逻辑编号判断违规。MuJoCo/EGL 的设备选择也必须落在允许的物理 GPU 上，
不能直接沿用历史启动脚本中的设备 0。verifier 核对实际命令、可见设备与物理映射。
这是共享配置和项目规则，尚未实施操作系统级 GPU 隔离；独立手工命令也必须显式落实。
既有 baseline 和历史实验的 GPU 使用记录保留原样，不作追溯性改写。
后续并行化时，同一 batch 从同一 baseline commit 开始，再引入防重叠分配机制。

Experiment Worker 不拥有 merge/push 权限。实验完成后 worktree 不自动删除，等待 Main Agent 与用户确认保留、归档或清理。

历史记录中远端 `AGENTS.md` 要求每次 Git 写操作单独获批；迁移时需读取当前规则。
无人值守实验的 Git 授权设计延后到接入自动 Worker 时处理，以下为预期边界而非已获授权：

允许：

- 从指定 baseline 创建 `autoresearch/*` branch；
- 在指定 Autoresearch worktree 根目录创建 worktree；
- 提交实验分支内部的受限修改。

禁止：

- 修改或 merge 到 main；
- push；
- 删除 branch/worktree；
- 改写历史；
- 修改保护文件和历史实验 artifacts。

## 14. 可视化接口与未来 Visual Judge

第一版复用现有 renderer，导出少量固定 Validation 片段。不为精简而重写骨架工具，
不同时建设多套渲染路径。已按用户给定视频确定使用 MuJoCo 3D 骨架效果，详见第 21.14 节；
所需骨架 renderer 和右手资源已补迁移，周期回调已接入本地输出。
smoke 只需一个片段，后续实验沿用固定片段配置。保留以下简单记录：

- 固定样本；
- 固定时间段；
- 固定帧率、相机、颜色和 renderer；
- GT 和 prediction 一一对应；
- 保存 prediction NPZ；
- 记录 user、action、side 和 generalization；
- 记录 checkpoint、dataset 和 renderer hash。

`result.json` 预留：

```json
{
  "visual_review_status": "not_run",
  "visual_artifacts": []
}
```

后续 Visual Judge 使用匿名 A/B 视频和随机左右顺序，输出：

- temporal alignment；
- pose accuracy；
- fingertip alignment；
- motion smoothness；
- anatomical plausibility；
- long-horizon drift；
- 具体 failure intervals；
- preference 和 confidence。

Visual Judge 初期只作为诊断证据，不直接替代 hard metrics。需要先用人工标注的固定校准集评估一致性。

## 15. 新指标研究与 Evaluation Contract 演进

本节全部属于后续研究。当前只保存固定评测使用的 prediction artifacts 及其范围，
不建设完整 prediction bank、候选指标注册表或校准平台。

指标分三层：

1. `hard_metrics`：现有指标，定义和实现不可修改；
2. `candidate_diagnostic_metrics`：Agent 可以追加，用于分析和产生新 hypothesis；
3. `promoted_metrics`：经过验证后，在新的 Evaluation Contract version 中进入正式决策。

未来流程：

```text
Visual/Result Analyst 发现现有指标无法解释的失败
→ Main Agent 提出 new_metric proposal
→ Metric Worker 实现候选指标
→ 在冻结的历史 prediction bank 上离线回算
→ 检查稳定性、冗余性、可操纵性和视觉/人工相关性
→ Metric Verifier/人工审核
→ 进入 candidate registry
→ 新建 Evaluation Contract version
```

候选指标不能在同一个 Campaign 中改写原有 hard metrics，也不能通过删除旧指标让模型“获胜”。

后续需要离线回算新指标时，再扩展 prediction 保存范围并建立 prediction bank，
不可将少量片段上的诊断结果当成完整 Validation 指标。

## 16. 当前远端工作区事实

以下为截至 2026-09-04 的历史检查结果，另附 2026-09-07 用户确认的 split 修复更新。
旧 commit、测试数量和数据状态不代表当前远端状态，迁移前需核实相关事实：

- 目标服务器为 `47.93.213.3`，主仓库为 `/root/meta/emg2pose`；
- Wuji retarget、数据转换、训练、评测和可视化代码已经整合到 `main`；
- 本地与 GitHub `main` 均指向 `a2003d1`，旧 Wuji feature 分支已删除；
- 当前运行时代码只保留 `config/contracts/wuji_qpos20.yaml` 这一套正确 contract；
- Wuji HDF5 保持 physical-side 存储，所有模型数据入口统一 canonicalize 到右手；
- Train、Validation、Test、离线分析和可视化都会传递相同的 Wuji target 语义；
- 主分支完整测试为 412 passed、1 skipped；regression/tracking 单 batch GPU
  训练、左右手 checkpoint 推理、可视化、retarget 和单记录训练 HDF5 转换均已通过；
- 参考 tracking run `xsyspyov` 使用修正后的 handedness 口径；
- `/root/meta/emg2pose_weili_new/metadata.csv` 当前 SHA-256 为 `798783f6...`，
  `/root/meta/emg2pose_weili_new_wuji/metadata.csv` 为 `459b8ab1...`；
- 当前源 inventory 已包含部分尚未生成 qpos artifact 的新增记录，全量 Wuji batch
  conversion 会被 hash/存在性 gate 拒绝；正式 Campaign 前必须先冻结并补齐一致的
  数据 snapshot，而不能直接使用变化中的目录；
- 2026-09-07 更新：用户确认原项目 split 泄漏已修复；迁移时需选择并记录通过验证的
  稳定 `main` 源 commit；
- 两个旧 worktree 目录仍以 detached HEAD 保留历史日志、checkpoint 和环境，但不再
  作为代码维护分支。

## 17. 当前最小实施顺序

1. 核实远端规则、稳定 `main` 源 commit 和已有数据审计结果，列出必要文件与依赖；
2. 在 `/root/meta_ar/emg2pose` 建立独立项目，按清单复制必要的完整代码文件、
   一个 baseline 配置、环境、相关现有测试及 FK/renderer 资源；
3. 等现有训练结束后，直接从原项目数据目录选取少量固定 Train/Validation 样本，覆盖左右手，暂不复制数据；
4. 完成第 21.7 节的四项小规模检查，输出一次 smoke 结果目录；
5. 验证通过后停止追加迁移验证，按需安排完整数据迁移，明确本轮数据、split、
   normalization 和训练配置，运行一次正式 baseline；
6. baseline 完成后接入串行实验，按实验目录记录结果并人工分析；
7. 自动 Worker、自动判优和并行调度各自在需要时补齐对应边界与验证。

当前不建设数据转换、数据库、通用 Adapter、调度服务或完整恢复状态机。
历史 logs/checkpoints/videos 保持只读并排除出实验源码提交。

禁止对当前工作区执行 `git reset --hard`、`git clean -fd` 或大范围删除。

## 18. 分阶段路线

### V0a：独立项目与最小验证（当前交付）

- 一个独立可运行的 Wuji20 tracking 项目；
- 一份 baseline 配置和简短的配置检查、训练、评测、导出命令；
- 少量固定 Train/Validation 样本；
- 一次数据/模块检查、必要的相关现有测试和短训练闭环的验证记录，不依赖旧 checkpoint；
- 一个包含日志、checkpoint、结果和可视化片段的 smoke 目录。

### V0b：冻结数据与正式 baseline

- 复制完整的已处理数据，冻结 snapshot 和评测口径；
- 运行一次正式 baseline，保存全部 required metrics 和必要 artifacts；
- 从随机初始化开始，使用新项目自身训练生成的 checkpoint 作为后续实验参照；
- 不要求多 seed、短预算排名研究或自动判优阈值作为本阶段前置条件。

### V1：Agent 串行实验

- Agent 提出假设、修改实现、准备命令、启动训练并分析结果；
- 每实验独立 branch/worktree，支持模型结构、数据输入配比、增强方式及其他参数修改；
- 显式指定 GPU，保持可比训练预算，逐个运行；
- 每实验目录保存假设、配置、代码/数据标识、日志、checkpoint、结果和退出状态；
- 失败时手工重试或使用既有 checkpoint 续跑，保留失败记录；
- 保留全部指标并人工分析，Test 不参与搜索。

### V1 下一步：研究流程与 coordinator（已确认，待实施）

- 增加问题诊断、竞争解释、候选路线生成与筛选，避免直接从可修改参数出发选题；
- 增加 coordinator，统筹研究方向、诊断与实验任务，以及跨实验的证据综合；
- 记录方向的未决问题、继续/暂缓/结束理由和下一实验的选择依据，详见第 20.1～20.7 节；
- 沿用串行执行与现有评测边界；完整树服务、并行调度和自动判优不作为本次前置要求。

自动判优前仍需明确 guardrail 阈值和决策规则；需要并行时再实现 Scheduler、GPU lease
等能力。当前已有的进程识别、防重复启动和恢复逻辑继续作为执行基础。

### V2：按需增强实验管理

- 模型代码修改已在 V1 开放，不再作为本阶段新增门槛；
- protected-path 和 diff validation；
- Hypothesis Tree；
- Pareto frontier；
- combination experiments。

### V3：视觉评价

- 冻结 Validation visualization set；
- Blind Visual Judge；
- 结构化视觉 rubric；
- 与人工评价校准；
- 视觉反馈进入 Main Agent，但暂不作为唯一 promotion gate。

### V4：指标研究

- Metric Researcher；
- prediction bank 离线回算；
- candidate metric registry；
- metric validation；
- 版本化 Evaluation Contract；
- 后续可研究自动审批，但第一版保留人工 gate。

## 19. 决策时点与尚未决定的问题

已确定：首版串行、Agent 实现并启动实验、目录式记录及最小循环控制；迁移先复制必要
完整文件再按需裁剪。以下问题不再一起阻塞当前迁移：

1. 迁移前核实：精确源 commit、必要文件、现有 renderer 依赖、数据目录和源环境；
2. 正式 baseline 前确定：完整 snapshot、实际 GPU/全局 batch/训练预算和固定评测配置；
3. 自动判优前确定：各 guardrail 退化阈值及决策规则；
4. 无人值守前确定：Agent 实验边界、运行授权、失败恢复和防重复启动行为；
5. 并行化前确定：资源分配策略和最大并发；
6. 最终 Test gate 前确定：触发条件和执行权限；
7. 后续研究再讨论：pilot 排名、多 seed、持久 Goal、Visual Judge 校准和候选指标升级。

## 20. 当前推荐的下一步

数据、模型代码、评测代码和正式 baseline 已准备好，并完成主要运行链路验证。
迁移测试产物已清理；正式 baseline 和后续 autoresearch 实验产物分别保留。

| 环节 | 当前材料与入口 |
|---|---|
| 数据 | `/mnt/nfs/zhangyf/meta/emg2pose_weili_new_wuji2/`，来源 `/root/meta/emg2pose_weili_new_wuji2`；autoresearch 以 `task.yaml` 中的数据路径和 `emg_statistics.json` 覆盖训练配置 |
| 模型 | `emg2pose/networks.py`、`emg2pose/pose_modules.py`，由现有 Wuji tracking 配置构建 |
| 训练与评测 | `emg2pose/train.py`、`emg2pose/lightning.py`、`emg2pose/metrics.py`；Validation 选最佳模型，普通训练默认 Test，搜索显式关闭 Test |
| 历史 baseline | `logs/baseline_wuji_tracking_20260908_103143/`，使用旧 Wuji 数据；数值见第 21.13 节，不能与新增数据和 Hand 2 重定向标签的新实验直接比较 |

2026-09-13 已将新数据集复制至上述 NFS 路径，原 NFS 数据目录改名为
`/mnt/nfs/zhangyf/meta/emg2pose_weili_new_wuji_old/`；`task.yaml` 已切换数据与归一化路径。

数据通过固定路径接入，代码、独立 Pixi 环境和 baseline 位于服务器项目
`/root/meta_ar/emg2pose`。本机 `~/autoresearch` 保存方案与代码副本。
本机 `loop.py`、任务配置、scientist/verifier 提示词与文件记忆已实现，使用说明见第 21.17 节。
曾通过模拟交接和服务器只读前置检查，旧版五次真实实验批次已经结束。
2026-09-13 后端改造通过本地模拟测试，未启动新训练；实际历史结果以本机
`state.json` 和各实验记录为准。新的 `start` 仅负责一次实验。

### 20.1 下一步改造目标与依据（2026-09-09 已确认，待实施）

本轮讨论已确认两项修改方向：

1. 将 autoresearch 的流程进一步转向研究和分析：从目标、实际问题与证据出发产生路线，
   通过实验和诊断逐步更新认识，再决定后续优化；不仅记录每次改动是否提高主指标。
2. 增加 coordinator，持续统筹研究问题、路线、任务和跨实验结论。按 2026-09-13
   确认的调整，研究目标由 Main Agent 启动后与用户讨论形成并记录，不再把
   `val_normalized_angle` 固定为所有研究任务的总目标；可拆分出消融、诊断、机制探索
   和必要的重复验证任务，用这些任务获得的认识指导后续研究。

问题依据来自旧批次 `exp_20260908_212217` 的归档检查：第一轮同时将 FK 和 fingertip
损失权重从 0.5 降为 0.1，主指标比 baseline 变差约 2.53%。verifier 建议保留 baseline
权重，也提出可温和降低单项权重以区分作用。第二轮 scientist 明确引用第一轮结果，
保留 baseline 损失，转而将 AdamW 学习率减半；聊天、实验说明和运行配置一致。
但记录没有比较继续 loss 研究与切换学习率的价值，也没有持续管理尚未区分的解释。
证据位于 `~/ar_history/exp_20260908_212217/memory.md`、第一轮 `verifier.json` 和
第二轮 `scientist.log`。这支持“经验影响了下一轮”，不支持“整个 loss 方向已经被证伪”，
也不能把影响单独归因于后续建议而排除前面的实验事实。

本节是下一步实施依据，不代表新角色或新流程已经生效。现有实现与使用方式仍见
第 21.17～21.18 节；实施前再明确具体接口和状态迁移方式。

#### 启动时讨论并记录研究目标（2026-09-13 已确认，待实施）

- Main Agent 即计划中的 coordinator，作为用户讨论任务与后续研究统筹的入口。
- 新任务启动后，先与用户讨论要做什么、任务范围和已知要求；整理讨论结果，
  经用户确认后保存为独立的研究目标记录。建议文件为任务所属目录的 `goal.md`。
- 后续角色读取该目标开展研究，不能把旧任务的指标或任务名称当作新任务目标。
  具体实验假设与实施手段另行记录，不替代用户确认的总目标。
- `task.yaml` 中的服务器、环境、资源等执行配置与研究目标分开；指标配置如何关联
  具体任务在后续设计中确定，本条不直接更改当前有效的评测规则。
- 恢复已有任务时读取已确认目标并继续；用户改变目标时重新讨论并记录变更，
  保留旧记录及其与历史实验的对应关系。

用户进一步明确：目标与本次任务不可修改的范围必须写入框架约定的正式位置，
后续角色必须实际读取这些记录；不得只记在聊天、临时笔记或 Agent 自选文件中。
日常任务定义不修改框架自身提示词。具体字段与写入接口仍待设计，实施验收必须覆盖：

- 明确目标、任务配置和任务级约束各自的权威文件及字段，区分通用规则与任务约束。
- 将用户确认的内容与实际保存内容对应核对，输出文件路径和变更摘要。
- 启动或恢复时读取同一份生效任务定义；缺失、写入失败或存在冲突时不得默默沿用旧目标。
- 通过写入与读取链路测试证明 Scientist、Verifier 收到确认后的目标和约束；
  在其他文件记录一份总结不算完成正式写入。

#### Codex 会话直接担任 Main Agent（2026-09-13 已确认，待实施）

- 用户以 `~/autoresearch` 为工作目录启动交互式 Codex；该 session 就是 Main Agent，
  用户直接与它讨论、查看进展和调整任务。首版不另建聊天界面或隐藏的研究主控。
- 项目入口说明定义 Main Agent 的职责、必须读取的目标和状态；配套框架工具提供
  任务定义写入、提交、状态查询和核验结果读取。具体采用 CLI 或 MCP 接口在实施设计中确定。
- Scientist 与 Verifier 由框架启动为职责明确的独立执行会话。它们读取本次任务定义和
  自己的角色要求，不能因继承根目录说明而误当成 Main Agent；角色入口隔离须验证。
- `loop.py` 已改为一次性的单实验状态机：Main Agent 每次需要实验时启动脚本，
  脚本调用一次 Scientist、等待实验结束、调用 Verifier、保存报告和允许写入的结论后退出。
  跨实验的持续运行与下一任务选择由交互式 Main Agent 负责；主控入口及任务交接已接入。
  脚本内仍有本次实验的阶段推进和状态轮询，不再包含跨实验自动循环。
- Main Agent 会话与已提交的后台任务有独立生命周期。会话停止不等于训练停止；
  主控持续与等待方式按下文执行，后台执行与核验的推进边界及恢复细节待确定。
  不承诺只关闭并重新打开聊天就会自动恢复全部调度，也不因恢复会话重复提交已有任务。
- 这一决定确定主控入口和角色关系；不代表已经批准移植 Danus 的全部服务、
  长期并行 worker 或原生探索子代理。训练并发仍沿用现有串行计划。

#### Main Agent 操作入口的职责（2026-09-13 已确认，待实施）

- 目标保存：启动时与用户多轮讨论后，保存确认的整体研究目的、范围和约束。
  总体方向不等于预先确定全部方法；恢复同一任务时读取已有目标。
- 任务提交：Main Agent 确定一次具体研究工作的目的、假设、大致方案和约束后，
  通过框架交给 Scientist 并触发执行。它不只是保存计划；训练任务由 Scientist
  细化实现、检查并启动训练，分析任务则执行对应分析。
- 状态查询与结果读取：Main Agent 查询实际执行阶段、错误和完成情况，读取
  Verifier 的核验报告、证据与结论，结合历史结果作跨实验综合并选择下一步。
- Verifier 先核验真实执行与合规性，再分析本次结果的支持范围和未决问题。
  验收通过不要求指标改善；可信的负结果也可通过核验并进入研究记忆。
- 暂停与恢复：提供暂停后续推进和读取持久化状态恢复的入口。暂停时如何处理
  已经运行的训练属于独立执行策略，尚待明确，不能默认等同于杀掉训练。

#### 持续工作与等待（2026-09-13 已确认，待实施）

- 采用 Codex 原生持续目标（`/goal`）维持主控跨轮次工作，采用可被用户消息打断的
  `clock.sleep` 等待；持续目标与定时等待是两项不同能力。
- `goal.md` 是研究目的、范围与要求的持久化记录；Codex Goal 是执行连续性机制，
  不能代替正式任务文件，也不能把一次实验结束自动等同于整个研究目标完成。
- 在用户确认研究目标并要求开始后，主控进入持续工作循环。训练期间存在明确且
  有价值的问题时，可以分析已有证据、查阅资料、准备候选方案；依赖当前实验结论的
  决策等待核验结果，不修改已提交实验的代码或配置。
- 暂无有价值的独立工作时，先检查任务状态，再调用等待工具；等待结束后重新读取
  实际状态。收到用户消息时可提前结束等待并处理消息。首版以定期查询获得实验状态，
  不假设普通日志或结果文件的变化会自动唤醒主控。
- 等待期间不以反复生成计划或无变化的状态总结维持活动；检查频率须适合任务时长，
  具体间隔在实现时设置为可配置值。等待返回不代表训练完成，须核对实际执行记录。
- 能力检查属于启动准备：2026-09-13 本机 `codex-cli 0.154.0` 的 `goals`、
  `sleep_tool` 均显示启用，当前会话也提供 `clock.sleep`。实施时仍检查实际主控环境，
  不照搬其他项目已过时的配置，也不将当前会话的工具可见性视为所有环境的保证。
- 主控依赖其 Codex 运行环境存活；进程退出或机器关机后，不承诺持续思考或定时唤醒。
  恢复时重读目标、研究状态和在途任务，再继续检查与决策，避免重复提交。

### 20.2 路线生成：先形成问题认识，再决定实验

coordinator 的职责应覆盖初期路线生成和后续重新选题，不只管理已有实验列表：

1. 明确总目标、辅助观察、固定评测边界、资源预算，以及哪些现象不能算有效进步。
2. 阅读 baseline、实际代码、训练记录和合法 Validation 证据，识别重要失败模式或
   矛盾。区分已观察到的现象、可能的原因与对目标的后果；证据不足时可先安排诊断。
3. 对重要问题保留竞争解释，标明各自依据与未知，避免把第一个合理解释直接当作事实。
4. 结合已有经验和有针对性的文献/方法调查，生成少量在机制或假设上不同的候选路线。
   说明外部方法的成立条件和在当前代码中的实现位置，不以名称相似代替机制分析。
5. 比较候选的目标收益、能减少的不确定性、可证伪性、成本与风险，选择下一任务，
   记录为什么现在选择它、为什么没有选择其他主要候选。
6. 在执行前说明：实验成功、失败或结果模糊时，各能支持或排除什么，不能说明什么，
   以及可能如何改变后续路线。新证据出现后允许重新审视原来的瓶颈判断。

“调整 loss / 学习率 / 模型大小”可以是具体操作，但需要关联研究问题和假设。
有依据的参数实验同样有价值，不照搬参考项目对纯参数调整的排斥；也不强制每轮
完成固定数量的文献阅读、候选生成或完整训练。初期诊断和后续分析都服务于实际决策。

### 20.3 角色职责与计划中的研究闭环

| 角色 | 下一步职责 |
|---|---|
| coordinator / Main Agent | 启动时与用户讨论并记录研究目标；组织问题和竞争解释，生成/筛选路线，选择任务与研究深度，综合已核验证据，维护方向状态和决策理由 |
| scientist | 在所选研究问题和任务范围内细化实验设计、实施、验证和启动；保留实现判断空间，可报告新发现、设计限制及路线建议 |
| verifier | 独立核验实际代码、数据、执行和评测，检查结论是否受到证据支持，说明解释边界与未决问题；不把推测升级为已验证机制 |
| loop / 执行工具 | 接受 Main Agent 的任务，调用 Scientist/Verifier、持久化记录、等待执行、检查交接与写入条件、控制预算和恢复；核验后返回结果，由 Main Agent 决定下一研究任务 |

计划中的流程：

```text
Main Agent 与用户讨论新任务，确认并保存研究目标（恢复任务时读取已有目标）
→ coordinator 读取目标、已核验证据和研究状态
→ 分析问题、生成或更新路线，选择下一项诊断/实验并记录依据
→ scientist 细化设计、执行必要分析或实现并提交训练任务
→ loop 等待已提交任务完成
→ verifier 核验结果、解释范围和证据缺口
→ 保存核验报告与允许进入共享记忆的结论
→ coordinator 综合新证据，更新问题认识与路线，再决定下一任务
```

诊断任务不一定需要启动训练；其产物与结论也必须可追溯，不能伪装成完整训练的性能证据。
训练流程继续使用现有执行基础。coordinator 就是用户正在交互的 Codex 主会话，
通过持久化研究状态实现跨会话恢复；持续统筹需要主会话运行，不能仅凭状态文件存在
宣称主控仍在工作。首步保持串行，不要求并行 Agent 编排。

### 20.4 研究状态、事实记忆与路线决策

保留现有实验产物和独立核验链路，在逻辑上区分三类记录；具体文件名和 schema 待实施时确定：

| 记录 | 应保留的内容与用途 |
|---|---|
| 实验事实与核验结论 | 实际改动、命令、代码版本、数据/配置、结果、证据路径、合规性及结论适用范围；沿用当前原始产物与 verifier 核验机制 |
| 研究方向状态 | 稳定方向标识、研究问题、关联实验、已知事实、竞争解释、未决问题、候选后续、资源考虑，以及继续/暂缓/结束等状态 |
| 路线决策 | 选择的方向和任务、要减少的不确定性、依据的实验/证据、主要替代方案及未选原因、预计成本和后续判断条件 |

事实与策略分开管理：coordinator 可以更新研究策略，但不能因此改写既有实验事实，
或把自己的解释作为已验证结论。scientist 读取路线和记忆、提交建议；共享研究状态的
统筹由 coordinator 负责。现有 `memory.md` 中的实验结论继续由 verifier 编写、loop
在满足条件后写入；新增策略记录的写入接口需要在实施时明确。

每个实验应能追溯到所属研究问题和选题决策，每次跨实验综合应能追溯到具体证据。
保留失败、不确定和负结果；执行失败不等于研究假设被否定。路线状态允许随新证据
更新，但保留先前判断及修订原因，避免未决问题在连续摘要中被误写成已解决。

### 20.5 深入程度、切换方向与结论边界

- coordinator 不必把每个问题研究穷尽。比较预期收益、能减少的不确定性和实验成本，
  决定深入程度；暂缓时保留未决问题、理由，以及值得重新考虑的证据或资源条件。
- 区分具体配置未改善、某个机制缺少支持、研究方向被证据否定、因预算暂缓和其他
  路线优先级更高。单个组合失败不能自动扩展为整个方向无效。
- “加强理解”需要可检查的证据。一次运行的分数差异只说明该条件下的表现差异；
  机制解释可能还需要消融、诊断或重复验证，合理猜测不能直接写成已验证机制。
- 不用“每方向至少跑固定轮数”替代研究判断。后续任务应有明确的证据问题，说明
  它如何改变结论或决策；已有证据足以决定下一步时，不为补齐形式继续消耗算力。
- 固定主指标、数据隔离和第 10 节评测边界继续适用。诊断只能补充证据，不能通过
  改变 Validation/Test、主指标、有效帧或评测范围来支持优化；Test 不参与路线生成。

例如 loss 方向可研究“几何辅助监督如何影响角度与空间精度”。在上述第一轮后，仍需
区分 FK 与 fingertip 的作用、降幅及交互等解释。单项调整、温和降权或必要的重复验证
都是可比较的候选，不是必须全部执行的清单。如果优先测试学习率，应记录 loss 方向
尚未解决、此次暂缓的原因和后续重访条件，而不是隐含地把它当成已证伪方向。

### 20.6 参考来源与适配范围

以下是借鉴来源和本项目的适配，不是三个系统共同采用的统一规则，也不是其实际运行
必然产生高质量研究的保证：

- **Arbor**：参考 [Coordinator 提示词](https://github.com/RUC-NLPIR/Arbor/blob/main/src/coordinator/prompts.py)
  的方向管理、经验汇总和剪枝判断，以及 [idea drafting](https://github.com/RUC-NLPIR/Arbor/blob/main/src/skills/idea_drafting.md)
  的证据驱动瓶颈分析与差异化候选生成。借鉴方向与具体实验的层级，不照搬偏论文创新
  的选题门槛、自动合并或其 Test 使用方式。
- **DeepScientist**：参考 [idea thinking flow](https://github.com/ResearAI/DeepScientist/blob/main/src/skills/idea/references/idea-thinking-flow.md)
  对现象、机制和竞争解释的区分；参考 [analysis-campaign](https://github.com/ResearAI/DeepScientist/blob/main/src/skills/analysis-campaign/SKILL.md)
  的有边界补充分析与证据收益/成本判断，以及 [decision](https://github.com/ResearAI/DeepScientist/blob/main/src/skills/decision/SKILL.md)
  的显式路线选择和替代方案说明。“不必穷尽每个问题”的主要依据来自这些规则。
- **Danus**：参考 [main-agent contract](https://github.com/frenzymath/Danus/blob/main/agents/contracts/main_agent.md)
  的统筹与任务分解，以及 [elaboration](https://github.com/frenzymath/Danus/blob/main/.claude/skills/elaboration/SKILL.md)
  对已知、未决和缺失关键环节的综合。借鉴事实与策略分离；数学证明的正确性和停止
  标准不直接套用于有随机性、预算限制的训练实验。

第 20.5 节是结合上述方法与本项目实验特征形成的设计约定；消融、诊断、重复验证的
具体选择，以及预算内暂缓并保留问题的做法，属于本项目适配。

### 20.7 实施边界与待细化事项

下一步按最小实现推进：先明确研究记录和角色交接，再调整角色提示词与 `loop.py`
串行流程，最后验证新流程能让实验关联问题、保留证据边界并解释路线决策。
验证既要覆盖持久化/恢复逻辑，也要检查实际选题与跨实验综合是否履行上述职责；
仅增加角色名或 JSON 字段不能证明研究质量已经提高。

具体文件/schema、coordinator 的调用和恢复方式、诊断任务的交接协议、预算记账以及
旧记忆/在途实验的兼容方式尚待实施设计。当前不预先指定每方向轮数、固定研究树深度、
独立数据库、策略模型或额外服务。Visual Judge、Pareto、并行调度和新指标注册系统
继续保留为后续能力，不扩大本次已确认计划的实施范围。

## 21. 独立项目迁移方案（持续更新）

本节是 `/root/meta_ar/emg2pose` 迁移工作的持续决策记录。2026-09-07 用户已确认采用
小规模实现与必要验证的方案；每确认一个新决定都同步更新本节。

### 21.1 已确认的项目边界

- 新项目根目录：`/root/meta_ar/emg2pose`；
- 新项目是全新的独立 Git 仓库，不携带原仓库的完整 Git 历史；
- 首次导入提交必须记录原仓库路径和通过验证的精确源 commit；
- 新项目不得从 `/root/meta/emg2pose` import Python 代码，也不得用 symlink 隐式依赖原项目；
- 仓库目录名和内部 Python package 都保留 `emg2pose`，以兼容现有 checkpoint 类路径；
- 唯一 Campaign 是 `wuji_qpos20_tracking`；
- 唯一 baseline 是 8 通道 filtered EMG、TDS encoder、2-layer SequentialLSTM、
  ground-truth initial qpos 和 velocity increment rollout；
- 主指标是 `val_normalized_angle`，FK MPJPE、fingertip、velocity 和 user/user-stage
  泛化指标作为 guardrails；
- Test 不参与搜索，只能用于最终受控验收。

### 21.2 Git 与实验隔离

- 迁移先建立独立仓库并记录源 commit，不实现 worktree 管理器；
- 每个 Autoresearch 实验从明确的 baseline commit 创建独立 branch 和 worktree；
- worktree 路径统一放在 `.worktrees/autoresearch/<campaign>/<batch>-<experiment>`；
- 每个实验目录中的记录包含 baseline commit、experiment commit、branch、diff hash、resolved
  config hash、result 和 artifact 路径；
- 完成实验后永久保留 branch、commit、diff、ledger 和外部 artifacts；
- 物理 worktree 只在用户审核后回收，不能在实验完成时自动删除。

### 21.3 代码迁移范围

按实际依赖清单复制必要的完整文件，先验证行为一致，再按需裁剪。允许共享文件内部
暂留未启用的无关逻辑，不为追求最小行数重写训练、评测或 renderer；只暴露唯一
Wuji20 tracking 配置。下述排除项指不主动迁移其独立入口、配置和资源，允许上述过渡。

配置组织按第 21.10 节已确认的 10 文件结构整理；上述完整文件优先原则适用于共享
Python 代码，不要求继续保留历史配置继承链。

保留：

- 8 通道 EMG HDF5 Dataset 和 physical-side → canonical-right handedness；
- normalization、训练 augmentation 和固定 Validation/Test transforms；
- TDS encoder、SequentialLSTM 和 `BoundedWujiVelocityTrackingPoseModule`；
- Wuji joint limits、normalized angle、raw qpos、FK、fingertip、velocity、per-finger
  和 generalization metrics；
- Lightning DataModule/Module、训练状态、checkpoint、early stopping 和 Validation-only
  checkpoint selection；
- 固定 Validation evaluator、prediction export 和标准可视化；
- 与上述代码对应的现有测试、Pixi 环境、CLI 和少量运行脚本。

排除：

- MANUS75、Wuji regression、EMG+IMU、Meta16、EmgFormer 和其他模型/任务；
- transfer learning、历史 ablation、notebooks 和与唯一 Campaign 无关的分析工具；
- MANUS → Wuji retarget、qpos artifact 生成、batch conversion、训练 HDF5 conversion
  和 retarget quality audit；
- 完整 `wuji-retargeting` 子模块。

Wuji FK metric 需要右手运动学定义。新项目复制必要的右手 URDF 及许可证至
`assets/wuji/`，并按现有 renderer 的实际依赖保留必要资源；若需要 mesh 资源则只
迁移被选定 renderer 所需部分，不引入完整 retarget runtime 或另建渲染器。

### 21.4 数据迁移与增长

- 初次真实数据测试直接只读使用原项目数据，选取少量固定 Train/Validation 左右手样本，暂不复制；
- 待现有训练结束后执行测试；输出与需要写入的缓存放到新项目，不修改原数据和 metadata；
- 完整数据在代码、环境和四项最小验证通过后复制；
- 复制对象是通过一致性审计的 Wuji HDF5 数据集；
- 首版沿用已有 metadata 和固定的数据目录，记录实际数据/归一化路径及训练配置；
  不重新建设 manifest 系统，不强制扫描全量数据 hash；区分 smoke 范围与正式训练范围；
- 数据文件不进入 Git；配置记录使用的 metadata 与 normalization，保留复现需要的信息即可；
- 新项目的数据集可以在未来受控扩充；
- 数据扩充不混入正在进行的一轮对比；需要使用新数据时明确另起一轮，并记录变化；
- 新项目不包含数据转换实现，因此数据扩充仍由项目外部的受控数据准备流程完成，再将
  经过审计的 HDF5 增量复制进来。

### 21.5 迁移顺序

```text
确认原项目源版本和数据审计结果
→ 冻结源 commit
→ 创建 /root/meta_ar/emg2pose 和独立 Git 仓库
→ 按清单复制必要完整文件、一个 baseline 配置、环境、相关测试与 FK/renderer 资源
→ 等待现有训练结束，直接读取原项目少量固定 Train/Validation 样本
→ 完成四项最小验证，并确认不依赖原项目源码
→ 交付独立项目、简短命令和 smoke 结果目录
→ 复制完整的已审计 Wuji HDF5 数据集
→ 固定本轮数据、划分、归一化与评测口径
→ 运行一次正式 baseline
→ 开始串行实验，保存结果并人工分析
→ 按需接入自动 Worker、自动判优和调度能力
```

### 21.6 尚待决定的迁移问题

1. 第 21.14 节的 MuJoCo 3D 骨架代码和右手资源已迁移并通过实际渲染检查；
2. 复制后的数据集在 `/root/meta_ar` 下的具体目录和权限模型；
3. 新项目首次 Git 仓库是否立即创建 GitHub remote，还是本地验证后再创建；
4. Agent 修改范围已扩展到模型、数据输入配比、增强方式及其他参数；后续明确循环预算与执行边界；
5. 自动判优前确定 guardrail 指标的具体退化阈值，不阻塞迁移与 baseline。

### 21.7 最小验证与停止条件（已确认）

验证集中在迁移最容易改变的语义与真实运行链路，不另建通用测试平台：

1. **配置与数据检查一次**：核实 8 通道、20 维、左右手转换、初始姿态条件、
   Validation checkpoint 选择和 Test 禁用规则；复用已有 split 审计结果，并对实际
   使用的 metadata 做轻量的不重叠检查，不重建审计系统。正式 snapshot 使用完整
   metadata 检查，不能以 smoke 子集代替。
2. **数据与模块检查一次**：用少量左右手样本核实输入/target 维度、canonicalization、
   有效 mask 和归一化参数加载；确认 `emg2pose` 来自新项目且不借用原源码路径。
   不要求加载旧 checkpoint 或进行原/新项目预测逐值对照；可与配置检查及短训练合并。
3. **短训练闭环一次**：从随机初始化训练几个 step，完成 Validation、保存并重新加载本次生成的 checkpoint，
   输出结果和一个可视化片段，尽量合并成一次 smoke。该结果仅证明流程可运行，
   不用于模型效果判断、泛化结论或实验排名。
4. **复用相关现有测试**：运行迁移涉及的 Dataset、handedness、tracking 和指标测试。
   只为新增关键逻辑补必要测试，不迁移整个原项目测试体系，不为简单包装脚本堆叠测试。

以上通过后停止追加迁移验证，进入完整数据冻结和一次正式 baseline。仅在新改动、
失败或尚未解决的具体问题出现时，补充或重跑相关检查。当前不要求多 seed、大量对照
实验、故障注入矩阵、自动恢复测试或短预算排名研究。

### 21.8 当前交付与明确延后项（已确认）

当前 V0a 交付只有：独立可运行项目、一份 baseline 配置、简短运行命令、一次 smoke
结果目录及其验证记录。原有 task/data/evaluation 边界仍需保持。

后续 V0b 冻结完整数据并运行正式 baseline；V1 由 Agent 串行实现并启动实验，每实验一个目录，
保存配置、日志、checkpoint、结果与退出状态，失败先手工恢复，指标先人工分析。

延后：通用 Adapter/插件系统、复杂 schema、数据库/ledger 服务、独立多 Agent 编排、
GPU lease/队列、完整恢复状态机、自动判优、Pareto frontier、Hypothesis Tree、
Visual Judge、prediction bank 与新指标注册系统。

### 21.9 文件清单与候选 baseline 更新（2026-09-07）

- 已完成远端源码的文件级检查，详见 [迁移文件清单](MIGRATION_FILES.md)。
- 当前源 `main` HEAD 仍为 `a2003d1a0cef319f499e647c0c7311bd4c70cf11`；split manifest
  和可视化文件有未提交修改，来源记录需区分 commit 与实际工作区文件。
- 发现 FK 常量导入带入转换工程、训练后 eval 同时运行 Test、DataModule 无条件创建
  Test Dataset、独立 Validation 不汇总 user/user-stage 等局部依赖，迁移时按清单
  小幅调整，不扩大为通用框架重构。
- 用户今天重启的 baseline 使用了其他归一化参数。最终配置和验证材料以该 run 的
  实际参数作为参考，不默认沿用 seed 42 或某个按文件名推测的 normalization。
- 新项目从头训练生成 baseline，旧 run 标识/checkpoint 不作为迁移前置材料；
  已完成前四步迁移及正式 baseline，实际参数和结果见第 21.13 节。

### 21.10 配置组织方式（已确认）

参考 [官方配置目录](https://github.com/facebookresearch/emg2pose/tree/main/config) 和
[官方 tracking 配置](https://github.com/facebookresearch/emg2pose/blob/main/config/experiment/tracking_vemg2pose.yaml)，
保留按组件职责分组的方式，只保留一个实验入口，取消历史实验的多层继承。
新项目固定为以下 10 个 YAML 文件：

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

Pose module、decoder、optimizer 独立保留；DataModule 合并 default 与 Wuji 设置；
tracking 实验直接组合组件，不再经过 W1、历史日期和 regression 实验逐层覆盖。
原 16 个配置仅作为参数来源清单，未采用此前讨论的 7 文件压缩方案。

以为新项目选定的 resolved config、normalization 和 seed 为参数依据；可参考原项目
今天的新 run，也可直接明确这些参数，无需等待该 run 完成或提供 checkpoint。
配置整理后只做一次最终有效参数对照，路径/日志标识和 Validation/Test 分离等有意
变更单独记录。不为这次配置整理额外运行完整训练，也不恢复官方默认超参数。

### 21.11 在新项目生成 baseline（已确认）

迁移对象是运行所需代码、配置、环境、资源和数据，不包括旧 baseline 的训练权重。
新项目完成小规模配置/数据/训练链路检查后，在冻结的数据和明确的归一化、seed、
训练预算下，从头完成一次正式训练，生成自身 baseline、Validation 指标和可视化。
不再要求同一旧 checkpoint 的迁移前后对照，不以原项目 run 完成作为迁移条件。

训练可以验证实际执行链路并建立性能参照；左右手语义、Test 隔离和指标口径仍用
上述少量针对性检查确认，不能仅因 loss 下降就认定所有迁移细节正确。

### 21.12 前四步完成（2026-09-07）

已建立远端独立项目、迁移必要代码和资源、整理 10 配置，并安装其独立 Pixi 环境。
配置关键参数对照、模块独立导入、CPU 模型构造和五个无真实数据边界检查通过。
后续按用户要求直接执行，不使用子代理，
保持最小实现；本阶段未复制原数据，后续 baseline 和 NFS 数据副本见第 21.13、21.15 节。

首次安装按旧锁文件使用 PyTorch 2.5.1；随后已更新新项目环境声明和锁文件，实际安装
PyTorch 2.13.0+cu130，并核对原环境 153 个有效 Python 包版本全部一致。
实际 CUDA build 为 13.0、cuDNN 9.20.0、Triton 3.7.1、Lightning 2.2.2、W&B 0.29.0；
新项目只额外安装自身 `emg2pose==0.1.0`。`pixi lock --check` 已通过。
已确认原项目正在运行的 Wuji tracking 进程使用上述对照环境。
修正采用哈希校验后的 wheel 缓存补齐安装，锁文件仍保留官方在线地址。当前直接使用
新项目 `.pixi/envs/default/bin/python` 即可；重复 Pixi 同步可能再次下载缓存安装的包。
独立检查报告、备份和临时产物按用户要求清理，必要结论保留在本节和新项目来源说明。
正式 baseline 的实际 normalization、seed 和预算见第 21.13 节。

### 21.13 正式 baseline 已完成（2026-09-08）

2026-09-08 使用 GPU 0、1 从头训练，14:26 正常结束，共完成 143 个 epoch。
运行目录：`/root/meta_ar/emg2pose/logs/baseline_wuji_tracking_20260908_103143`。

沿用当前模型和训练配置，从随机初始化训练：seed 42、每卡 batch 256（全局 512）、
DDP 双卡、min 100/max 200 epoch、early stopping patience 20。
只读使用 `/root/meta/emg2pose_weili_new_wuji` 的完整 Train（7346 文件）和 Validation（586 文件），
归一化为 `/root/meta/emg2pose_artifacts/normalization/emg2pose_weili_new_wuji_train_pruned_holdouts_20260907.json`。
W&B 与 Test 关闭，保留本地 CSV、按 Validation angle 选择的 checkpoint 及周期骨架视频。
缓存位于本次运行 `cache/`，复用原项目匹配的掩码副本；原数据不回写。
实际命令保存在运行目录 `launch.sh`，标准输出保存在 `train.log`。
已重载最佳 checkpoint 做 Validation，`result.json` 状态为 `completed`，
同时保存 `resolved_config.yaml`。最佳 checkpoint 为 epoch 122（从 0 起）、step 15129。
Validation normalized angle 为 0.09145355，FK 关节点误差 16.4737 mm，指尖误差 25.3132 mm。
本次生成 112 段周期视频；该完整训练结果作为新项目 baseline，后续短测试不替代它。

### 21.14 骨架可视化效果（已确认）

以本机 `/home/current-robot/emg2pose_visualizations/strictsplit_best4_all16_actions_continuous15s_highres_20260906`
中 Wuji tracking 的 `individual/T0_Wuji20.mp4` 为外观参考：MuJoCo 真 3D 骨架、黑底、
绿色 GT 与红色预测叠加、球形关节点和有厚度的骨骼连线，不显示手掌 mesh。
单模型画面 960×540、20 fps；参考中的 15 秒版本是连续推理，视频不能通过拉长
短窗口播放来凑时长。

最小实现复用原 `WujiPalmSkeleton3DRenderer`：关节点半径 0.006、骨骼半径 0.0025、
相机距离 0.38、方位角 180°、仰角 -20°，`show_palm=false`、`white_background=false`。
已补迁移 `emg2pose/wuji_skeleton_visualization.py`（仅原骨架类）及 URDF 加载依赖的
26 个右手 STL；未迁移独立 mesh 展示类、四模型对比或全动作批量流程。
Wuji 视频路径已改用该 renderer；周期预览已启用本地输出，W&B 仍关闭。

当前 `max_epochs=200`、`target_num_steps=40` 时每 5 个 epoch 生成一次，最大轮数和
早停时也会尝试生成；每次最多 2 个固定样本和 2 个高误差样本，单段最多 5 秒，
960×540、20 fps。按实际采样率截取连续有效片段，短于上限就输出实际长度。
视频保存在本次日志目录 `validation_videos/epoch_XXXX/`，FFmpeg 转为 H.264 MP4。
独立长片段/NPZ 导出仍按后续需要处理。

### 21.15 NFS 数据副本与运行验证（2026-09-08）

`/mnt/nfs/zhangyf/meta/` 下已完整复制 `emg2pose_weili_new/`（约 161 GiB）和
`emg2pose_weili_new_wuji/`（约 95.8 GiB），各保留自身的 `metadata.csv`，并放入对应的
`<数据集名>_train_pruned_holdouts_20260907.json`。文件清单和大小核对通过，metadata
及归一化 JSON 与原文件内容一致；原数据和归一化文件未修改。

服务器和本机代码副本的 `config/base.yaml` 默认值已统一为：

```yaml
data_location: /mnt/nfs/zhangyf/meta/emg2pose_weili_new_wuji
normalization_stats_path: /mnt/nfs/zhangyf/meta/emg2pose_weili_new_wuji/emg2pose_weili_new_wuji_train_pruned_holdouts_20260907.json
```

`full_split` 读取 `${data_location}/metadata.csv`。代码、已安装环境和运行输出仍在本地盘，
测试通过 `EMG2POSE_CACHE_DIR` 把运行缓存放在对应日志目录，避免回写数据副本。

两个源数据集各 10,718 个 HDF5 均带相同滤波标记。另以 seed 42 按 21 个采集日期每天
随机抽取 10 条原始记录，独立复算完整 8 通道 EMG 的因果滤波和缩放，并与 NFS 上
两份数据中的 420 个对应文件比较：时间对齐、EMG 逐元素一致，最大误差为 0；
仅缩放而不滤波的结果均不相同。这是 210 条记录的数值抽查，不是全量波形审计。

完整 Train（7346 文件）/Validation（586 文件）的 NFS 双卡运行验证已通过，
使用每卡 batch 256；最佳 checkpoint 重载、独立 Validation 和本地骨架视频输出正常。
测试仅使用启动参数限制规模，默认训练配置未改，W&B、Test 均关闭。
相关测试日志、checkpoint、视频、缓存及启动文件均已按用户要求删除，仅保留正式 baseline。
可视化间隔为 `max(1, ceil(max_epochs / target_num_steps))`，正式 200 epoch 配置为
每 5 epoch 一次、每次最多 4 段。运行验证不代表 NFS 与本地盘的吞吐一致。

### 21.16 训练后详细 Test 评测（2026-09-08）

按用户最新要求，`config/base.yaml` 默认 `eval_test=true`。显式启动训练后，重载
Validation 主指标最优的 checkpoint，执行最终 Test。`train=false`、`eval=false` 且没有
checkpoint 时不会自动评测随机模型；周期 Test 仍关闭。Autoresearch 搜索显式使用
`eval_test=false`，Test 报告不写入 scientist 的调参记忆；此隔离仍需未来循环程序落实。

新增 `emg2pose/test_analysis.py`，参考原项目分组评测流程，复用同一次 Test 的预测和
当前窗口/预处理/指标实现；`train.py` 负责把详细报告接入最终结果，`lightning.py` 只增加
Test 数据的分组/窗口标记与预测统计接入点。这些是正式功能代码，不是临时测试补丁。
既有整体 `test_metrics` 不改，新报告统一写入 `result.json.test_analysis`：

- `by_user_stage`：每个泛化类别 × 动作 × 用户的固定指标、文件数、窗口数和有效帧数；
- `by_generalization`、`by_stage`、`by_generalization_stage`：用户等权的均值和标准差；
- `test_mae_deg`：弧度 MAE 换算为度，配合每用户明细可绘制论文 Figure 3 风格箱线图；
- `sampled`、`selected_sessions`、`metadata_test_sessions`：标明是否完整 Test。

用户内部按每项指标的有效样本数加权，FK 使用其采样帧，速度/差分使用有效相邻序列；
跨用户等权，标准差为 ddof=0。详细统计排除固定分布式 sampler 补齐的重复窗口，统计口径
与原整体 Test 指标分别保留，不用详细均值替换整体分数。无有效数据的指标以 null 表示。
本次最小实现不增加 CSV 或自动画图，独立入口为 `python -m emg2pose.test_analysis`，
要求提供 checkpoint；说明与命令见代码副本 README。该模块及其调用链纳入受保护评测代码。

已通过用户等权汇总、有效帧/相邻差分计数及无效值处理的针对性检查，并通过真实数据
双卡短训练自动 Test、独立单卡 checkpoint 评测与单双卡明细一致性检查。测试使用启动
参数缩小规模，没有把测试限制写入默认配置；测试产物完成核对后清理，正式 baseline 保留。

### 21.17 本机 scientist / verifier 单实验状态机（2026-09-13 更新，已实现）

角色使用两个独立 Codex CLI 会话，不继承对方聊天。scientist 读取记忆、说明实验目的、
在服务器 worktree 修改实现、准备并提交任务、确认监督进程与执行记录后立即交接；
不再等待缓存初始化完成或真实优化步。verifier 独立核对代码、
运行配置、数据边界和评测，再分析结果并编写记忆条目。原始数值来自固定评测程序，
Test 指标不进入 scientist 的调参上下文或研究记忆。状态机不生成训练命令、不提供 runner。
每次启动仅推进一项实验至核验结束，保存结果后退出。下次实验需由调用方重新启动，
交互式 Main Agent 将在后续集成中承担这个调用方职责。

| 文件 | 职责 |
|---|---|
| `AGENTS.md` | 英文 Main Agent 入口、目标讨论、研究决策与命令用法 |
| `roles/AGENTS.md` | Scientist/Verifier 的共用执行规则，覆盖父目录主控角色定义 |
| `task_io.py` | 固定目标/配置写入、内容匹配检查、单实验输入快照 |
| `task.yaml` | 服务器、允许使用的物理 GPU、环境、数据、baseline、基准 commit、参考训练预算和超时设置 |
| `prompts/scientist.md` | 规划、实现、任务提交及结构化交接要求，不等待真实优化步 |
| `prompts/verifier.md` | 独立合规核验、结果分析及记忆输出要求 |
| `memory.md` | 初始 baseline 事实与 verifier 核验后的研究记忆 |
| `loop.py` | 单实验 Codex 调用、交接校验、只读状态查询、超时与恢复、追加已核验记忆，核验后退出 |
| `tests/test_loop.py` | 本地逻辑和模拟交接测试，不调用真实 Agent 或训练 |

服务器新项目已建立基准提交 `549d21da28de606bf2ed77bd612c643aeca9a351`，仅包含代码、
配置、资源和环境声明。数据、已安装环境、训练产物未提交；原项目未修改。后续实验从该
提交创建独立 branch/worktree，实际训练代码应来自 worktree，不能误用主仓库 editable 路径。
本机框架现已纳入 Git；CLI 保留 `--skip-git-repo-check` 以兼容非仓库部署。未关闭 sandbox 或审批，使用
workspace-write 与当前 CLI 的自动审批审查。模型未单独指定，沿用本机 Codex 配置。
`task.yaml` 默认 `disable_skills=true`：每次角色调用临时覆盖已发现的 `skills.config` 为
`enabled=false`，并关闭 `skill_search`；不修改全局配置或删除技能。项目 AGENTS.md 和
角色提示词仍生效。支持用户、系统、管理员、项目及本地插件目录，并跟随技能目录的符号链接。

已完成步骤：

- [x] 建立共同规则、两份角色提示词、任务配置和初始记忆。
- [x] 建立服务器基准代码提交，排除数据、环境及日志。
- [x] 最初实现单实验/多实验串行循环；2026-09-13 移除跨实验循环，每次 start 只执行一个实验。
- [x] 通过 15 项本地测试，含完整模拟交接、旧批次只收尾当前实验、完成后不再调用角色、
  CLI 移除多实验预算、失败输出不被接受、中断后不重复启动、PID 身份核对、临时网络失败及记忆提交幂等性。
- [x] 初始部署时 `python3 loop.py check` 通过；本次改造未重新检查服务器或启动训练。

上面的模拟检查只验证框架逻辑，不调用真实 scientist/verifier，也不执行训练。
真实角色遵守提示词、实际执行权限及实验合规核验仍需首个真实实验验证；文件规则和
verifier 审查不等于物理隔离，未建立通用数据审计系统。

运行方式（本机，依赖现有 Python/PyYAML、Codex CLI、SSH 配置及本地代理）：

```bash
cd /home/current-robot/autoresearch
# 只读检查，不调用 Agent 或训练
python3 loop.py check
# 逻辑测试，临时文件自动清理
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
# 以下命令会真实调用 Codex；只执行一个实验，Verifier 核验并保存结论后退出
python3 loop.py start --plan /absolute/path/to/selected-experiment.md
# 重新接上记录中的实验，不重新启动训练
python3 loop.py resume
```

运行时每实验本机保存 `experiments/<实验编号>/scientist.json`、`verifier.json` 与调用日志；
`state.json` 保存当前阶段、运行交接和完成记录，`.loop.lock` 防止两个本机状态机同时执行。
输出 schema 只在临时目录生成并自动清理。核验未通过或执行未完成的条目不写共享记忆，
但其报告和失败现场保留。通过核验的条目由 verifier 编写、loop 追加，重复恢复不会重复写入。

服务器运行目录为 `logs/<实验编号>/`，worktree 为
`.worktrees/autoresearch/wuji_qpos20_tracking/<实验编号>/`。scientist 保存实际命令和
`EXPERIMENT.md`，并自行安排监督进程，将 PID、/proc starttime 和实际退出码写入
`execution.json`。loop 只读取这个协议与进程状态，不限制 scientist 使用何种训练入口。

一次 start 只执行一个 Scientist → 等待 → Verifier 流程，然后退出，不接受旧的
`--max-experiments` 参数。`complete` 只表示本次实验流程完成，不代表整体研究目标达成。
核验未通过或 Verifier 建议 stop 时沿用 `stopped` 终态；无论建议 continue 还是 stop，
脚本都不自动创建下一实验。Verifier 的建议保存在报告中，供 Main Agent 决策。
新状态不包含 `max_experiments`；恢复旧批次时可保留该历史字段，但不再使用它启动下一实验。
旧 `completed` 列表继续保留此前记录。2026-09-14 起，新的 resume 使用保存的输入快照；
旧终态可正常读取，旧的无快照中间态须先恢复其原始输入，不自动套用已更新的数据和目标。
默认每次角色调用最多 1 小时、每实验等待上限 12 小时、轮询间隔 30 秒，可在任务配置调整。
参考训练预算保持 baseline 的 min100/max200、双卡、每卡 batch256、seed42；更改预算必须
在实验说明中解释可比性。搜索显式 `eval_test=false`，不能依赖训练项目当前的 true 默认值。

网络暂时不可达会继续等待，不能据此认定训练失败。超时或本机中断不停止服务器任务，
可用 resume 重新检查。scientist 调用中断且未形成有效交接时，循环拒绝自动再调用它，
需先核对服务器现场并恢复交接；blocked/stopped 状态需查看报告后处理，不自动重试。
科学假设未改善不等于不合规；是否启动下一实验由 Main Agent 决定，当前脚本不承担该决策。

### 21.18 交接要求调整与重新测试（2026-09-09）

此前按用户要求暂停循环并停止服务器上的第二轮训练。用户随后要求清理旧实验并重新
测试当前框架：本机旧批次 `exp_20260908_212217` 的实验目录、调用日志、状态和原记忆
归档到 `~/ar_history/exp_20260908_212217/`；服务器对应两轮的 worktree、实验分支及运行
产物清除，正式 baseline、数据、环境和主仓库保留。当前记忆恢复到初始 baseline 事实，
新批次从头运行，实际进度见新生成的 `state.json` 和 `loop.log`。

此次沿用现有框架，默认最多 5 轮、角色调用禁用 Skills，所有 GPU 任务仅允许使用物理
GPU 4～7 中的空闲设备；不实施此前讨论的多实验研究方向重构。

按用户要求移除 scientist 必须等到至少一个优化步的交接条件：任务提交后，只需核对
监督进程 PID/starttime 和 `execution.json` 即可返回 `running`，由 loop 继续等待。
初始化缓存或暂时没有训练指标不构成 blocked；`startup_evidence` 保留原字段名，但记录
实际提交证据和观测状态，不宣称优化已开始。`result_path` 填写预期输出路径，不要求文件
已经生成。未能提交任务或无法确认进程身份时仍返回 blocked。输出 schema 和循环状态
类型不变，本次不增加新状态或修改训练代码。

### 21.19 Main Agent 入口与实验交接（2026-09-14，已实现）

根目录 `AGENTS.md` 现在用英文定义交互式 Main Agent；`roles/AGENTS.md` 和两个角色
提示词也使用英文。Codex 以本项目为工作目录启动后，先读取当前任务并与用户讨论目标。
本次未代替用户创建实际研究目标，也未启动真实角色或训练。

```bash
codex -C /home/current-robot/autoresearch "开始研究任务设置，先讨论目标与约束"
```

Main Agent 的固定操作入口：

```bash
# 已确认的讨论结果写入固定 goal.md / task.yaml；提案需包含 goal 与 task 两项
python3 loop.py configure --from /absolute/path/to/confirmed-proposal.yaml
# 回读正式定义；尚未设置目标时返回 configured=false
python3 loop.py show-task
# 保存本次方案和配置快照，再执行一次 Scientist → 等待 → Verifier
python3 loop.py start --plan /absolute/path/to/selected-experiment.md
# 以下只读取本地记录，不调用 Agent 或 SSH
python3 loop.py status
python3 loop.py result
python3 loop.py result --experiment-id EXPERIMENT_ID
# 仅恢复当前实验，使用该实验保存的输入
python3 loop.py resume
```

`configure` 的 YAML 中 `goal` 是目标文本，`task` 是当前 task.yaml 的字段更新；
任务级不可修改范围放在 `task.constraints` 字符串列表。未知字段、错误类型和开启 Test
搜索会被拒绝。配置命令与实验共用互斥锁，有未完成实验时不替换定义。
goal.md 与 task.yaml 的配套检查只计算目标文本摘要，防止两文件写入中断后使用不一致目标；
它不是对数据集或工作目录做全量哈希，也不能独立证明用户已授权某次提案。

每次 start 在 `experiments/<id>/` 写入正式 `input.json`（目标、配置、方案）和 `task.md`。
双角色收到相同快照；resume 不从新配置重新构造旧实验，快照或方案不一致时拒绝继续。
角色调用工作目录为本项目的 `roles/`，通过明确的角色规则与主控职责分开，保留原有
自动角色 Skills 禁用、schema、保护文件检查和单实验执行机制。这仍不是物理访问隔离。

没有目标或没有非空实验方案时，start 不会调用 Scientist。Scientist 只细化并执行
主控分配的实验，提交训练后结束；Verifier 独立核验并解释结果，脚本随后退出。
Main Agent 将方向状态、未决问题和决策记在 `research.md`，实验事实仍由原核验链写入 memory.md。
`start` / `resume` 本身在前台等待；主控可用宿主提供的后台执行能力保留进程句柄和日志。
`status` 是已记录状态，不是独立的进程存活证明。

`baseline_result: null` 允许执行建立新基线的实验。配置仍保留旧 baseline 路径，需由
首次任务设置明确调整；旧数据分数不能作为 Wuji2 的改善证据。切换主指标字段也不会
自动改写训练/评测实现，角色须核实实际 evaluator 和 checkpoint 选择支持该配置。

本次 31 项本地测试通过，包括目标写入/回读、错误输入拒绝、角色入口、目标/约束/方案
完整模拟交接、历史结果只读查询和快照恢复。未做真实 Codex 角色运行或新数据训练验证。
同日补充的非训练任务交接和暂停调度见第 21.20 节。

### 21.20 非训练任务与暂停调度（2026-09-14，已实现）

```bash
# 只检查分析任务的本地框架前置条件，不连接训练服务器
python3 loop.py check --kind analysis
# 提交一次分析：Scientist 完成分析，Verifier 核验，随后退出
python3 loop.py start --kind analysis --plan /absolute/path/to/selected-analysis.md
# 暂停接纳新任务；不会终止已接纳任务中的 Scientist、训练或 Verifier
python3 loop.py pause
# 解除调度暂停；不自动启动任务，也不恢复 Codex 原生 Goal
python3 loop.py unpause
```

不提供 `--kind` 时仍为 training。任务类型写入 input.json，恢复时与目标/配置/方案一并
读取；旧快照未包含 kind 时按 training 处理。分析 Scientist 必须在本次角色调用内完成
有界分析，将实际报告写入实验目录的 `analysis.md` 并返回证据列表，不能虚构训练 PID、
checkpoint 或退出码。脚本检查交接和报告存在，直接调用 Verifier，不进入训练轮询。
分析结论仍经独立核验后进入 memory.md，须明确证据类型，不能被当作模型性能提升。

`control.json` 是固定的调度开关；`status` 增加 `research_paused`。短时控制锁与长时实验锁
分开，因此任务运行时仍可暂停。start 在接纳前核对开关；一旦已接纳，该单次工作可以
继续到核验结束。resume 只恢复已有任务，暂停时也可用于收尾，不会解除调度暂停。
修改目标、输入快照和原始实验记录的规则不变。Main Agent 根据用户意图使用 pause/unpause；
主会话是否继续轮次由 Codex 原生 Goal 控制，两者不是同一个开关。

当前 42 项本地测试通过，包含真实子进程承载的伪 Codex 训练与分析交接、无报告交接拒绝、
分析恢复不重复调用 Scientist、暂停时既有任务收尾、执行锁持有时暂停、前置检查期间暂停
阻止接纳，以及全部既有回归测试。未启动真实 Agent、训练或实际分析任务。

### 21.21 Scientist 实施前判断（2026-09-14，提示词已更新）

按用户要求，不增加方案内容的程序审查或独立审查 Agent。Scientist 收到方案、读取
相关上下文后，在实施前进行一次判断：一是方案足够明确，不需要猜测会改变实验含义
的关键设计；二是实验内容与所述实验目的具有明确关联。诊断和消融不要求直接提高指标。
判断通过即继续实施，不增加一次用户审批；有关键歧义或目的不匹配时，以现有 blocked
响应的 reason 向 Main Agent 反馈具体问题，不自行重新设计实验。
简短判断记在正常进度输出中，由现有 scientist.log 保存；不新增 JSON 字段或审查文件。
本次只更新英文运行提示词与本说明，未修改 Python 控制逻辑或启动真实任务。

### 21.22 research.md 写作与更新约定（2026-09-14，已接入）

固定英文模板为 `templates/research.md`，Main Agent 的 `AGENTS.md` 中新增
Research state maintenance。实际研究记录仍是项目根目录的 `research.md`，
仅由 Main Agent 按普通 Markdown 编辑；Scientist 和 Verifier 不改写研究策略。

目标确认后的首次规划创建文档；每次收到 Verifier 报告后，先读取报告和必要证据，
更新受影响方向，再同步总览与当前概况。提交下一任务前更新决策并链接详细实验方案，
提交后补真实编号。恢复会话先读当前概况、方向总览和下一步，再核对未综合的报告。
当前状态可更新，重要决策历史保留之前判断及修订原因；无实质变化不重复制造历史。

五个部分、方向条目和状态含义见模板与主控说明。缺失信息明确写 Unknown/None，
不强凑方向或实验；不复制全部日志与 memory.md。本次未创建实际 research.md，
未增加结构化存储、格式校验程序、独立审查 Agent 或新的执行阶段。
