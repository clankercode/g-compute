from __future__ import annotations

import importlib.util

import pytest


pytestmark = pytest.mark.skipif(importlib.util.find_spec("torch") is None, reason="torch not installed")


def test_team_moe_forward_shape():
    import torch
    from torch import nn

    from gcompute_experiment.models import ModelConfig, build_model

    config = ModelConfig(dim=16, hidden_dim=32, expert_count=5, team_size=3, message_dim=8)
    model = build_model(torch, nn, "team_moe", config)
    logits, aux = model(torch.randint(0, config.vocab_size, (2, 7)))

    assert logits.shape == (2, 7, config.vocab_size)
    assert aux["team_indices"].shape == (2, 3)

