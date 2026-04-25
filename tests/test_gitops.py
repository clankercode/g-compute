from __future__ import annotations

import subprocess

from gcompute.gitops import list_experiment_branches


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

