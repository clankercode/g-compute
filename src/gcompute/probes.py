from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProbeResult:
    name: str
    ok: bool
    detail: str


def run_probe(name: str, command: list[str], cwd: Path) -> ProbeResult:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ProbeResult(name, False, str(exc))
    output = completed.stdout.strip().splitlines()
    detail = output[0] if output else f"exit {completed.returncode}"
    return ProbeResult(name, completed.returncode == 0, detail)


def command_probe(name: str, executable: str) -> ProbeResult:
    path = shutil.which(executable)
    if path is None:
        return ProbeResult(name, False, f"{executable} not found")
    return ProbeResult(name, True, path)


def default_probes(cwd: Path) -> list[ProbeResult]:
    probes = [
        command_probe("python", "python3"),
        command_probe("uv", "uv"),
        command_probe("git", "git"),
        command_probe("gh", "gh"),
        command_probe("ccc", "ccc"),
        command_probe("chromium", "chromium"),
    ]
    probes += [
        run_probe("git user.name", ["git", "config", "--get", "user.name"], cwd),
        run_probe("git user.email", ["git", "config", "--get", "user.email"], cwd),
        run_probe("gh auth", ["gh", "auth", "status"], cwd),
    ]
    return probes

