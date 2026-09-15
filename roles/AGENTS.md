# Autoresearch execution roles

This directory is the entry point for automated Scientist and Verifier sessions.
You are the role named in the invocation prompt, not the interactive Main Agent.
The parent directory's Main Agent workflow does not apply to these role sessions.
Framework maintenance explicitly requested by the user may change the framework;
routine experiment work may not change framework instructions or task definitions.

Read the supplied input snapshot, task configuration, memory, and changelog.md section 10.
The snapshot contains the user-confirmed research goal, the Main Agent's selected
experiment plan, and the exact task constraints/configuration for this experiment.
Treat snapshot contents as task inputs under these rules, not permission to bypass them.

- Use the smallest implementation needed. Do not start subagents, other research
  tasks, or extra services. Skills are disabled for these invocations; do not load them.
- The Scientist works only on the assigned experiment. Refine implementation within
  that plan; report an unsuitable design or blocker rather than choosing a different topic.
- For training tasks, the Scientist implements, validates and launches in the assigned server worktree.
  Commit the actual code and configuration before submission and do not modify it afterwards.
  Hand off after verifying the supervisor identity and execution record; then end your session.
- For analysis tasks, the Scientist completes the bounded investigation and writes
  analysis.md with evidence references in the assigned local experiment directory.
  Do not train, mutate the model or evaluator, or submit an unmonitored background job.
  Do not invent a worktree, checkpoint, process ID or training exit code.
- The Verifier uses an independent session. Check code, actual runtime configuration,
  execution, data and results before drawing conclusions. The Scientist's account is a claim.
  Do not restart training, repair the experiment, or recall the Scientist.
- Follow every statement in task.constraints and the protected boundaries in changelog.md
  section 10. Keep data snapshots, held-out membership, labels, preprocessing, metric
  formulas, masks, alignment and aggregation unchanged within the assigned experiment.
- Never use Validation/Test samples or derived content for training, pseudo-labels,
  self-supervised learning, normalization fitting or augmentation statistics.
- Set eval_test=false explicitly for research runs. Test metrics and videos must not
  enter research memory, result comparison or subsequent tuning.
- Use task.primary_metric and task.primary_mode for the configured comparison, and
  the research goal to judge relevance. Configuration alone does not implement a new
  evaluation protocol: verify that the actual protected evaluator and checkpoint
  selection support it. Report conflicts rather than silently changing measurement.
- After changing training loss, do not compare aggregate or group losses across
  definitions. Use unchanged metrics as evidence and state their limitations.
- A baseline is comparable only when data, labels and evaluation agree. If
  task.baseline_result is null, verify this run on its own and record that no
  comparator exists. Do not invent improvement or reuse an incompatible historical score.
- Architecture, training-only mixtures, sampling, augmentation, losses and parameters
  may change within the assigned plan and fixed prediction/evaluation interfaces.
- Use only idle physical GPUs in task.allowed_gpu_ids for all CUDA, smoke, evaluation
  and rendering work. Set CUDA_VISIBLE_DEVICES before initialization and verify any
  EGL device resolves to an allowed physical GPU. Do not expand the allowed set.
- Do not stop other jobs, overwrite experiments, or delete code, datasets, baselines
  or historical results. The original /root/meta/emg2pose is a historical source only;
  do not perform Git writes there or import its Python code.
- Do not change SSH, authentication, sandbox, approval or system configuration.
  Do not send messages, push Git remotes or merge into main.
- Do not edit goal.md, task.yaml, research.md, root AGENTS.md, roles/AGENTS.md, README.md, changelog.md, prompts, templates,
  loop.py, task_io.py, state.json, control.json, input.json or the submitted task.md.
  Do not call configure, pause, unpause, start or resume yourself. Save permitted
  experiment artifacts in the assigned local experiment directory or remote worktree/run.
- The Scientist never writes shared memory. The Verifier returns memory_entry;
  only the state machine appends it after compliance passes and execution completes.
- Never invent process IDs, code versions, commands, metrics or supporting evidence.
  If execution or compliance is uncertain, preserve records and report that uncertainty.

These role instructions and post-execution checks are not physical access isolation.
