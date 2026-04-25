# Getting Started

This guide gets `g-compute` from a fresh checkout to a verified local dry-run, then points at the remaining manual setup for real Colab runs.

## 1. Check The Repo

From the repo root:

```bash
./gcompute setup
```

This writes `.gcompute/config.json` and checks the local tools the loop depends on:

- Python and `uv`;
- `git` identity;
- GitHub CLI `gh`;
- `ccc`;
- Chromium;
- GitHub authentication.

At the moment, `gh auth` may be the only failing check. Fix it with:

```bash
gh auth login -h github.com
```

Then rerun:

```bash
./gcompute setup
```

## 2. Use The Local Python Environment

This repo has a local `.venv` with PyTorch installed. Use it for training/model checks:

```bash
.venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python -m gcompute_experiment.train --model team_moe --steps 1 --json
```

If `.venv` is missing or you want to rebuild it:

```bash
UV_CACHE_DIR=/tmp/uv-cache uv venv --python 3.12 .venv
UV_CACHE_DIR=/tmp/uv-cache uv pip install --python .venv/bin/python -e '.[train,dev]'
```

The system Python can still run most tests:

```bash
pytest -q
```

The PyTorch-specific test is skipped when system Python does not have PyTorch.

## 3. Verify The Local Orchestration

Run the local checks before spending Colab time:

```bash
python3 -m compileall -q src tests
./gcompute run-colab verifysha --dry-run
./gcompute loop --dry-run --max-cycles 1
```

Dry-runs generate ignored runtime files under `experiments/` and update `LOOP_DIGEST.md`. If you are preparing a clean commit, reset the digest text and remove generated notebooks/ledger files.

## 4. Set Up GitHub Sync

Real Colab runs need a private GitHub remote so Colab can check out the exact candidate commit.

Recommended path:

```bash
gh repo create g-compute --private --source=. --remote=origin --push
```

If a remote already exists, verify it:

```bash
git remote -v
```

## 5. Set Up Colab

Consumer Colab is browser-driven in this project. Before the first real run:

1. Install Playwright if it is not installed:

   ```bash
   UV_CACHE_DIR=/tmp/uv-cache uv pip install --python .venv/bin/python -e '.[colab]'
   .venv/bin/playwright install chromium
   ```

2. Open Colab once in the configured browser profile and log in.
3. Confirm your Colab account has the compute credits you want to spend.

The current browser runner is intentionally conservative: it prepares the notebook and uses a persistent browser profile, but real Colab execution may still require manual interaction.

## 6. Run The Loop

After setup, start with one cycle:

```bash
./gcompute loop --max-cycles 1
```

The loop will:

- create a branch like `experiment/cycle-1`;
- launch a fresh coding agent through `ccc`;
- commit the candidate;
- prepare/run the Colab notebook for that exact SHA;
- append a row to `experiments/ledger.jsonl`;
- update `LOOP_DIGEST.md`;
- preserve failed or abandoned branches for later inspection.

Inspect experiment history with:

```bash
./gcompute ledger
./gcompute branches
git branch --list 'experiment/*'
```

## 7. Where State Lives

- `GOAL.md`: stable research goal and architecture envelope.
- `LOOP_DIGEST.md`: rolling memory passed to fresh LLM runs.
- `experiments/ledger.jsonl`: append-only run log, ignored by git.
- `experiments/best.json`: current best record by GPU class, ignored by git.
- `experiments/notebooks/`: generated Colab notebooks, ignored by git.
- `experiment/cycle-N` branches: preserved candidate histories.

Do not delete failed experiment branches unless you intentionally want to prune history.

