from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class LoopConfig:
    ccc_command: str = "ccc codex --cleanup-session --permission-mode auto"
    remote_name: str = "origin"
    branch: str = "master"
    colab_url: str = "https://colab.research.google.com/"
    browser_profile: str = ".gcompute/chromium-profile"
    keep_browser_open: bool = True
    gpu_policy: str = "consistent"
    run_budget_minutes: int = 5
    confirm_winners: bool = True
    max_cycles: int | None = None

    @classmethod
    def from_file(cls, path: Path) -> "LoopConfig":
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text())
        fields = cls.__dataclass_fields__
        values = {key: value for key, value in raw.items() if key in fields}
        return cls(**values)

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2, sort_keys=True) + "\n")

    def to_prompt_dict(self) -> dict[str, Any]:
        return {
            "run_budget_minutes": self.run_budget_minutes,
            "gpu_policy": self.gpu_policy,
            "confirm_winners": self.confirm_winners,
        }
