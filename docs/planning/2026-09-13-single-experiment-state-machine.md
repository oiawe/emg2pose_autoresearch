# loop.py 单实验状态机实施计划

用户已明确此次行为：Main Agent 按需启动一次脚本，Scientist 提交一次实验，脚本等待完成、调用 Verifier、保存结论，然后退出。跨实验研究由 Main Agent 维持。本计划只实施这个已确定的后端改动，主控入口和整体目标保存仍按原方案另行实施。

目标：`python3 loop.py start` 每次至多执行一个实验；`resume` 仅恢复记录中的当前实验，不能自动启动下一实验。

沿用 Python、PyYAML、unittest，以及现有 Codex/SSH 交接。保留角色输出、评测约束、互斥锁、进程身份检查、网络重试、超时和记忆写入规则。不运行真实 Agent 或训练。工作目录不是 Git 仓库；修改前的文件保存在 `/tmp/autoresearch-single-run-before`。

## 1. 回归测试

- [x] 执行现有 8 项测试，确认修改前通过。
- [x] 模拟完整 Scientist/等待/Verifier 流程，将旧 `max_experiments` 设为 5；断言只调用一次 Scientist 和一次 Verifier，实验编号不变，目录中没有下一实验，重复恢复不重复写记忆。
- [x] 覆盖不再含 `max_experiments` 的新状态，核验拒绝/执行失败/Scientist blocked 仍保留已有处理。
- [x] CLI 测试在临时目录模拟前置检查与执行，确认新 `start` 不记录批次次数预算；拒绝旧 `--max-experiments` 参数，不调用真实 Codex/SSH。
- [x] 验证未完成任务不能被另一次 `start` 覆盖，完成任务的 `resume` 不启动角色。
- [x] 先运行新增测试，观察旧的自动下一实验行为导致断言失败。

验证命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## 2. 最小实现

- [x] 保留 `run_cycle` 函数名以兼容现有调用，注明它只推进一个实验的阶段。
- [x] 核验成功后的次数判断与下一实验生成替换为终态：

```python
approved = report["compliance"] == "pass" and report["execution"] == "completed"
state["phase"] = (
    "complete" if approved and report["recommendation"] == "continue" else "stopped"
)
save()
```

`recommendation=stop` 沿用原有 `stopped` 状态表达，但无论何种建议都退出，不自动启动后续研究。角色核验内容、结果格式和记忆规则不变。

- [x] 从 `start` 参数解析移除 `--max-experiments` 及对应数值校验；新状态只记录当前实验、阶段和完成记录，保留现有编号/路径约定：

```python
state = {"phase": "scientist", "batch": batch, "experiment_id": batch + "_001",
         "started_at": time.time(), "completed": []}
```

- [x] 调整帮助和错误文字，保留状态轮询 while 循环；轮询是本次实验内部等待，不是跨实验循环。
- [x] 旧状态可以保留原 `batch/completed/max_experiments` 字段；读取时不再按预算生成下一实验。不在本次维护中改写真实 `state.json` 或历史产物。

## 3. 文档与验证

- [x] 更新 README 当前状态和运行命令，并标明旧五次批次是历史行为。
- [x] 更新研究设计记录，明确一次脚本生命周期和 Main Agent 的跨实验职责。
- [x] 运行完整测试、CLI 帮助和差异审查，核对历史 state/memory/log/rules 未被改动；task.yaml 的数据路径另按用户后续要求更新。
- [x] 报告已实现范围、测试结果和仍待完成的 Main Agent 集成。

验证记录：原有 8 项测试通过；新增测试在旧实现上出现 4 个断言失败和 1 个缺失预算字段错误，证明旧代码会继续下一实验；修改后 15 项测试全部通过。CLI 帮助与代码差异已人工核对，未调用真实 Agent 或训练。
