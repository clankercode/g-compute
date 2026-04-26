from __future__ import annotations

import subprocess

from gcompute.gitops import commit_paths, current_sha, list_experiment_branches


def run_git(tmp_path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=tmp_path, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def test_lists_only_experiment_branches(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "README.md").write_text("hello\n")
    run_git(tmp_path, "add", "README.md")
    run_git(tmp_path, "commit", "-m", "init")
    run_git(tmp_path, "branch", "experiment/cycle-1")
    run_git(tmp_path, "branch", "feature/ignore-me")

    assert list_experiment_branches(tmp_path) == ["experiment/cycle-1"]


def test_commit_paths_can_force_add_ignored_notebook(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / ".gitignore").write_text("experiments/notebooks/*.ipynb\n")
    (tmp_path / "experiments/notebooks").mkdir(parents=True)
    (tmp_path / "experiments/notebooks/run.ipynb").write_text("{}\n")
    run_git(tmp_path, "add", ".gitignore")
    run_git(tmp_path, "commit", "-m", "init")

    sha = commit_paths(tmp_path, [tmp_path / "experiments/notebooks/run.ipynb"], "add notebook", force=True)

    assert sha == current_sha(tmp_path)
    result = subprocess.run(
        ["git", "ls-tree", "--name-only", "-r", "HEAD"],
        cwd=tmp_path,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    assert "experiments/notebooks/run.ipynb" in result.stdout
