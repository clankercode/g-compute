from __future__ import annotations

from gcompute.ccc_runner import build_prompt


def test_prompt_preserves_edit_boundaries():
    prompt = build_prompt("goal", "digest", "ledger")

    assert "Edit only experiment model" in prompt
    assert "message-passing deliberation" in prompt
    assert "Do not edit setup" in prompt

