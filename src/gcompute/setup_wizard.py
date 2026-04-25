from __future__ import annotations

from pathlib import Path

from gcompute.config import LoopConfig
from gcompute.paths import ProjectPaths, ensure_dirs
from gcompute.probes import default_probes


def run_setup(paths: ProjectPaths) -> int:
    ensure_dirs(paths)
    config = LoopConfig.from_file(paths.config_file)
    config.write(paths.config_file)

    print("g-compute setup")
    print("===============")
    print(f"Config: {paths.config_file}")
    print("")
    failed = []
    for probe in default_probes(paths.root):
        mark = "ok" if probe.ok else "!!"
        print(f"[{mark}] {probe.name}: {probe.detail}")
        if not probe.ok:
            failed.append(probe.name)

    print("")
    if failed:
        print("Setup wrote defaults, but these checks need attention:")
        for name in failed:
            print(f"- {name}")
        print("")
        print("Likely next steps: `gh auth login -h github.com`, install Playwright, and open Colab once in the configured browser profile.")
        return 1

    print("Setup checks passed. Run `gcompute loop --dry-run` for a local orchestration smoke test.")
    return 0


def print_config_hint(config_path: Path) -> None:
    print(f"Edit local settings at {config_path}")

