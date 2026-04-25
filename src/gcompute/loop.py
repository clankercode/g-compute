from __future__ import annotations

import json
from pathlib import Path

from gcompute.ccc_runner import build_prompt, run_ccc
from gcompute.colab import run_colab
from gcompute.config import LoopConfig
from gcompute.digest import update_digest
from gcompute.gitops import GitError, commit_all, create_branch_worktree, current_sha, ensure_clean_for_loop, remove_worktree
from gcompute.ledger import Ledger, TrialRecord, write_best_file
from gcompute.paths import ProjectPaths, ensure_dirs


def ledger_tail(path: Path, lines: int = 20) -> str:
    if not path.exists():
        return "No ledger rows yet."
    rows = path.read_text().splitlines()
    return "\n".join(rows[-lines:])


def read_text_or_empty(path: Path) -> str:
    return path.read_text() if path.exists() else ""


def run_loop(paths: ProjectPaths, config: LoopConfig, dry_run: bool = False, max_cycles: int | None = None) -> int:
    ensure_dirs(paths)
    ledger = Ledger(paths.ledger_file)
    cycle_limit = max_cycles if max_cycles is not None else config.max_cycles
    if cycle_limit is None:
        cycle_limit = 1 if dry_run else 1000000

    if not dry_run:
        ensure_clean_for_loop(paths.root)

    for _ in range(cycle_limit):
        cycle = ledger.next_cycle()
        base_sha = current_sha(paths.root)
        worktree = paths.worktrees_dir / f"cycle-{cycle}"
        branch = f"experiment/cycle-{cycle}"
        hypothesis = "Fresh ccc candidate" if not dry_run else "Dry-run orchestration smoke"
        sha = base_sha
        status = "dry-run" if dry_run else "pending"
        interpretation = ""
        colab_result = None

        try:
            if dry_run:
                colab_result = run_colab(paths, config, base_sha, dry_run=True)
                interpretation = f"Prepared notebook {colab_result.metrics['notebook']}"
            else:
                create_branch_worktree(paths.root, worktree, branch, base_sha)
                prompt = build_prompt(
                    read_text_or_empty(paths.goal_file),
                    read_text_or_empty(paths.digest_file),
                    ledger_tail(paths.ledger_file),
                )
                ccc_result = run_ccc(config, prompt, worktree)
                if ccc_result.returncode != 0:
                    raise GitError(ccc_result.output)
                sha = commit_all(worktree, f"experiment: cycle {cycle}")
                colab_result = run_colab(ProjectPaths(worktree), config, sha, dry_run=False)
                status = colab_result.status
                interpretation = "Colab run completed."
        except Exception as exc:
            status = "failed"
            interpretation = str(exc)
        finally:
            if worktree.exists():
                remove_worktree(paths.root, worktree)

        record = TrialRecord(
            cycle=cycle,
            sha=sha,
            status=status,
            hypothesis=hypothesis,
            branch="" if dry_run else branch,
            base_sha=base_sha,
            gpu_class=str(colab_result.metrics.get("gpu_class", colab_result.metrics.get("device", "unknown")))
            if colab_result
            else "unknown",
            val_loss=colab_result.metrics.get("val_loss") if colab_result else None,
            perplexity=colab_result.metrics.get("perplexity") if colab_result else None,
            seed=colab_result.metrics.get("seed") if colab_result else None,
            runtime_seconds=colab_result.metrics.get("runtime_seconds") if colab_result else None,
            decision="observe" if dry_run else status,
            interpretation=interpretation,
            metrics=colab_result.metrics if colab_result else {"dry_run": dry_run},
        )
        ledger.append(record)
        records = ledger.read()
        update_digest(paths.digest_file, records)
        write_best_file(paths.best_file, ledger.best_by_gpu())
        print(json.dumps(record.__dict__, indent=2, sort_keys=True))

    return 0
