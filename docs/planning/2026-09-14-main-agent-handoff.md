# Main Agent 目标保存与单实验交接

依据：用户已确认 Codex 主会话担任 Main Agent、启动讨论后保存目标、通过固定接口提交一次研究工作，Scientist 提交训练后退出，Verifier 核验和分析，Main Agent 决定下一项任务。

本步采用现有 Python CLI，不增加服务。主控根目录说明与自动执行角色说明分开。执行仍是已实现的单实验状态机。本步不启动真实训练，不创建新的实际研究目标，不调整模型或评测代码。

## 文件归属

- `AGENTS.md`：交互式 Main Agent 的入口说明、研究流程及命令用法。
- `roles/AGENTS.md`：Scientist/Verifier 共用执行规则，覆盖父目录的 Main Agent 角色定义。
- `prompts/scientist.md`、`prompts/verifier.md`：各自工作流程。
- `goal.md`：当前用户确认的研究目标文本，通过 configure 创建，缺失时先讨论。
- `task.yaml`：执行配置、主评价配置及任务级 `constraints`。`goal_sha256` 仅用于检查目标与配置配套，避免中断留下不匹配定义，不做数据集全量哈希。
- `experiments/<id>/input.json`：本实验实际采用的目标、配置和方案快照，供双角色和恢复共同读取。
- `experiments/<id>/task.md`：本实验方案的人类可读版本。
- `memory.md`：已有核验结论，维持现有写入链路。
- `research.md`：Main Agent 的方向状态、未决问题和决策记录，按需创建，不能替代上述正式目标或实验输入。

## 命令行为

```text
python3 loop.py configure --from <proposal.yaml>
python3 loop.py show-task
python3 loop.py start --plan <experiment.md>
python3 loop.py status
python3 loop.py result [--experiment-id <id>]
python3 loop.py resume
```

配置提案为：

```yaml
goal: |
  用户确认的研究目的与范围
task:
  constraints:
    - 用户确认的不可修改范围
```

`task` 可包含现有任务配置字段的更新。框架拒绝未知字段和错误类型；通用框架规则不会由配置命令修改。配置更新与启动共用现有互斥锁，有未完成实验时拒绝替换目标。目标先写入、配置最后提交；读取时检查匹配关系，任意不完整写入都不能用于开始新实验。用户确认来自主控对话，程序只核对文件内容与结构，不假装能独立验证对话授权。

start 必须有正式目标和非空方案；状态保存方案快照后才调用角色。角色读取输入快照，不自行重新选题。resume 使用快照中的配置；旧终态可以读取，旧的无快照中间态拒绝在新目标/数据下自动继续。原单实验、超时、PID 核验及幂等写记忆逻辑保留。

status/result 为只读操作，不调用角色；result 允许按历史实验 ID 读取，ID 必须是单个合法目录名。status 展示已记录状态，不把静态记录当成进程存活证明。

当前 baseline 来自旧数据。任务配置可以将 `baseline_result` 设为 null 来执行建立基线的工作；核验不得把不同数据下的历史分数当作可比对照。默认现有配置不自动改写，首次研究由 Main Agent 讨论后设置。

## 实施与验收

- [x] 先写目标固定位置保存、配置错误/未确认目标拒绝启动、方案快照、状态/报告只读、角色目录隔离的测试，观察失败。
- [x] 增加 `task_io.py` 管理任务定义及快照；在 loop.py 接入固定命令和恢复。
- [x] 重构 Main Agent 入口、自动角色规则和两个提示词。Scientist 在提交后结束，不增加训练后 Scientist 分析。
- [x] 更新既有模拟集成测试，验证双角色收到同一份目标/约束/方案，且仅执行一项实验。
- [x] 运行测试、命令帮助、真实配置只读查询；核对历史 state/memory/实验产物未变。

后续事项：非训练任务的 completed 交接、独立的暂停控制和正式数据基线训练不混入本步。Main Agent 当前可自行做只读调查，并通过单实验后端提交训练；不得把未接入的非训练委派说成已实现。

验证记录：2026-09-14，31 项本地测试通过；包含双角色的伪 Codex 完整交接。show-task 正确显示 configured=false，未给用户伪造目标。运行提示词为英文，设计说明保留中文。真实训练和真实角色运行未执行。
