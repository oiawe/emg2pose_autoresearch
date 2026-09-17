# EMG2Pose Autoresearch

基于 Codex 的轻量研究编排框架，用于组织 EMG2Pose 的问题分析、实验执行与独立核验。

交互式 **Main Agent** 负责研究目标与实验选择；**Scientist** 执行一项明确的训练或分析任务；
**Verifier** 独立检查证据并返回结论。Python 状态机负责交接、等待、恢复和记录，
每次只推进一个任务，后续研究方向由 Main Agent 决定。

当前面向 **8 通道 EMG → Wuji20 姿态跟踪**，训练项目通过 SSH 在服务器上独立运行。
本仓库包含本地编排框架，训练源码、数据集、模型权重和已安装环境需另行准备。

当前任务配置只保留部署参数，尚未设置研究目标或比较基线。
开始新一轮研究前，先确认目标，再通过 `configure` 保存。
服务器当前使用 Hand 2 原生角度，左手 EMG 镜像，预测与 GT 统一采用右手 FK；
具体评价边界见 changelog 第 10 节。

## 工作流程

```mermaid
flowchart TD
    M[Main Agent：确认目标、分析证据、选择方案] --> L[loop.py：保存目标、配置与方案快照]
    L --> S[Scientist：执行指定任务]
    S -->|训练任务| W[等待远端训练结束]
    S -->|分析任务：提交报告| V[Verifier：独立核验与分析]
    W --> V
    V --> R[保存报告；合规且完成的结论写入记忆]
    R --> M
```

- **训练任务**：Scientist 在独立 worktree 中实施并提交训练，交接后退出；状态机等待执行结束，再调用 Verifier。
- **分析任务**：Scientist 完成有明确范围的调查并保存 `analysis.md`，直接进入核验。
- **研究决策**：Main Agent 综合已核验的结果，更新方向记录并选择下一项任务。
- **状态恢复**：每项任务保留输入快照和执行状态，恢复时沿用原始目标、配置及方案。

核验通过表示任务完成且证据符合要求，不代表模型指标一定改善。
`loop.py` 的 `complete` 表示单项任务结束，不代表整体研究目标已经达成。

## 快速开始

### 1. 准备环境

本地需要 Linux 或 macOS、Python 3.10+、PyYAML，以及已完成登录并能运行的 Codex CLI。
训练任务还需要 SSH、远端 Git 项目、训练环境及可用数据。

```bash
git clone https://github.com/oiawe/emg2pose_autoresearch.git
cd emg2pose_autoresearch
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install PyYAML
```

仓库中的 `task.yaml` 是现有部署配置。使用前核对 SSH 主机、服务器目录、允许使用的
物理 GPU、数据与归一化路径，以及远端 `base_commit` 是否存在。
该提交属于独立训练仓库，不是本框架的 Git 提交。

```bash
# 本地框架前置检查，不连接训练服务器
python3 loop.py check --kind analysis

# 训练前置检查，会通过 SSH 检查远端资源
python3 loop.py check
```

前置检查通过仅表示所检查的依赖和路径可用；具体 GPU 空闲情况、实验实现和评价口径
仍需在任务执行时核实。

### 2. 确认研究目标与配置

在项目根目录启动 Codex，由 [AGENTS.md](AGENTS.md) 定义 Main Agent 的工作流程：

```bash
codex -C "$PWD"
```

先讨论研究问题、预算和约束。用户确认后，Main Agent 通过 `configure` 保存正式定义。
下面是提案文件的格式示例，实际内容应来自已确认的任务：

```yaml
goal: |
  在固定 Wuji2 数据与评价口径下，建立并分析 EMG 到 Wuji20 跟踪的基线。
task:
  baseline_result: null
  constraints:
    - 保持 Train/Validation/Test 划分、标签和归一化统计不变。
    - Test 不参与研究选题、训练或调参。
```

将确认后的提案保存为 YAML，再执行：

```bash
python3 loop.py configure --from /absolute/path/to/confirmed-task.yaml
python3 loop.py show-task
```

`task` 字段会更新已有配置，未指定的设置保留；`baseline_result: null` 表示没有比较基线。
`configure` 同时保存 `goal.md` 和 `task.yaml`，存在未完成任务时不允许替换定义。
Main Agent 在首次任务提交前，按 [研究记录模板](templates/research.md) 建立 `research.md`。

### 3. 提交一项任务

Main Agent 先写出具体 Markdown 方案，说明问题与假设、实施范围、对照条件、指标、预算、
预期产物，以及为何优先选择这项工作。然后提交：

```bash
# 训练任务：Scientist → 等待训练 → Verifier
python3 loop.py start --plan /absolute/path/to/experiment.md

# 分析任务：Scientist → Verifier
python3 loop.py start --kind analysis --plan /absolute/path/to/analysis.md
```

这些命令会实际调用 Codex；训练任务可能启动远端计算。
`start` 和 `resume` 在前台等待单项任务结束，长任务可通过宿主的后台执行功能保留进程与日志。

### 4. 查看结果与继续研究

```bash
python3 loop.py status
python3 loop.py result
python3 loop.py result --experiment-id EXPERIMENT_ID
```

`result` 读取已生成的 Verifier 报告；任务尚未完成核验时可能没有该文件。
Main Agent 读取报告与证据、更新 `research.md`，再决定是否提交下一项工作。

## 配置与文件分工

| 文件 | 用途 |
|---|---|
| `task.yaml` | SSH 与环境、允许的 GPU、数据、baseline、评价配置、参考预算、超时及任务约束 |
| `goal.md` | 用户确认的整体研究目标，由 `configure` 生成 |
| `research.md` | Main Agent 维护的研究方向、未决问题与决策 |
| `memory.md` | 初始事实与经 Verifier 核验后写入的发现 |
| `experiments/<id>/input.json` | 该任务使用的目标、配置、方案和类型快照 |
| `experiments/<id>/task.md` | 已提交方案的可读副本 |
| `experiments/<id>/scientist.json`、`verifier.json` | 执行交接与核验报告 |
| `state.json` | 最近任务的执行状态 |
| `control.json` | 是否暂停接纳新任务 |

**`task.yaml` 面向研究框架与 Agent，服务器训练配置面向实际训练程序。**
修改本地任务配置不会自动改写远端训练 YAML；Scientist 需要将要求落实到实际配置或启动参数中。
`reference_budget` 是参考预算，执行记录与 Verifier 负责核对实际使用情况。

新部署或更换数据时，应核对 `memory.md` 中历史事实的适用范围。
已有 baseline 必须与当前数据、标签和评价口径相容，才能用于比较。

## 暂停与恢复

| 命令 | 行为 |
|---|---|
| `python3 loop.py pause` | 阻止接纳新任务；已接纳的 Scientist、训练或 Verifier 可以继续收尾 |
| `python3 loop.py unpause` | 允许接纳新任务；不会自动启动任务 |
| `python3 loop.py resume` | 恢复已有任务，使用其输入快照；暂停期间也可以收尾 |

`status` 展示的是已记录状态，不是独立的进程存活检查。主控中断或等待超时不会自动终止远端训练。
Scientist 中断且没有有效交接时，需要先核对服务器现场；框架不会盲目重新启动训练。

## 研究边界

- 数据划分、标签、归一化与固定评价口径在一轮比较中保持一致。
- Validation 用于研究分析和模型选择；Test 不进入训练、调参和研究记忆。
- 所有 CUDA 与 GPU 可视化操作仅使用配置允许的空闲物理 GPU。
- Scientist 负责实施，Verifier 独立核验；共享事实记忆通过核验链写入。
- 文件保护检查和角色规则提供操作约束，不构成完整的物理访问隔离。

完整执行规则见 [roles/AGENTS.md](roles/AGENTS.md)；具体受保护文件、函数与评价边界
保留在 [changelog.md 第 10 节](changelog.md)。

## 开发与验证

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

测试覆盖目标配置、输入快照、训练/分析模拟交接、暂停、恢复和记忆写入，
不调用真实 Agent 或启动服务器训练。真实研究质量与远端训练结果仍需实际任务验证。

本仓库仅维护本地框架。`.gitignore` 排除了 `migration-work/`、实验运行目录、状态文件、
数据、环境和模型产物；`goal.md`、`research.md` 等本地研究状态也不会自动上传。

## 更多文档

- [Main Agent 工作规则](AGENTS.md)
- [Scientist 提示词](prompts/scientist.md) · [Verifier 提示词](prompts/verifier.md)
- [研究状态模板](templates/research.md)
- [框架设计与执行边界](changelog.md)
- [训练项目迁移清单](MIGRATION_FILES.md)
- [阶段设计文档](docs/planning/)
