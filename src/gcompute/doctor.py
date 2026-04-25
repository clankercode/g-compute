from __future__ import annotations

import importlib.util
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from gcompute.paths import ProjectPaths
from gcompute.probes import default_probes


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def run_command(name: str, command: list[str], cwd: Path, extra_env: dict[str, str] | None = None) -> Check:
    try:
        env = os.environ.copy()
        if extra_env:
            env.update(extra_env)
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return Check(name, False, str(exc))
    detail = completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else f"exit {completed.returncode}"
    return Check(name, completed.returncode == 0, detail)


def module_check(name: str, module: str) -> Check:
    found = importlib.util.find_spec(module) is not None
    return Check(name, found, "installed" if found else f"missing Python module `{module}`")


def print_check(check: Check) -> None:
    mark = "ok" if check.ok else "!!"
    print(f"[{mark}] {check.name}: {check.detail}")


def run_doctor(paths: ProjectPaths, full: bool = False) -> int:
    print("g-compute doctor")
    print("================")

    checks = [Check(probe.name, probe.ok, probe.detail) for probe in default_probes(paths.root)]
    checks += [
        module_check("playwright module", "playwright"),
        run_command("system pytest", ["pytest", "-q"], paths.root),
        run_command("compileall", ["python3", "-m", "compileall", "-q", "src", "tests"], paths.root),
        run_command("colab dry-run", ["./gcompute", "run-colab", "verifysha", "--dry-run"], paths.root),
        loop_dry_run(paths),
    ]
    if (paths.root / ".venv/bin/python").exists():
        checks.append(run_command("venv pytest", [".venv/bin/python", "-m", "pytest", "-q"], paths.root))
        checks.append(
            run_command(
                "team-moe smoke",
                [
                    ".venv/bin/python",
                    "-m",
                    "gcompute_experiment.train",
                    "--model",
                    "team_moe",
                    "--steps",
                    "1",
                    "--json",
                ],
                paths.root,
                {"PYTHONPATH": "src"},
            )
        )
    elif full:
        checks.append(Check("venv pytest", False, ".venv is missing"))
        checks.append(Check("team-moe smoke", False, ".venv is missing"))

    failed = [check for check in checks if not check.ok]
    for check in checks:
        print_check(check)

    print("")
    if failed:
        print("Remaining setup work:")
        for check in failed:
            print(f"- {check.name}: {check.detail}")
        print("")
        print("Suggested fixes:")
        failed_names = {check.name for check in failed}
        if "gh auth" in failed_names:
            print("- `gh auth login -h github.com`")
        if "playwright module" in failed_names:
            print("- `UV_CACHE_DIR=/tmp/uv-cache uv pip install --python .venv/bin/python -e '.[colab]'`")
        return 1

    print("All local checks passed. Next step: `./gcompute loop --max-cycles 1`.")
    return 0


def loop_dry_run(paths: ProjectPaths) -> Check:
    digest_text = paths.digest_file.read_text() if paths.digest_file.exists() else None
    check = run_command("loop dry-run", ["./gcompute", "loop", "--dry-run", "--max-cycles", "1"], paths.root)
    if digest_text is not None:
        paths.digest_file.write_text(digest_text)
    for path in (paths.ledger_file, paths.best_file):
        path.unlink(missing_ok=True)
    for path in paths.notebooks_dir.glob("run-*.ipynb"):
        path.unlink(missing_ok=True)
    return check
