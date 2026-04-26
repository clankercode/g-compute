# g-compute

`g-compute` is a local AutoResearch harness for iterating on a tiny team-MoE language model with consumer Google Colab.

The loop is intentionally artifact-driven: it first checkpoints the current repo state into git, then each cycle starts a fresh coding agent through `ccc`, gives it the goal, digest, and ledger, commits a candidate in an isolated worktree, runs the exact SHA in Colab, records the result, and keeps only confirmed improvements.

## Current shape

- Start with [GETTING_STARTED.md](GETTING_STARTED.md), or run `./gcompute doctor` for the quickest local readiness check.
- `gcompute setup` probes local prerequisites and writes a local config.
- `gcompute loop --dry-run` exercises the local orchestration without spending Colab time.
- `gcompute notebook --sha <sha>` writes the Colab notebook used by the browser runner.
- `gcompute run-colab <sha> --dry-run` validates notebook generation.
- `gcompute branches` shows preserved `experiment/*` branches with their ledger status.
- `python -m gcompute_experiment.train --model team_moe --steps 5` runs a tiny CPU smoke training loop when PyTorch is installed.

The real Colab path uses Playwright with a persistent browser profile anchored at `.gcompute/chromium-profile`. Consumer Colab has no stable official execution API, so the runner opens the pushed GitHub notebook, triggers run-all, waits for the result marker, leaves the browser open for monitoring, and stores captured page/log text under `experiments/colab-results/`.

Every autonomous candidate uses a named branch such as `experiment/cycle-12`. Failed and abandoned branches are intentionally kept so the research history can be inspected later alongside `experiments/ledger.jsonl`.

## Research invariant

The starting architecture is a pool-selected team-MoE:

- one team is selected per sequence;
- each team starts as 3 worker experts plus 1 judge;
- workers exchange continuous messages for two deliberation rounds;
- the judge fuses final worker states for next-token prediction.

The hill-climber may change the architecture within this envelope, but must preserve pool-selected workers, at least one judge, and message-passing deliberation.
