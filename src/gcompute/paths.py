from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    root: Path

    @property
    def config_file(self) -> Path:
        return self.root / ".gcompute" / "config.json"

    @property
    def state_dir(self) -> Path:
        return self.root / ".gcompute"

    @property
    def experiments_dir(self) -> Path:
        return self.root / "experiments"

    @property
    def ledger_file(self) -> Path:
        return self.experiments_dir / "ledger.jsonl"

    @property
    def best_file(self) -> Path:
        return self.experiments_dir / "best.json"

    @property
    def notebooks_dir(self) -> Path:
        return self.experiments_dir / "notebooks"

    @property
    def worktrees_dir(self) -> Path:
        return self.experiments_dir / "worktrees"

    @property
    def colab_results_dir(self) -> Path:
        return self.experiments_dir / "colab-results"

    @property
    def goal_file(self) -> Path:
        return self.root / "GOAL.md"

    @property
    def digest_file(self) -> Path:
        return self.root / "LOOP_DIGEST.md"


def find_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists() or (candidate / "pyproject.toml").exists():
            return candidate
    return current


def ensure_dirs(paths: ProjectPaths) -> None:
    for path in (
        paths.state_dir,
        paths.experiments_dir,
        paths.notebooks_dir,
        paths.worktrees_dir,
        paths.colab_results_dir,
    ):
        path.mkdir(parents=True, exist_ok=True)
