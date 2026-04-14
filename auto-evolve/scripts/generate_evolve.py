#!/usr/bin/env python3
"""Auto-Evolve Generator — Generates a complete self-evolution system from config."""
import yaml
import os
import sys
import json
from pathlib import Path
from datetime import datetime


def load_config(config_path: str) -> dict:
    with open(config_path) as f:
        return yaml.safe_load(f)


def generate_evolve_sh(config: dict, output_dir: str):
    """Generate the main evolution loop script."""
    c = config
    proj = c["project"]
    prop = c["propose"]
    evl = c["evaluate"]
    rb = c["rollback"]
    mem = c["memory"]
    agent = c["agent"]
    loop = c["loop"]

    protected = " ".join(f'"{p}"' for p in proj.get("protected_paths", []))
    mutable = " ".join(f'"{p}"' for p in proj.get("mutable_paths", []))

    # Build evaluation commands
    gate_checks = []
    if "build" in evl.get("gates", []):
        gate_checks.append(f'''
    log "Running build..."
    if ! eval "{evl.get('build_command', 'echo no build command')}"; then
        return 1
    fi''')
    if "test" in evl.get("gates", []):
        gate_checks.append(f'''
    log "Running tests..."
    if ! eval "{evl.get('test_command', 'echo no test command')}"; then
        return 1
    fi''')
    if "lint" in evl.get("gates", []):
        gate_checks.append(f'''
    log "Running lint..."
    if ! eval "{evl.get('lint_command', 'echo no lint command')}"; then
        return 1
    fi''')
    if "benchmark" in evl.get("gates", []):
        gate_checks.append(f'''
    log "Running benchmark..."
    if ! eval "{evl.get('benchmark_command', 'echo no benchmark command')}"; then
        return 1
    fi
    NEW_METRIC=$(eval "{evl.get('metric_extract', 'echo 0')}")
    if ! python3 -c "
import sys
new = float('$NEW_METRIC')
old = float('$BASELINE_METRIC')
direction = '{proj.get("metric_direction", "higher")}'
if direction == 'lower':
    sys.exit(0 if new < old else 1)
else:
    sys.exit(0 if new > old else 1)
"; then
        log "Metric did not improve: $NEW_METRIC vs baseline $BASELINE_METRIC"
        return 1
    fi
    log "Metric improved: $BASELINE_METRIC -> $NEW_METRIC"''')

    gate_block = "\n".join(gate_checks)

    fix_build = evl.get("fix_attempts_build", 5)
    fix_eval = evl.get("fix_attempts_eval", 3)
    max_fail = rb.get("max_consecutive_failures", 5)
    tasks_per_cycle = prop.get("tasks_per_cycle", 3)
    max_cycles = loop.get("max_cycles", 10)
    time_budget = loop.get("time_budget_per_cycle", 1800)
    plateau = loop.get("stop_on_plateau", 3)

    agent_cmd = agent.get("invoke", "claude -p")
    model = agent.get("model", "claude-sonnet-4-20250514")
    thinking = agent.get("thinking", "medium")

    script = f'''#!/bin/bash
# ============================================================================
# Auto-Evolve Pipeline — Generated {datetime.now().strftime("%Y-%m-%d %H:%M")}
# Project: {proj["name"]}
# Goal: {proj.get("goal", "improvement")}
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"

# ---- Configuration ----
MAX_CYCLES={max_cycles}
TIME_BUDGET={time_budget}
TASKS_PER_CYCLE={tasks_per_cycle}
FIX_ATTEMPTS_BUILD={fix_build}
FIX_ATTEMPTS_EVAL={fix_eval}
MAX_CONSECUTIVE_FAILURES={max_fail}
PLATEAU_THRESHOLD={plateau}
PROTECTED_PATHS=({protected})
AGENT_CMD="{agent_cmd}"
MODEL="{model}"

# ---- State ----
CONSECUTIVE_FAILURES=0
PLATEAU_COUNT=0
CYCLE=0
SESSION_START=$(date +%s)

# ---- Logging ----
log() {{
    echo "[evolve $(date '+%H:%M:%S')] $1"
}}

# ---- Git Safety ----
save_state() {{
    git add -A && git commit -m "evolve: checkpoint before task" --allow-empty -q 2>/dev/null || true
    echo "$(git rev-parse HEAD)"
}}

rollback_to() {{
    local target="$1"
    log "Rolling back to $target"
    git reset --hard "$target" 2>/dev/null
}}

# ---- Protected Files Check ----
check_protected() {{
    local changed_files
    changed_files=$(git diff --name-only HEAD~1 HEAD 2>/dev/null || echo "")
    for protected in "${{PROTECTED_PATHS[@]}}"; do
        if echo "$changed_files" | grep -q "^$protected"; then
            log "BLOCKED: Protected path modified: $protected"
            return 1
        fi
    done
    return 0
}}

# ---- Evaluation Gates ----
run_gates() {{
{gate_block}
    return 0
}}

# ---- Memory ----
record_metric() {{
    local commit="$1" status="$2" description="$3" metric="${{4:-N/A}}"
    local metrics_file="{mem.get('metrics_file', 'memory/metrics.tsv')}"
    if [ ! -f "$metrics_file" ]; then
        echo -e "timestamp\\tcommit\\tmetric\\tstatus\\tdescription" > "$metrics_file"
    fi
    echo -e "$(date -Iseconds)\\t$commit\\t$metric\\t$status\\t$description" >> "$metrics_file"
}}

record_learning() {{
    local learning="$1"
    local learnings_file="{mem.get('learnings_file', 'memory/learnings.jsonl')}"
    echo "$learning" >> "$learnings_file"
}}

# ---- Agent Invocation ----
run_agent() {{
    local prompt_file="$1"
    local timeout="${{2:-{agent.get('timeout_implement', 1200)}}}"
    local prompt
    prompt=$(cat "$prompt_file")

    timeout "$timeout" $AGENT_CMD --model "$MODEL" "$prompt" 2>&1
    return $?
}}

# ---- Synthesis ----
synthesize_memory() {{
    local context_file="{mem.get('context_file', 'memory/active_context.md')}"
    local learnings_file="{mem.get('learnings_file', 'memory/learnings.jsonl')}"
    local metrics_file="{mem.get('metrics_file', 'memory/metrics.tsv')}"

    log "Synthesizing memory..."
    cat > "$context_file" << SYNTHESIS
# Evolution Context (auto-synthesized $(date -Iseconds))

## Recent Metrics
$(tail -20 "$metrics_file" 2>/dev/null || echo "No metrics yet")

## Recent Learnings
$(tail -10 "$learnings_file" 2>/dev/null || echo "No learnings yet")
SYNTHESIS
}}

# ============================================================================
# MAIN EVOLUTION LOOP
# ============================================================================
log "Starting evolution session for {proj['name']}"
log "Goal: {proj.get('goal', 'improvement')} | Max cycles: $MAX_CYCLES | Time budget: ${{TIME_BUDGET}}s"

mkdir -p memory session_plan

# Capture baseline metric
BASELINE_METRIC="N/A"
{"" if "benchmark" not in evl.get("gates", []) else f"""
if command -v python3 &>/dev/null; then
    BASELINE_METRIC=$({evl.get('metric_extract', 'echo 0')} 2>/dev/null || echo "0")
    log "Baseline metric: $BASELINE_METRIC"
fi
"""}

while [ $CYCLE -lt $MAX_CYCLES ] || [ $MAX_CYCLES -eq 0 ]; do
    CYCLE=$((CYCLE + 1))
    CYCLE_START=$(date +%s)
    log "========== Cycle $CYCLE =========="

    # Time check
    ELAPSED=$(( $(date +%s) - SESSION_START ))
    if [ $ELAPSED -gt $TIME_BUDGET ] && [ $TIME_BUDGET -gt 0 ]; then
        log "Session time budget exhausted (${{ELAPSED}}s > ${{TIME_BUDGET}}s)"
        break
    fi

    # Circuit breaker
    if [ $CONSECUTIVE_FAILURES -ge $MAX_CONSECUTIVE_FAILURES ]; then
        log "Circuit breaker: $CONSECUTIVE_FAILURES consecutive failures. Pausing."
        record_learning "$(printf '{{"type":"circuit_breaker","cycle":%d,"failures":%d,"timestamp":"%s"}}' $CYCLE $CONSECUTIVE_FAILURES "$(date -Iseconds)")"
        break
    fi

    # ---- Phase A: Assess & Plan ----
    log "Phase A: Assessment & Planning"
    CHECKPOINT=$(save_state)

    run_agent "$SCRIPT_DIR/assess.prompt.md" {agent.get('timeout_assess', 600)} > session_plan/assessment.md 2>&1 || true
    run_agent "$SCRIPT_DIR/plan.prompt.md" {agent.get('timeout_plan', 600)} > session_plan/tasks.md 2>&1 || true

    # ---- Phase B: Execute Tasks ----
    log "Phase B: Executing tasks"
    TASK_SUCCESS=0
    TASK_FAIL=0

    for task_num in $(seq 1 $TASKS_PER_CYCLE); do
        TASK_CHECKPOINT=$(save_state)
        log "Task $task_num/$TASKS_PER_CYCLE"

        # Run implementation
        if ! run_agent "$SCRIPT_DIR/implement.prompt.md" {agent.get('timeout_implement', 1200)}; then
            log "Task $task_num: Agent failed or timed out"
            rollback_to "$TASK_CHECKPOINT"
            TASK_FAIL=$((TASK_FAIL + 1))
            continue
        fi

        # Check protected files
        git add -A && git commit -m "evolve: task $task_num implementation" -q 2>/dev/null || true
        if ! check_protected; then
            log "Task $task_num: Protected files modified, rolling back"
            rollback_to "$TASK_CHECKPOINT"
            TASK_FAIL=$((TASK_FAIL + 1))
            continue
        fi

        # Run evaluation gates with fix loop
        GATE_PASSED=false
        for attempt in $(seq 1 $FIX_ATTEMPTS_BUILD); do
            if run_gates; then
                GATE_PASSED=true
                break
            fi
            log "Gate failed, fix attempt $attempt/$FIX_ATTEMPTS_BUILD"
            run_agent "$SCRIPT_DIR/implement.prompt.md" 300 || true
            git add -A && git commit -m "evolve: fix attempt $attempt for task $task_num" -q 2>/dev/null || true
        done

        if [ "$GATE_PASSED" = true ]; then
            TASK_SUCCESS=$((TASK_SUCCESS + 1))
            CONSECUTIVE_FAILURES=0
            COMMIT=$(git rev-parse --short HEAD)
            record_metric "$COMMIT" "keep" "task $task_num cycle $CYCLE" "${{NEW_METRIC:-N/A}}"
            log "Task $task_num: PASSED"
        else
            rollback_to "$TASK_CHECKPOINT"
            TASK_FAIL=$((TASK_FAIL + 1))
            CONSECUTIVE_FAILURES=$((CONSECUTIVE_FAILURES + 1))
            record_metric "rolled-back" "discard" "task $task_num cycle $CYCLE failed" "N/A"
            log "Task $task_num: FAILED (rolled back)"
        fi
    done

    # ---- Phase C: Learn ----
    log "Phase C: Learning"
    if [ $TASK_SUCCESS -gt 0 ]; then
        PLATEAU_COUNT=0
        record_learning "$(printf '{{"type":"cycle_complete","cycle":%d,"success":%d,"fail":%d,"timestamp":"%s"}}' $CYCLE $TASK_SUCCESS $TASK_FAIL "$(date -Iseconds)")"
    else
        PLATEAU_COUNT=$((PLATEAU_COUNT + 1))
        record_learning "$(printf '{{"type":"cycle_no_progress","cycle":%d,"plateau":%d,"timestamp":"%s"}}' $CYCLE $PLATEAU_COUNT "$(date -Iseconds)")"
    fi

    # Plateau check
    if [ $PLATEAU_THRESHOLD -gt 0 ] && [ $PLATEAU_COUNT -ge $PLATEAU_THRESHOLD ]; then
        log "Plateau detected: $PLATEAU_COUNT cycles without improvement. Stopping."
        break
    fi

    # Periodic memory synthesis
    SYNTH_FREQ={mem.get('synthesis_frequency', 5)}
    if [ $SYNTH_FREQ -gt 0 ] && [ $((CYCLE % SYNTH_FREQ)) -eq 0 ]; then
        synthesize_memory
    fi

    # Commit cycle results
    git add -A && git commit -m "evolve: cycle $CYCLE complete ($TASK_SUCCESS/$TASKS_PER_CYCLE tasks)" -q 2>/dev/null || true
    log "Cycle $CYCLE complete: $TASK_SUCCESS succeeded, $TASK_FAIL failed"
done

# ---- Final Summary ----
synthesize_memory
git add -A && git commit -m "evolve: session complete ($CYCLE cycles)" -q 2>/dev/null || true
log "Evolution session complete. $CYCLE cycles executed."
'''
    output_path = os.path.join(output_dir, "scripts", "evolve.sh")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        f.write(script)
    os.chmod(output_path, 0o755)
    return output_path


def generate_assess_prompt(config: dict, output_dir: str):
    proj = config["project"]
    prop = config["propose"]
    mutable = ", ".join(proj.get("mutable_paths", []))
    protected = ", ".join(proj.get("protected_paths", []))

    prompt = f"""# Assessment Phase — {proj["name"]}

You are the **Assessment Agent** for the self-evolving project **{proj["name"]}**.
Your goal: **{proj.get("goal", "continuous improvement")}**.

## Your Task

Analyze the current state of the project and produce a structured assessment.

## Steps

1. **Read the codebase** in these directories: {mutable}
2. **Run diagnostics**:
   - Check build status
   - Run test suite
   - Review recent git log (last 10 commits)
3. **Review memory**: Read `memory/active_context.md` for past learnings
4. **Read metrics**: Check `memory/metrics.tsv` for recent performance trends
{"5. **Check issues**: Look for open GitHub issues labeled for agent work" if prop.get("issue_labels") else ""}
{"6. **Research**: Look for improvement opportunities by comparing with alternatives" if prop.get("research_competitors") else ""}

## Output Format

Write your assessment to stdout in this format:

```markdown
# Assessment — [date]

## Current State
- Build: [pass/fail]
- Tests: [X/Y passing]
- Metric: [current value]

## Strengths
- ...

## Weaknesses / Opportunities
1. [Priority: HIGH/MED/LOW] Description
2. ...

## Recommended Focus Areas
1. ...
2. ...
3. ...
```

## Rules
- Be specific and actionable
- Prioritize by impact
- NEVER modify files in this phase — assessment only
- Protected paths (DO NOT suggest changes to): {protected}
"""
    path = os.path.join(output_dir, "scripts", "assess.prompt.md")
    with open(path, "w") as f:
        f.write(prompt)
    return path


def generate_plan_prompt(config: dict, output_dir: str):
    proj = config["project"]
    prop = config["propose"]
    mutable = ", ".join(proj.get("mutable_paths", []))
    protected = ", ".join(proj.get("protected_paths", []))

    strategy_instructions = {
        "assessment-first": "Read session_plan/assessment.md and create tasks based on the top priority areas identified.",
        "hypothesis-driven": "Propose a specific hypothesis about how to improve the primary metric. Design an experiment to test it.",
        "issue-driven": f"Check GitHub issues labeled {prop.get('issue_labels', [])} and pick the highest-priority actionable issues.",
        "metric-chasing": f"Analyze current metric ({proj.get('metric', 'N/A')}) trends in memory/metrics.tsv. Propose changes most likely to improve it.",
        "hybrid": "Combine assessment findings with metric analysis to identify the highest-impact tasks.",
    }

    prompt = f"""# Planning Phase — {proj["name"]}

You are the **Planning Agent** for **{proj["name"]}**.

## Strategy: {prop.get("strategy", "assessment-first")}

{strategy_instructions.get(prop.get("strategy", "assessment-first"), "Create improvement tasks based on the assessment.")}

## Constraints
- Max **{prop.get("tasks_per_cycle", 3)}** tasks per cycle
- Max **{prop.get("max_files_per_task", 5)}** files per task
- Each task must be completable in under **{prop.get("max_time_per_task", 1200)}** seconds
- Only modify files in: {mutable}
- NEVER plan changes to: {protected}

## Output Format

Write tasks to stdout, one per section:

```markdown
# Task Plan

## Task 1: [Title]
**Priority**: [HIGH/MED/LOW]
**Files**: [list of files to modify]
**Description**: [What to do and why]
**Success Criteria**: [How to verify it worked]

## Task 2: [Title]
...
```

## Rules
- Tasks must be atomic and independently verifiable
- Each task should have clear success criteria
- Order tasks by priority (highest first)
- NEVER modify files in this phase — planning only
"""
    path = os.path.join(output_dir, "scripts", "plan.prompt.md")
    with open(path, "w") as f:
        f.write(prompt)
    return path


def generate_implement_prompt(config: dict, output_dir: str):
    proj = config["project"]
    evl = config["evaluate"]
    mutable = ", ".join(proj.get("mutable_paths", []))
    protected = ", ".join(proj.get("protected_paths", []))

    gate_info = []
    if "build" in evl.get("gates", []):
        gate_info.append(f"- Build must pass: `{evl.get('build_command', 'build')}`")
    if "test" in evl.get("gates", []):
        gate_info.append(f"- Tests must pass: `{evl.get('test_command', 'test')}`")
    if "lint" in evl.get("gates", []):
        gate_info.append(f"- Lint must pass: `{evl.get('lint_command', 'lint')}`")
    if "benchmark" in evl.get("gates", []):
        gate_info.append(f"- Metric must improve ({proj.get('metric_direction', 'higher')} is better)")

    prompt = f"""# Implementation Phase — {proj["name"]}

You are the **Implementation Agent** for **{proj["name"]}**.

## Context
- Read `session_plan/assessment.md` for current state
- Read `session_plan/tasks.md` for your task list
- Read `memory/active_context.md` for past learnings

## Your Job
Implement the NEXT unfinished task from the plan. Make focused, minimal changes.

## Allowed Modifications
- Modify files ONLY in: {mutable}
- NEVER touch: {protected}

## Verification Gates
Your changes must pass ALL of these:
{chr(10).join(gate_info)}

## Rules
1. Make the MINIMUM changes needed to accomplish the task
2. Run verification commands after making changes
3. If a test fails, fix it — don't delete the test
4. Commit your changes with a descriptive message
5. If you realize the task is too large, implement the most impactful subset
6. NEVER modify protected files under any circumstances

## Safety
- Always check your changes with `git diff` before committing
- If unsure about a change, prefer the safer option
- Document non-obvious decisions in code comments
"""
    path = os.path.join(output_dir, "scripts", "implement.prompt.md")
    with open(path, "w") as f:
        f.write(prompt)
    return path


def generate_evaluate_prompt(config: dict, output_dir: str):
    evl = config["evaluate"]
    proj = config["project"]

    custom_prompt = evl.get("evaluator_prompt", "")

    prompt = f"""# Evaluation Phase — {proj["name"]}

You are the **Evaluator Agent** for **{proj["name"]}**. Your job is to review recent changes
and determine whether they should be KEPT or ROLLED BACK.

## Review Process

1. Run `git diff HEAD~1 HEAD` to see the changes
2. Run `git log --oneline -5` for context
3. Check the task description in `session_plan/tasks.md`
4. Verify:
   - Changes match the task description
   - No security vulnerabilities introduced
   - No obvious bugs
   - Code quality is acceptable
   - Protected files are untouched

{f"## Custom Criteria{chr(10)}{custom_prompt}" if custom_prompt else ""}

## Output

Respond with exactly one of:
- `PASS` — Changes are good, keep them
- `FAIL: [reason]` — Changes should be rolled back, with explanation

## Rules
- Don't fail for minor style preferences
- Focus on correctness and safety
- Be concise in your reasoning
"""
    path = os.path.join(output_dir, "scripts", "evaluate.prompt.md")
    with open(path, "w") as f:
        f.write(prompt)
    return path


def generate_github_actions(config: dict, output_dir: str):
    loop = config["loop"]
    agent = config["agent"]

    if not loop.get("ci_cd", False):
        return None

    cron_expr = loop.get("cron_expression", "0 */8 * * *")

    workflow = f"""name: Auto-Evolve
on:
  schedule:
    - cron: '{cron_expr}'
  workflow_dispatch:

permissions:
  contents: write
  issues: read

jobs:
  evolve:
    runs-on: ubuntu-latest
    timeout-minutes: {max(loop.get("time_budget_per_cycle", 1800) // 60 + 10, 30)}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          token: ${{{{ secrets.GITHUB_TOKEN }}}}

      - name: Configure git
        run: |
          git config user.name "auto-evolve[bot]"
          git config user.email "auto-evolve[bot]@users.noreply.github.com"

      - name: Run evolution
        env:
          ANTHROPIC_API_KEY: ${{{{ secrets.ANTHROPIC_API_KEY }}}}
        run: |
          chmod +x scripts/evolve.sh
          ./scripts/evolve.sh

      - name: Push changes
        run: |
          git push origin HEAD
"""
    path = os.path.join(output_dir, ".github", "workflows", "evolve.yml")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(workflow)
    return path


def generate_memory_structure(config: dict, output_dir: str):
    mem = config["memory"]
    mem_dir = os.path.join(output_dir, "memory")
    os.makedirs(mem_dir, exist_ok=True)

    # Learnings file
    learnings = mem.get("learnings_file", "memory/learnings.jsonl")
    lpath = os.path.join(output_dir, learnings)
    os.makedirs(os.path.dirname(lpath), exist_ok=True)
    Path(lpath).touch()

    # Metrics file
    metrics = mem.get("metrics_file", "memory/metrics.tsv")
    mpath = os.path.join(output_dir, metrics)
    os.makedirs(os.path.dirname(mpath), exist_ok=True)
    cols = mem.get("metrics_columns", ["timestamp", "commit", "metric", "status", "description"])
    with open(mpath, "w") as f:
        f.write("\t".join(cols) + "\n")

    # Context file
    context = mem.get("context_file", "memory/active_context.md")
    cpath = os.path.join(output_dir, context)
    os.makedirs(os.path.dirname(cpath), exist_ok=True)
    with open(cpath, "w") as f:
        f.write(f"# Evolution Context\n\nInitialized {datetime.now().isoformat()}\n\nNo learnings yet.\n")

    # Session plan dir
    os.makedirs(os.path.join(output_dir, "session_plan"), exist_ok=True)

    return mem_dir


def generate_evolution_doc(config: dict, output_dir: str):
    proj = config["project"]
    prop = config["propose"]
    evl = config["evaluate"]
    rb = config["rollback"]
    mem = config["memory"]
    agent = config["agent"]
    loop = config["loop"]

    doc = f"""# EVOLUTION.md — {proj["name"]} Self-Evolution System

> Auto-generated by [auto-evolve skill](https://github.com/yologdev/yoyo-evolve)

## Overview

This project has been configured for **autonomous self-evolution**. An AI agent
periodically analyzes the codebase, proposes improvements, implements them, and
evaluates the results — keeping successful changes and rolling back failures.

## How It Works

```
Assess → Plan → Implement → Evaluate → Keep/Rollback → Learn → Repeat
```

### Configuration Summary

| Dimension | Value |
|-----------|-------|
| Goal | {proj.get("goal", "improvement")} |
| Primary Metric | {proj.get("metric", "test_pass_rate")} |
| Propose Strategy | {prop.get("strategy", "assessment-first")} |
| Tasks per Cycle | {prop.get("tasks_per_cycle", 3)} |
| Evaluation Gates | {", ".join(evl.get("gates", ["build", "test"]))} |
| Fix Attempts (build) | {evl.get("fix_attempts_build", 5)} |
| Fix Attempts (eval) | {evl.get("fix_attempts_eval", 3)} |
| Rollback Strategy | {rb.get("strategy", "git-reset")} |
| Circuit Breaker | {rb.get("max_consecutive_failures", 5)} failures |
| Memory Architecture | {mem.get("architecture", "hybrid")} |
| Agent Model | {agent.get("model", "claude-sonnet-4-20250514")} |
| Schedule | {loop.get("schedule", "cron")} |
| Max Cycles | {loop.get("max_cycles", 10)} |
| Time Budget | {loop.get("time_budget_per_cycle", 1800)}s per cycle |

### Mutable Paths
{chr(10).join(f"- `{p}`" for p in proj.get("mutable_paths", []))}

### Protected Paths (NEVER modified)
{chr(10).join(f"- `{p}`" for p in proj.get("protected_paths", []))}

## Running

### Manual
```bash
./scripts/evolve.sh
```

### Via CI/CD
{"The GitHub Actions workflow at `.github/workflows/evolve.yml` runs automatically." if loop.get("ci_cd") else "CI/CD not configured. Set `loop.ci_cd: true` in `evolve.config.yaml` to enable."}

## Monitoring

### Metrics
Check `{mem.get("metrics_file", "memory/metrics.tsv")}` for experiment history.

### Learnings
Check `{mem.get("learnings_file", "memory/learnings.jsonl")}` for accumulated learnings.

### Active Context
The synthesized context at `{mem.get("context_file", "memory/active_context.md")}` shows
what the agent "remembers" from past evolution cycles.

## Customization

Edit `evolve.config.yaml` to adjust any parameter. Key tunables:
- `propose.tasks_per_cycle` — More tasks = more changes per run, but higher risk
- `evaluate.fix_attempts_*` — More retries = more tolerant, but slower
- `rollback.max_consecutive_failures` — Circuit breaker threshold
- `loop.time_budget_per_cycle` — How long each cycle can run
- `memory.synthesis_frequency` — How often to compress learnings

## Agent Prompts

The agent prompts in `scripts/*.prompt.md` define the agent's behavior at each phase.
Modify these to change how the agent assesses, plans, implements, and evaluates.
"""
    path = os.path.join(output_dir, "EVOLUTION.md")
    with open(path, "w") as f:
        f.write(doc)
    return path


def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_evolve.py <config.yaml> [output_dir]")
        sys.exit(1)

    config_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "."

    config = load_config(config_path)

    print(f"Generating evolution system for: {config['project']['name']}")
    print(f"Output directory: {output_dir}")

    files = []
    files.append(generate_evolve_sh(config, output_dir))
    files.append(generate_assess_prompt(config, output_dir))
    files.append(generate_plan_prompt(config, output_dir))
    files.append(generate_implement_prompt(config, output_dir))
    files.append(generate_evaluate_prompt(config, output_dir))
    files.append(generate_evolution_doc(config, output_dir))

    gh = generate_github_actions(config, output_dir)
    if gh:
        files.append(gh)

    generate_memory_structure(config, output_dir)

    # Copy config to output
    import shutil
    config_dest = os.path.join(output_dir, "evolve.config.yaml")
    if os.path.abspath(config_path) != os.path.abspath(config_dest):
        shutil.copy2(config_path, config_dest)
    files.append(config_dest)

    print("\nGenerated files:")
    for f in files:
        if f:
            print(f"  ✓ {f}")

    print(f"\nTo start evolving: cd {output_dir} && ./scripts/evolve.sh")


if __name__ == "__main__":
    main()
