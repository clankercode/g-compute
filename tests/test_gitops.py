from __future__ import annotations

import subprocess

from gcompute.gitops import commit_paths, current_sha, ensure_clean_for_loop, list_experiment_branches, next_free_cycle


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


def test_loop_start_checkpoints_dirty_tree(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "README.md").write_text("hello\n")
    run_git(tmp_path, "add", "README.md")
    run_git(tmp_path, "commit", "-m", "init")
    (tmp_path / "LOOP_DIGEST.md").write_text("digest\n")
    (tmp_path / "feedback-log-1.txt").write_text("feedback\n")

    ensure_clean_for_loop(tmp_path)

    assert subprocess.run(["git", "status", "--short"], cwd=tmp_path, check=True, text=True, stdout=subprocess.PIPE).stdout == ""
    tree = subprocess.run(
        ["git", "ls-tree", "--name-only", "-r", "HEAD"],
        cwd=tmp_path,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    ).stdout
    assert "LOOP_DIGEST.md" in tree
    assert "feedback-log-1.txt" in tree


def test_loop_start_checkpoints_source_changes(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "src/gcompute_experiment").mkdir(parents=True)
    (tmp_path / "src/gcompute_experiment/model.py").write_text("A = 1\n")
    run_git(tmp_path, "add", "src/gcompute_experiment/model.py")
    run_git(tmp_path, "commit", "-m", "init")
    (tmp_path / "src/gcompute_experiment/model.py").write_text("A = 2\n")

    ensure_clean_for_loop(tmp_path)

    assert subprocess.run(["git", "status", "--short"], cwd=tmp_path, check=True, text=True, stdout=subprocess.PIPE).stdout == ""
    assert current_sha(tmp_path)


def test_next_free_cycle_skips_existing_branches(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "Test User")
    run_git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "README.md").write_text("hello\n")
    run_git(tmp_path, "add", "README.md")
    run_git(tmp_path, "commit", "-m", "init")
    run_git(tmp_path, "branch", "experiment/cycle-1")
    run_git(tmp_path, "branch", "experiment/cycle-2")
    assert next_free_cycle(tmp_path, 1) == 3
    assert next_free_cycle(tmp_path, 5) == 5
