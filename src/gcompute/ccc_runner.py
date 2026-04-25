from __future__ import annotations

import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from gcompute.config import LoopConfig


@dataclass(frozen=True)
class CccRun:
    returncode: int
    output: str


def build_prompt(goal: str, digest: str, ledger_tail: str) -> str:
    return f"""You are editing a tiny team-MoE experiment.

Goal:
{goal}

Loop digest:
{digest}

Recent ledger rows:
{ledger_tail}

Rules:
- Edit only experiment model, training, and config files.
- Preserve pool-selected workers, at least one judge, and message-passing deliberation.
- Keep changes small enough to explain as one hypothesis.
- Do not edit setup, runner, auth, billing, or orchestration code.
- Run a quick local smoke check if possible.
"""


def run_ccc(config: LoopConfig, prompt: str, cwd: Path, timeout_seconds: int = 900) -> CccRun:
    args = [*shlex.split(config.ccc_command), prompt]
    completed = subprocess.run(
        args,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout_seconds,
        check=False,
    )
    return CccRun(completed.returncode, completed.stdout)

