from __future__ import annotations

import json

from pathlib import Path

from gcompute.colab import github_colab_url, parse_result, parse_train_metrics
from gcompute.notebook import build_notebook


def test_parse_train_metrics_finds_last_metric_json():
    output = "\n".join(
        [
            "noise",
            json.dumps({"model": "team_moe", "val_loss": 2.5, "perplexity": 12.0}),
            "GCOMPUTE_RESULT_BEGIN",
            json.dumps({"sha": "abc", "returncode": 0}),
            "GCOMPUTE_RESULT_END",
        ]
    )

    assert parse_train_metrics(output)["val_loss"] == 2.5
    assert parse_result(output, "abc").metrics["returncode"] == 0


def test_notebook_contains_exact_sha_and_repo():
    notebook = build_notebook("https://example.test/repo.git", "abc123", 5)
    code = "".join(notebook["cells"][1]["source"])

    assert "https://example.test/repo.git" in code
    assert "abc123" in code
    assert "gcompute_experiment.train" in code


def test_notebook_reads_github_token_for_private_repos():
    notebook = build_notebook("https://github.com/example/private.git", "abc123", 5)
    code = "".join(notebook["cells"][1]["source"])

    assert "userdata.get(\"GITHUB_TOKEN\")" in code
    assert "x-access-token" in code


def test_github_colab_url_supports_https_and_ssh_remotes():
    path = Path("experiments/notebooks/run-abc123.ipynb")

    https_url = github_colab_url("https://github.com/owner/repo.git", "deadbeef", path)
    ssh_url = github_colab_url("git@github.com:owner/repo.git", "deadbeef", path)

    assert https_url == "https://colab.research.google.com/github/owner/repo/blob/deadbeef/experiments/notebooks/run-abc123.ipynb"
    assert ssh_url == https_url


def test_github_colab_url_rejects_non_github_remote():
    path = Path("experiments/notebooks/run-abc123.ipynb")

    assert github_colab_url("https://example.test/owner/repo.git", "deadbeef", path) is None
