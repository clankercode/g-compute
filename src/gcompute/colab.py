from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from gcompute.config import LoopConfig
from gcompute.gitops import git
from gcompute.notebook import write_notebook
from gcompute.paths import ProjectPaths


RESULT_RE = re.compile(r"GCOMPUTE_RESULT_BEGIN\s*(\{.*?\})\s*GCOMPUTE_RESULT_END", re.S)


@dataclass(frozen=True)
class ColabResult:
    sha: str
    status: str
    metrics: dict
    raw_output: str = ""


def parse_result(output: str, sha: str) -> ColabResult:
    match = RESULT_RE.search(output)
    metrics = json.loads(match.group(1)) if match else {}
    train_metrics = parse_train_metrics(output)
    metrics.update(train_metrics)
    status = "ok" if metrics.get("returncode") == 0 else "failed"
    return ColabResult(sha=sha, status=status, metrics=metrics, raw_output=output)


def parse_train_metrics(output: str) -> dict:
    for line in reversed(output.splitlines()):
        stripped = line.strip()
        if not stripped.startswith("{") or not stripped.endswith("}"):
            continue
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if "val_loss" in data:
            return data
    return {}


def repo_url(root: Path, remote_name: str) -> str:
    result = git(["remote", "get-url", remote_name], root, check=False)
    return result.stdout or "REPLACE_WITH_PRIVATE_GITHUB_URL"


def prepare_notebook(paths: ProjectPaths, config: LoopConfig, sha: str) -> Path:
    notebook_path = paths.notebooks_dir / f"run-{sha[:12]}.ipynb"
    write_notebook(notebook_path, repo_url(paths.root, config.remote_name), sha, config.run_budget_minutes)
    return notebook_path


def run_colab(paths: ProjectPaths, config: LoopConfig, sha: str, dry_run: bool = False) -> ColabResult:
    notebook_path = prepare_notebook(paths, config, sha)
    if dry_run:
        return ColabResult(sha, "dry-run", {"notebook": str(notebook_path)})

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright with `uv pip install -e '.[colab]'` and run `playwright install chromium`.") from exc

    profile = (paths.root / config.browser_profile).resolve()
    chromium = shutil.which("chromium")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch_persistent_context(
            str(profile),
            headless=False,
            executable_path=chromium,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = browser.new_page()
        page.goto(config.colab_url, wait_until="domcontentloaded")
        print(f"Open this notebook in Colab and run it: {notebook_path}")
        print("Browser automation is intentionally conservative in v1.")
        input("Press Enter after the notebook has completed and output is visible...")
        output = page.locator("body").inner_text(timeout=5000)
        browser.close()
    return parse_result(output, sha)


def run_local_train(root: Path, model: str = "team_moe", steps: int = 5) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", "-m", "gcompute_experiment.train", "--model", model, "--steps", str(steps), "--json"],
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
