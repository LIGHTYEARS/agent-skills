# Evolution Mechanism Analysis — Source Projects

## yoyo-evolve: Self-Evolving Coding Agent

### Architecture
- Rust-based CLI agent with 3-phase evolution pipeline
- Runs on ~8-hour cron cycle via GitHub Actions
- Phases: A (Assess+Plan) → B (Implement per-task) → C (Wrap-up+Learn)

### Evolution Pipeline (scripts/evolve.sh)

#### Phase A: Assessment + Planning
1. **Assessment Agent** (timeout: 600s)
   - Reads entire codebase, recent journal entries, memory files
   - Runs self-tests (cargo build + cargo test)
   - Analyzes evolution history via GitHub Actions API
   - Researches competitors
   - Writes `session_plan/assessment.md`

2. **Planning Agent** (timeout: 600s)
   - Reads assessment + GitHub issues (labeled: agent-input, agent-self, agent-help-wanted)
   - Writes task files: `session_plan/task_01.md`, `task_02.md`, etc.
   - Max 3 tasks per session, max 3 files per task, <20 min each

#### Phase B: Implementation (per task)
1. Save git state (commit hash) as rollback point
2. Run implementation agent with task prompt
3. Verification gates (sequential):
   - Protected files check (IDENTITY.md, evolve.sh, etc.)
   - Build + tests (up to 10 fix attempts)
   - Evaluator agent review (up to 9 fix attempts)
4. On all-fail: `git reset --hard` to saved state

#### Phase C: Wrap-Up
1. Journal entry (JOURNAL.md)
2. Learning reflection (learnings.jsonl)
3. Issue responses (GitHub comments)
4. Commit + tag

### Memory System
- **Raw layer**: `memory/learnings.jsonl` (append-only, never compressed)
- **Synthesized layer**: `memory/active_learnings.md` (daily regenerated)
- **Synthesis algorithm**: Time-weighted compression
  - Recent (< 7 days): full detail
  - Medium (7-30 days): condensed
  - Old (> 30 days): themed groups
- **Project memory**: `.yoyo/memory.json` (persistent cross-session notes)

### Evaluation System
- Build must succeed (cargo build)
- Tests must pass (cargo test)
- Clippy warnings resolved
- Evaluator agent judges: does implementation match task description?
- PASS: feature works, tests pass, docs updated
- FAIL: doesn't match description, security issues, obvious bugs

### Protected Files
- `IDENTITY.md` (agent constitution)
- `scripts/evolve.sh` (evolution pipeline itself)
- `skills/core/` (core skill definitions)
- `.github/workflows/` (CI/CD configs)

### Issue Prioritization (highest → lowest)
1. CI failures
2. Capability gaps vs competitors
3. Self-discovered bugs
4. UX friction
5. Human replies to help-wanted issues
6. Agent-self backlog issues
7. Community issues (sponsor priority)
8. Competitive improvements

---

## autoresearch: Autonomous ML Research

### Architecture
- Python-based experiment loop
- Two files: `prepare.py` (fixed) + `train.py` (mutable)
- Agent modifies only `train.py`, evaluates via `prepare.py`
- Fixed 5-minute wall-clock budget per experiment

### Evolution Loop
```
LOOP:
  1. Agent proposes hypothesis
  2. Modifies train.py
  3. Git commit (snapshot)
  4. Run: uv run train.py (~5 min)
  5. Extract val_bpb metric
  6. If improved → keep (advance branch)
     If worse/equal → discard (git reset)
     If crash → log crash, continue
  7. Append to results.tsv
  8. Repeat
```

### Evaluation
- Single metric: `val_bpb` (validation bits per byte)
- Lower is better
- Vocab-size-independent (fair across architectures)
- Fixed evaluation tokens (40 × 524,288 = ~20M tokens)
- Fixed validation shard

### Rollback
- Git commit before each experiment
- `git reset --hard` to pre-experiment commit on failure
- Branch isolation: `autoresearch/<tag>` per experiment series

### Memory
- `results.tsv`: commit, val_bpb, memory_gb, status, description
- Status: `keep` / `discard` / `crash`
- Git history as implicit memory
- No synthesis layer (simple enough to fit in context)

### Configuration
- Fixed: MAX_SEQ_LEN=2048, TIME_BUDGET=300s, EVAL_TOKENS
- Mutable (in train.py): model architecture, optimizer, hyperparameters, training loop

---

## Comparison Matrix

| Dimension | yoyo-evolve | autoresearch |
|-----------|-------------|--------------|
| Language | Rust | Python |
| Complexity | High (multi-agent, multi-phase) | Low (single loop) |
| Cycle time | ~2 hours | ~5 minutes |
| Tasks per cycle | 1-3 | 1 |
| Proposal | Assessment → Plan → Task | Direct hypothesis |
| Evaluation | Build + Test + Evaluator Agent | Single metric (val_bpb) |
| Fix retries | 10 (build) + 9 (eval) | 0 (immediate rollback) |
| Rollback | git reset + checkpoint-restart | git reset |
| Memory | JSONL + synthesized context | results.tsv |
| Protected files | Yes (hardcoded list) | Yes (prepare.py) |
| Scheduling | Cron (8h) | Continuous loop |
| Identity | IDENTITY.md + PERSONALITY.md | program.md |
| Learning | Explicit reflection | Implicit (results log) |

## Synthesized Evolution Framework

### 6 Universal Components

1. **Assess** — Understand current state (codebase, metrics, issues)
2. **Propose** — Generate improvement hypotheses/tasks
3. **Execute** — Apply changes (with safety rails)
4. **Evaluate** — Score changes against baseline
5. **Decide** — Keep (advance) or Rollback (reset)
6. **Learn** — Record outcome for future reference

### 3 Safety Layers

1. **Pre-execution**: Protected files guard, permission checks
2. **During execution**: Timeouts, bounded retries, checkpoint saves
3. **Post-execution**: Git-based rollback, circuit breaker on consecutive failures
