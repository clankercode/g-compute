from __future__ import annotations

import json

from gcompute.colab import parse_result, parse_train_metrics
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

