from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


class GitError(RuntimeError):
    pass


@dataclass(frozen=True)
class GitResult:
    stdout: str


def git(args: list[str], cwd: Path, check: bool = True) -> GitResult:
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if check and completed.returncode != 0:
        raise GitError(completed.stdout.strip())
    return GitResult(completed.stdout.strip())


def current_sha(cwd: Path) -> str:
    result = git(["rev-parse", "HEAD"], cwd, check=False)
    return result.stdout if result.stdout and "fatal:" not in result.stdout else "uncommitted"


def short_status(cwd: Path) -> str:
    return git(["status", "--short"], cwd).stdout


def ensure_clean_for_loop(cwd: Path) -> None:
    checkpoint_dirty_tree(cwd, "chore: checkpoint before autonomous loop")
    status = short_status(cwd)
    if status:
        raise GitError("Autonomous loop could not create a clean git checkpoint.\n" + status)


def checkpoint_dirty_tree(cwd: Path, message: str) -> str:
    git(["add", "-A"], cwd)
    if short_status(cwd):
        git(["commit", "-m", message], cwd)
    return current_sha(cwd)


def create_worktree(root: Path, worktree: Path, base_ref: str) -> None:
    if worktree.exists():
        raise GitError(f"worktree already exists: {worktree}")
    git(["worktree", "add", "--detach", str(worktree), base_ref], root)


def create_branch_worktree(root: Path, worktree: Path, branch: str, base_ref: str) -> None:
    if worktree.exists():
        raise GitError(f"worktree already exists: {worktree}")
    git(["worktree", "add", "-b", branch, str(worktree), base_ref], root)


def remove_worktree(root: Path, worktree: Path) -> None:
    git(["worktree", "remove", "--force", str(worktree)], root, check=False)


def commit_all(cwd: Path, message: str) -> str:
    git(["add", "src/gcompute_experiment", "experiments", "GOAL.md", "LOOP_DIGEST.md"], cwd, check=False)
    status = short_status(cwd)
    if not status:
        return current_sha(cwd)
    git(["commit", "-m", message], cwd)
    return current_sha(cwd)


def commit_paths(cwd: Path, paths: list[Path], message: str, force: bool = False) -> str:
    args = ["add"]
    if force:
        args.append("-f")
    args.extend(str(path) for path in paths)
    git(args, cwd)
    if not short_status(cwd):
        return current_sha(cwd)
    git(["commit", "-m", message], cwd)
    return current_sha(cwd)


def push(cwd: Path, remote: str, branch: str) -> None:
    git(["push", remote, f"HEAD:{branch}"], cwd)


def list_experiment_branches(cwd: Path) -> list[str]:
    result = git(["branch", "--list", "experiment/*", "--format=%(refname:short)"], cwd)
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def next_free_cycle(cwd: Path, candidate: int) -> int:
    taken = set(list_experiment_branches(cwd))
    while f"experiment/cycle-{candidate}" in taken:
        candidate += 1
    return candidate
