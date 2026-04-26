# AGENTS.md

Guidance for coding agents working in this repo.

## Project Purpose

`g-compute` is a local AutoResearch harness for tiny team-MoE experiments on consumer Google Colab.

The core loop:

1. Start from the current best git commit.
2. If the repo is dirty, commit the current state as a checkpoint.
3. Launch a fresh coding agent through `ccc`.
4. Let it edit only the experiment surface.
5. Commit the candidate on a preserved `experiment/cycle-N` branch.
6. Run the exact commit in Colab.
7. Append a ledger row with git refs, metrics, and decision.
8. Keep confirmed winners and preserve failed or abandoned branches for later inspection.

## Important Files

- `GOAL.md`: stable research goal and allowed architecture envelope.
- `LOOP_DIGEST.md`: rolling memory passed to fresh LLM runs.
- `src/gcompute/loop.py`: autonomous loop orchestration.
- `src/gcompute/ccc_runner.py`: prompt construction and `ccc` invocation.
- `src/gcompute/gitops.py`: git/worktree/branch helpers.
- `src/gcompute/ledger.py`: append-only experiment records.
- `src/gcompute/colab.py`: Colab runner and result parsing.
- `src/gcompute/notebook.py`: generated notebook contract.
- `src/gcompute_experiment/`: editable experiment/model/training surface.
- `experiments/README.md`: runtime artifact layout.
- `experiments/colab-results/`: ignored captured Colab page/log text for debugging failed online runs.

## Edit Boundaries

Autonomous hill-climber cycles may edit:

- `src/gcompute_experiment/**`
- experiment configs when added later
- documentation describing the current experiment hypothesis

Autonomous hill-climber cycles must not edit:

- setup/auth/billing code
- Colab browser runner
- git safety code
- ledger schema/migrations
- `GOAL.md` invariants

Human-directed implementation work may edit anything needed, but keep tests and docs in sync.

## Git And Experiment History

- Real experiment cycles should create branches named `experiment/cycle-N`.
- Do not delete failed or abandoned experiment branches unless explicitly asked.
- Ledger rows must include `branch`, `base_sha`, candidate `sha`, status, decision, metrics, and interpretation.
- Runtime files under `experiments/ledger.jsonl`, `experiments/best.json`, generated notebooks, and `experiments/colab-results/` are ignored by git.
- Use `./gcompute branches` to inspect preserved experiment branches with ledger status.
- Use the dedicated tmux session named `g-compute` for monitored long-running loop attempts.
- Do not leave uncommitted repo state before a loop. `./gcompute loop` should checkpoint it automatically with `chore: checkpoint before autonomous loop`.

## Testing Expectations

Run the strongest local checks available:

```bash
pytest -q
python3 -m compileall -q src tests
./gcompute run-colab verifysha --dry-run
./gcompute loop --dry-run --max-cycles 1
./gcompute doctor
```

If PyTorch is installed in `.venv`, also run:

```bash
.venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python -m gcompute_experiment.train --model team_moe --steps 1 --json
```

The real Colab path cannot be fully verified without browser login, GitHub auth, and compute credits. Report that honestly.

## Known Footguns

- Default system Python may be newer than PyTorch supports. `./gcompute` auto-selects `.venv/bin/python` when `.venv` exists.
- `gh auth status` is currently expected to fail until the user reauthenticates.
- Real Colab cycles push `experiment/cycle-N` before opening the GitHub-backed notebook. Without GitHub auth or a remote, the loop should fail before spending Colab time.
- The browser stays open by default (`keep_browser_open = true`) so the latest Colab run can be monitored.
- Private Colab clones need a Colab secret named `GITHUB_TOKEN`; never write that token into repo files.
- Consumer Colab has no stable official execution API. Keep browser automation defensive and checkpointable. Prefer system Chromium through Playwright instead of requiring a bundled browser download.
- Do not compare validation losses across different GPU classes as if they were identical experiments.
- Do not let a long-lived LLM chat become experiment memory. Use `GOAL.md`, `LOOP_DIGEST.md`, and the ledger.
- Never hardcode secrets, API keys, Colab cookies, or GitHub tokens.
