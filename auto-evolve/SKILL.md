---
name: auto-evolve
description: >
  Transform any project into a self-evolving system with autonomous improvement loops.
  Use this skill when users want to: (1) Make a project self-improving/self-evolving,
  (2) Set up autonomous code evolution pipelines, (3) Create auto-research or auto-optimization loops,
  (4) Add "evolve" capabilities to an existing codebase. Triggers on keywords: evolve, self-improve,
  auto-evolve, autonomous improvement, evolution loop, self-evolving, auto-research, auto-optimize.
  The skill conducts an interactive questionnaire to understand the project and generates a complete
  evolution configuration including: rollback strategy, proposal/evaluation mechanisms, memory system,
  agent prompts, loop parameters, and CI/CD integration.
---

# Auto-Evolve Skill

Generate a complete self-evolution system for any project, based on patterns extracted from
[yoyo-evolve](https://github.com/yologdev/yoyo-evolve) and [autoresearch](https://github.com/karpathy/autoresearch).

## Core Concept

A self-evolving project has an **autonomous improvement loop**:

```
┌─────────┐    ┌──────────┐    ┌─────────┐    ┌──────────┐
│ Assess   │───▶│ Propose  │───▶│ Execute │───▶│ Evaluate │
│ (Memory) │    │ (Plan)   │    │ (Apply) │    │ (Score)  │
└─────────┘    └──────────┘    └─────────┘    └──────────┘
     ▲                                              │
     │         ┌──────────┐    ┌─────────┐          │
     └─────────│ Remember │◀───│ Decide  │◀─────────┘
               │ (Learn)  │    │Keep/Roll│
               └──────────┘    └─────────┘
```

## Workflow: Interactive Questionnaire

When invoked, guide the user through **7 dimensions** to fully define their evolution system.
Ask questions ONE DIMENSION AT A TIME. After each dimension, summarize the user's choices
and confirm before moving on. Use sensible defaults when the user is unsure.

### Dimension 1: Project Identity & Scope

Ask the user:
- **What project** are we evolving? (repo path / URL / description)
- **What is the evolution goal?** Examples:
  - Code quality improvement (like yoyo-evolve)
  - Metric optimization (like autoresearch optimizing val_bpb)
  - Feature development
  - Performance tuning
  - Prompt/config optimization
- **What files are MUTABLE** (agent can modify)?
- **What files are PROTECTED** (never touch)? Suggest: CI configs, core identity, evolution scripts themselves
- **What is the primary metric** to optimize? (test pass rate / benchmark score / eval metric / human review)

Defaults:
- Mutable: `src/`, `lib/`, `train.py` (project-dependent)
- Protected: `.github/`, `evolve.sh`, `IDENTITY.md`, core configs
- Metric: test pass rate + build success

### Dimension 2: Propose Mechanism

Ask the user:
- **How should improvements be proposed?**
  - `assessment-first` (yoyo-evolve style): Agent assesses codebase, reads issues/backlog, then plans tasks
  - `hypothesis-driven` (autoresearch style): Agent proposes hypotheses, modifies code to test them
  - `issue-driven`: Agent picks from a backlog of issues/TODOs
  - `metric-chasing`: Agent analyzes current metrics, proposes changes to improve them
  - `hybrid`: Combine multiple strategies
- **How many tasks per cycle?** (default: 3, autoresearch: 1, yoyo: 3)
- **Task sizing constraints?** (max files per task, max time per task)
- **Should the agent research competitors/alternatives?** (yoyo-evolve does this)

Defaults:
- Strategy: `assessment-first`
- Tasks per cycle: 3
- Max files per task: 5
- Max time per task: 20 minutes

### Dimension 3: Evaluation & Scoring

Ask the user:
- **What evaluation gates must pass?** Pick all that apply:
  - `build`: Code compiles / no syntax errors
  - `test`: Test suite passes
  - `lint`: Linting passes
  - `benchmark`: Metric improves over baseline
  - `evaluator-agent`: Separate LLM reviews the change
  - `human-review`: Requires human approval
- **Scoring formula?** How to combine multiple signals into keep/discard decision
- **How many fix attempts** before rollback? (yoyo: 10 build + 9 eval, autoresearch: 0)
- **Evaluator agent prompt** (if using evaluator-agent gate)

Defaults:
- Gates: `build` + `test`
- Fix attempts: 5 (build) + 3 (evaluator)
- Scoring: All gates must pass = keep; any fail after retries = rollback

### Dimension 4: Rollback & Safety

Ask the user:
- **Rollback strategy:**
  - `git-reset` (autoresearch style): Hard reset to pre-change commit
  - `git-revert`: Create revert commit (preserves history)
  - `checkpoint-restart` (yoyo style): Save state, retry with context
- **Protected files list** (files the agent must NEVER modify)
- **Max consecutive failures** before pausing evolution (circuit breaker)
- **Should failed attempts be logged?** (for learning)

Defaults:
- Strategy: `git-reset` with checkpoint-restart fallback
- Circuit breaker: 5 consecutive failures → pause
- Log failures: yes (to memory)

### Dimension 5: Memory & Learning

Ask the user:
- **Memory architecture:**
  - `jsonl-archive` (yoyo style): Append-only JSONL + periodic synthesis
  - `results-log` (autoresearch style): Simple TSV of experiment results
  - `structured-db`: SQLite database of attempts
  - `hybrid`: JSONL for learnings + TSV for metrics
- **What should be remembered?**
  - Successful changes and why they worked
  - Failed attempts and why they failed
  - Performance metrics over time
  - Patterns discovered
- **Memory synthesis frequency?** (yoyo: daily, autoresearch: never)
- **Context window budget for memory?** (how much of the prompt to dedicate to history)

Defaults:
- Architecture: `hybrid` (JSONL learnings + TSV metrics)
- Remember: all of the above
- Synthesis: every 5 cycles
- Context budget: 2000 tokens

### Dimension 6: Agent & Execution

Ask the user:
- **What agent/LLM to use?** (Claude, GPT-4, Codex, local LLM, custom agent)
- **How to invoke the agent?** (CLI command, API call, MCP, Claude Code)
- **Agent system prompt** — or let the skill generate one based on project context
- **Thinking level** for the agent? (off / low / medium / high)
- **Timeout per phase?** (assessment, planning, implementation, evaluation)
- **Should the agent have internet access?** (for research)
- **Tool permissions** — what commands can the agent run?

Defaults:
- Agent: Claude (claude-sonnet-4-20250514)
- Invoke: Claude Code CLI (`claude -p`)
- Thinking: medium
- Timeouts: assess=10min, plan=10min, implement=20min, eval=5min
- Internet: yes (for research)
- Permissions: read/write project files, run build/test commands

### Dimension 7: Loop & Scheduling

Ask the user:
- **How often should evolution run?**
  - `cron`: Fixed schedule (e.g., every 8 hours like yoyo)
  - `continuous`: Non-stop loop (like autoresearch overnight)
  - `manual`: User triggers each cycle
  - `event-driven`: On push, on issue creation, etc.
- **Max cycles per session?** (0 = unlimited)
- **Time budget per cycle?** (autoresearch: 5 min, yoyo: ~2 hours)
- **Stopping conditions?** (metric plateau, max cycles, time limit)
- **Should it run on CI/CD?** (GitHub Actions, etc.)

Defaults:
- Schedule: `cron` every 8 hours
- Max cycles: 10 per session
- Time budget: 30 min per cycle
- Stop: metric plateau for 3 cycles OR max cycles reached
- CI/CD: Generate GitHub Actions workflow

## Output Generation

After completing the questionnaire, generate the following files:

### 1. `evolve.config.yaml` — Central configuration
All user choices serialized as YAML. The evolution scripts read this config.

### 2. `scripts/evolve.sh` — Main evolution loop
Bash script that orchestrates the full cycle. Structure:

```bash
#!/bin/bash
# Auto-Evolve Pipeline — generated by auto-evolve skill
# Config: evolve.config.yaml

# Phase A: Assess & Plan
# Phase B: Execute tasks (with rollback)
# Phase C: Evaluate & Learn
# Phase D: Commit & Report
```

### 3. `scripts/assess.prompt.md` — Assessment agent prompt
Prompt for the assessment phase, customized to the project.

### 4. `scripts/plan.prompt.md` — Planning agent prompt
Prompt for task planning, including prioritization rules.

### 5. `scripts/implement.prompt.md` — Implementation agent prompt
Prompt for executing changes, including safety rules and tool permissions.

### 6. `scripts/evaluate.prompt.md` — Evaluator agent prompt
Prompt for reviewing changes, including acceptance criteria.

### 7. `memory/` — Memory directory structure
- `learnings.jsonl` — Empty, ready for append
- `metrics.tsv` — Header row for experiment tracking
- `active_context.md` — Initial empty context file

### 8. `.github/workflows/evolve.yml` — CI/CD integration (if requested)
GitHub Actions workflow for scheduled evolution.

### 9. `EVOLUTION.md` — Documentation
Human-readable doc explaining the evolution system, how to configure it, and how to monitor it.

## Key Principles from Source Projects

### From yoyo-evolve:
- **Multi-phase pipeline** (Assess → Plan → Implement → Evaluate → Learn)
- **Protected files guard** — never modify critical infrastructure
- **Fix loops** with bounded retries before rollback
- **Two-layer memory** — raw archives + synthesized context
- **Checkpoint-restart** for long-running tasks
- **Evaluator agent** as quality gate
- **Identity preservation** — maintain project identity across evolution

### From autoresearch:
- **Fixed evaluation metric** — consistent comparison baseline
- **Fixed time budget** — level playing field per experiment
- **Simple git-based rollback** — commit before, reset on failure
- **Minimal moving parts** — only modify what matters (train.py)
- **Results log** — TSV tracking all experiments with keep/discard/crash status
- **Autonomous loop** — run overnight, review results in the morning

### Synthesized Best Practices:
1. **Separate mutable from immutable** — clearly define what can change
2. **Always commit before experimenting** — enables clean rollback
3. **Bounded retries** — don't infinite-loop on failures
4. **Learn from failures** — log why things failed, not just that they failed
5. **Circuit breaker** — pause after consecutive failures
6. **Time-box everything** — prevent runaway processes
7. **Memory synthesis** — compress history to stay within context limits
8. **Metric-driven decisions** — keep = improved, discard = didn't improve

## File References

- Detailed mechanism analysis: `references/mechanism-analysis.md`
- Example configs for common project types: `references/example-configs.md`
- Agent prompt templates: `scripts/*.prompt.md` (generated per project)
