# research.md 结构设计（已确认并接入提示词）

本设计仅约定普通 Markdown 的内容与更新方式，不增加树、数据库、管理程序或审查接口。
research.md 由 Main Agent 维护，负责当前研究认识、路线和决策；memory.md 与实验目录继续
保存独立核验结论和原始证据。格式已保存到 templates/research.md，创建、更新和恢复规则
已接入英文 AGENTS.md；尚未开始实际研究，因此没有创建项目根目录的 research.md。

## 参考与取舍

- Arbor：参考方向、假设与实验结果的关联。方向可以在实验前记录，新结果回到对应方向；
  不引入其树数据结构或自动剪枝。
  来源：[Idea Tree](https://github.com/RUC-NLPIR/Arbor/blob/main/src/coordinator/idea_tree.py)。
- DeepScientist：参考候选方向、正式路线和具体尝试的区分，以及显式的下一步选择与
  替代方案理由。正式结果仍由其原始记录支撑，摘要不替代证据。
  来源：[Optimize](https://github.com/ResearAI/DeepScientist/blob/main/src/skills/optimize/SKILL.md)、
  [Memory / Artifact](https://github.com/ResearAI/DeepScientist/blob/main/docs/en/07_MEMORY_AND_MCP.md)。
- Danus：参考全部可信路线的总览、关键障碍、支持/反对证据和暂缓后的重访条件。
  不移植数学证明状态或把实验观察当成无条件成立的命题。
  来源：[Elaboration](https://github.com/frenzymath/Danus/blob/codex/.agents/skills/elaboration/SKILL.md)。

## 文档的五个部分

| 部分 | 内容 | 更新方式 |
|---|---|---|
| Current research summary | 当前关注的问题、关键认识、最大未知、最近已综合报告及待处理报告 | 更新为当前有效状态 |
| Direction overview | 所有值得保留的方向、推进状态和关键障碍，包含候选与暂缓方向 | 简短索引，与详情一致 |
| Direction notes | 每个方向的问题、解释、关联证据、未决问题、候选后续和收尾/重访条件 | 新证据到来时更新相关方向 |
| Next decision | 下一项具体工作、选择理由、主要替代方案、预期能学到什么和计划链接 | 每次选题前更新 |
| Decision history | 关键判断如何因证据改变，记录之前→之后和理由 | 追加重要变化，不覆盖旧决定 |

总目标、不可修改范围和执行配置仍引用 goal.md / task.yaml，不在 research.md 建立第二份
可独立修改的定义。数据或评价上下文发生变化时，说明旧证据的适用边界，不能直接混合比较。
状态、PID、训练进度等执行信息继续以 state.json 为准，此文档只链接相关任务。

## 英文模板

模板用于 Main Agent 写作，字段提示采用英文；实际目标或研究内容可以沿用用户语言。
尖括号是模板占位说明，首次创建时用实际信息替换，缺少证据就明确写 Unknown/None，
不制造方向、实验编号或已完成结论。方向数量不限，不为了填模板强凑候选。

```markdown
# Research State

Goal: [Confirmed goal](goal.md)
Configuration and constraints: [Task configuration](task.yaml)
Verified findings: [Research memory](memory.md)
Last updated: <date and timezone>

## 1. Current research summary

- Current focus: <the question being investigated now>
- Current understanding: <the most consequential observations and interpretations;
  identify which are verified and cite the relevant reports>
- Main uncertainty: <what is still unknown and why it matters to the goal>
- Comparison context: <relevant data/evaluation differences or a link to the active inputs>
- Latest incorporated report: <actual experiment/report link, or None>
- Reports still to review: <links, or None>

## 2. Direction overview

| Direction | Research question | Status | Main obstacle / next evidence needed |
|---|---|---|---|
| R1 — <stable short name> | <question> | <candidate/active/parked/concluded> | <gap> |

## 3. Direction notes

### R1 — <stable short name>

**Question and purpose:** <what this direction seeks to explain or improve,
and how it contributes to the confirmed research goal>

**Working explanations:** <the current hypothesis and credible alternatives;
these are hypotheses, not verified facts>

**Evidence and current interpretation:**
- <actual experiment/report link>: <what was observed, in which relevant conditions,
  what it supports or challenges, and what it does not establish>
- <reference or code-inspection link, if relevant>: <external support or an unverified lead;
  do not present it as an experimental finding>

**Open questions:** <unresolved explanations, confounders, missing comparisons
or replication; what observation could distinguish them>

**Candidate follow-ups:** <a small set of worthwhile next investigations, their
expected information or performance value, costs and dependencies>

**Disposition and conditions:** <continue/park/conclude and why; what evidence would
answer the scoped question or change the decision; for parked/concluded directions,
what would justify revisiting them>

## 4. Next decision

- Chosen direction and task: <specific question and intended intervention or analysis>
- Why now: <the evidence gap or expected improvement that makes it worthwhile>
- Main alternative: <the strongest alternative and why it is not chosen now>
- Expected learning: <how positive, negative or ambiguous outcomes affect the next decision>
- Budget and dependencies: <relevant cost, available allowance and prerequisites>
- Detailed plan: <link to the complete plan, or explicitly Not yet prepared>
- Submitted task: <actual experiment ID/input snapshot link, or Not submitted>

## 5. Decision history

### <date> — <direction or cross-direction decision>

- Trigger: <new report, user instruction, or other concrete reason for reconsideration>
- Before → after: <what changed in the interpretation, priority or direction status>
- Basis and limitations: <supporting links and remaining uncertainty>
- Consequence: <what work will follow, be deferred or stop; revisit condition if relevant>
```

## 状态与内容约定

- candidate：有值得保留的问题或方案，尚未选择推进。
- active：当前正在研究该方向；不等于其假设已成立。
- parked：暂缓，保留原因、未决问题和重访条件；不等于被证伪。
- concluded：本阶段的明确问题已经形成可说明的结论，详情必须写出结论范围。
  一个具体方案失败不直接构成整个方向结束；预算不足而未回答问题时使用 parked。
- R1 等仅为普通文档引用标识，不由程序生成或校验。标题可以修订，但不要复用旧标识
  表示完全不同的问题。一个实验可以与多个方向相关，不强制唯一父节点。
- 每个方向集中写一份详细认识；总览只作索引，不再重复整段结论。
- 证据段区分实际观察、Main Agent 的解释与外部线索。执行失败或未通过核验的报告可以
  作为排障依据引用，但不能成为模型优劣或机制成立的证据。
- 下一步决策中的简要方案不是 Scientist 的最终任务书。提交前仍须形成详细具体方案，
  明确关键科学设计，并由现有 start --plan 保存到实验目录。

## Main Agent 更新顺序

1. 目标确认后，依据已有材料建立简洁概况和初始方向，缺失信息如实标明。
2. 每次 Verifier 报告返回后先读报告、必要证据和 memory.md，确定其可信度及适用范围。
3. 更新受影响方向的证据与认识；同一结果影响多个方向时分别说明其影响。
4. 检查该结果是否影响其他候选和暂缓方向，再更新总览与当前概况。
5. 有实质变化时追加决策历史，记录旧判断为何修订；结论未变时只补证据引用及已综合报告，
   不强行切换方向或制造一条内容空泛的历史。
6. 在提交下一任务之前更新 Next decision，链接完整计划；提交后补真实实验编号。
7. 恢复会话时先读概况、总览、下一步，再按需读方向详情与历史；对照 result/status 检查
   是否有尚未综合的报告，不把最近编号误当作所有旧结果均已处理的保证。

第 1～4 节反映当前状态；第 5 节保留重要判断的来由。保持精炼，不复制训练日志、全部
指标表或 memory.md 全文，也不要求每次定时检查都重新写文档。
