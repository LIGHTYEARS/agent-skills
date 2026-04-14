# Example Configurations

## Example 1: Code Quality Evolution (yoyo-evolve style)

```yaml
# evolve.config.yaml — Code quality improvement for a Rust/Python project
project:
  name: "my-cli-tool"
  path: "."
  goal: "code-quality"
  metric: "test_pass_rate"
  mutable_paths: ["src/", "tests/"]
  protected_paths: [".github/", "evolve.sh", "IDENTITY.md", "evolve.config.yaml"]

propose:
  strategy: "assessment-first"
  tasks_per_cycle: 3
  max_files_per_task: 5
  max_time_per_task: 1200  # 20 min
  research_competitors: true
  issue_labels: ["bug", "enhancement", "help-wanted"]

evaluate:
  gates: ["build", "test", "lint", "evaluator-agent"]
  build_command: "cargo build 2>&1"
  test_command: "cargo test 2>&1"
  lint_command: "cargo clippy 2>&1"
  fix_attempts_build: 10
  fix_attempts_eval: 5
  evaluator_prompt: |
    Review the changes. PASS if: implementation matches task, tests pass, no security issues.
    FAIL if: doesn't match task, obvious bugs, security vulnerabilities.

rollback:
  strategy: "git-reset"
  checkpoint_restart: true
  max_consecutive_failures: 5
  log_failures: true

memory:
  architecture: "hybrid"
  learnings_file: "memory/learnings.jsonl"
  metrics_file: "memory/metrics.tsv"
  context_file: "memory/active_context.md"
  synthesis_frequency: 5  # every 5 cycles
  context_budget_tokens: 2000

agent:
  model: "claude-sonnet-4-20250514"
  invoke: "claude -p"
  thinking: "medium"
  timeout_assess: 600
  timeout_plan: 600
  timeout_implement: 1200
  timeout_eval: 300
  internet: true
  allowed_commands: ["cargo", "git", "grep", "find", "cat", "ls"]

loop:
  schedule: "cron"
  cron_expression: "0 */8 * * *"
  max_cycles: 10
  time_budget_per_cycle: 7200  # 2 hours
  stop_on_plateau: 3
  ci_cd: true
```

## Example 2: ML Metric Optimization (autoresearch style)

```yaml
# evolve.config.yaml — ML experiment optimization
project:
  name: "transformer-research"
  path: "."
  goal: "metric-optimization"
  metric: "val_bpb"
  metric_direction: "lower"  # lower is better
  mutable_paths: ["train.py"]
  protected_paths: ["prepare.py", "evolve.sh", "evolve.config.yaml"]

propose:
  strategy: "hypothesis-driven"
  tasks_per_cycle: 1
  max_files_per_task: 1
  max_time_per_task: 300  # 5 min training budget
  research_competitors: false

evaluate:
  gates: ["benchmark"]
  benchmark_command: "uv run train.py 2>&1"
  metric_extract: "grep 'val_bpb' run.log | tail -1 | awk '{print $NF}'"
  fix_attempts_build: 0  # immediate rollback
  fix_attempts_eval: 0

rollback:
  strategy: "git-reset"
  checkpoint_restart: false
  max_consecutive_failures: 10
  log_failures: true

memory:
  architecture: "results-log"
  metrics_file: "results.tsv"
  metrics_columns: ["commit", "val_bpb", "memory_gb", "status", "description"]
  synthesis_frequency: 0  # no synthesis
  context_budget_tokens: 1000

agent:
  model: "claude-sonnet-4-20250514"
  invoke: "claude -p"
  thinking: "high"
  timeout_implement: 600
  timeout_eval: 60
  internet: false
  allowed_commands: ["python", "uv", "git", "grep"]

loop:
  schedule: "continuous"
  max_cycles: 0  # unlimited
  time_budget_per_cycle: 600  # 10 min max per experiment
  stop_on_plateau: 0  # never stop
  ci_cd: false
```

## Example 3: Prompt/Config Optimization

```yaml
# evolve.config.yaml — Prompt engineering optimization
project:
  name: "chatbot-prompts"
  path: "."
  goal: "metric-optimization"
  metric: "eval_score"
  metric_direction: "higher"
  mutable_paths: ["prompts/", "config/"]
  protected_paths: ["eval/", "data/", "evolve.sh"]

propose:
  strategy: "metric-chasing"
  tasks_per_cycle: 1
  max_files_per_task: 3
  max_time_per_task: 300

evaluate:
  gates: ["benchmark", "evaluator-agent"]
  benchmark_command: "python eval/run_eval.py --config config/eval.yaml 2>&1"
  metric_extract: "grep 'score:' eval_results.json | jq '.score'"
  fix_attempts_build: 2
  fix_attempts_eval: 2
  evaluator_prompt: |
    Review the prompt changes. PASS if eval_score improved. FAIL if score regressed
    or prompts contain obvious errors/hallucination risks.

rollback:
  strategy: "git-reset"
  max_consecutive_failures: 5
  log_failures: true

memory:
  architecture: "hybrid"
  learnings_file: "memory/learnings.jsonl"
  metrics_file: "memory/metrics.tsv"
  synthesis_frequency: 10
  context_budget_tokens: 1500

agent:
  model: "claude-sonnet-4-20250514"
  thinking: "high"
  timeout_implement: 600

loop:
  schedule: "manual"
  max_cycles: 20
  time_budget_per_cycle: 900
  stop_on_plateau: 5
```

## Example 4: Feature Development Evolution

```yaml
# evolve.config.yaml — Autonomous feature development
project:
  name: "web-app"
  path: "."
  goal: "feature-development"
  metric: "test_pass_rate"
  mutable_paths: ["src/", "components/", "pages/", "tests/"]
  protected_paths: [".github/", "package-lock.json", "evolve.sh"]

propose:
  strategy: "issue-driven"
  tasks_per_cycle: 2
  max_files_per_task: 5
  max_time_per_task: 1800
  issue_source: "github"
  issue_labels: ["good-first-issue", "agent-task", "enhancement"]

evaluate:
  gates: ["build", "test", "lint", "evaluator-agent"]
  build_command: "npm run build 2>&1"
  test_command: "npm test 2>&1"
  lint_command: "npm run lint 2>&1"
  fix_attempts_build: 5
  fix_attempts_eval: 3

rollback:
  strategy: "git-reset"
  checkpoint_restart: true
  max_consecutive_failures: 3

memory:
  architecture: "hybrid"
  synthesis_frequency: 5
  context_budget_tokens: 2000

agent:
  model: "claude-sonnet-4-20250514"
  thinking: "medium"
  internet: true

loop:
  schedule: "cron"
  cron_expression: "0 2 * * *"  # 2 AM daily
  max_cycles: 5
  time_budget_per_cycle: 3600
  ci_cd: true
```
