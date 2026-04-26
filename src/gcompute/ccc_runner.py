from __future__ import annotations

import os
import shlex
import signal
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from gcompute.config import LoopConfig

_STREAM_PREFIX = "[ccc] "


@dataclass(frozen=True)
class CccRun:
    returncode: int
    output: str
    timed_out: bool = False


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


def _stream_to(source: IO[str], captured: list[str]) -> None:
    for line in source:
        captured.append(line)
        sys.stdout.write(_STREAM_PREFIX + line)
        sys.stdout.flush()


def run_ccc(
    config: LoopConfig,
    prompt: str,
    cwd: Path,
    timeout_seconds: int = 900,
) -> CccRun:
    args = [*shlex.split(config.ccc_command), prompt]
    process = subprocess.Popen(
        args,
        cwd=cwd,
        text=True,
        bufsize=1,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    captured: list[str] = []
    timed_out = False

    def _kill_for_timeout() -> None:
        nonlocal timed_out
        timed_out = True
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except OSError:
            pass

    watchdog = threading.Timer(timeout_seconds, _kill_for_timeout)
    watchdog.daemon = True
    watchdog.start()
    try:
        assert process.stdout is not None
        _stream_to(process.stdout, captured)
        process.wait()
    finally:
        watchdog.cancel()
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGKILL)
            except OSError:
                pass
            process.wait()
    return CccRun(process.returncode, "".join(captured), timed_out=timed_out)
