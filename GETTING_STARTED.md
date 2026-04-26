# Getting Started

Your short list before handing the first monitored run to Codex.

## You Do

1. Authenticate GitHub:

   ```bash
   gh auth login -h github.com
   ```

2. Create or verify the private remote:

   ```bash
   git remote -v
   ```

   If no remote exists:

   ```bash
   gh repo create g-compute --private --source=. --remote=origin --push
   ```

3. Run the readiness check:

   ```bash
   ./gcompute doctor
   ```

4. If `doctor` says Playwright is missing:

   ```bash
   UV_CACHE_DIR=/tmp/uv-cache uv pip install --python .venv/bin/python -e '.[colab]'
   ```

5. Log into Colab once in the browser profile when prompted during the first real run.

6. For a private repo, add a Colab secret named `GITHUB_TOKEN` with read access to this repo. The generated notebook reads it with `google.colab.userdata`.

`./gcompute` automatically uses `.venv/bin/python` when `.venv` exists.

## Then Hand Over

Tell Codex: “run one monitored cycle.”

I’ll run:

```bash
./gcompute doctor
tmux new-session -d -s g-compute -c "$PWD" './gcompute loop --max-cycles 1'
./gcompute ledger
./gcompute branches
```

I’ll watch that:

- any dirty repo state gets checkpointed before the loop starts;
- `ccc` only edits the experiment surface;
- a branch like `experiment/cycle-1` is preserved;
- the candidate commit is available to Colab;
- Colab emits parseable JSON metrics;
- the browser stays open for monitoring;
- `experiments/colab-results/` gets captured page/log text for each run;
- `experiments/ledger.jsonl` records branch, base SHA, candidate SHA, status, decision, metrics, and interpretation;
- `LOOP_DIGEST.md` updates cleanly.

## Where History Lives

- `experiments/ledger.jsonl`: ignored append-only run log.
- `experiments/best.json`: ignored best-by-GPU summary.
- `experiments/colab-results/`: ignored captured online run text.
- `experiment/cycle-N`: preserved candidate branches, including failed or abandoned attempts.
- `GOAL.md` and `LOOP_DIGEST.md`: the stable goal and rolling memory for fresh LLM runs.
