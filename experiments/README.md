# Experiments

Runtime state lives here:

- `ledger.jsonl`: append-only local trial ledger;
- `best.json`: current best record by GPU class;
- `notebooks/`: generated Colab notebooks;
- `worktrees/`: isolated candidate worktrees;
- `colab-results/`: optional downloaded run artifacts.

Generated runtime files are ignored by git. Commit curated summaries or copied result snapshots separately when they become part of the research record.

Autonomous runs also keep git branches named `experiment/cycle-N`. The ledger links each trial to its branch, base commit, candidate commit, metrics, and decision so failed or abandoned branches remain viewable.
