from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gcompute.config import LoopConfig
from gcompute.gitops import git
from gcompute.notebook import write_notebook
from gcompute.paths import ProjectPaths


RESULT_RE = re.compile(r"GCOMPUTE_RESULT_BEGIN\s*(\{.*?\})\s*GCOMPUTE_RESULT_END", re.S)
# Match the marker on its own line, so we don't false-positive on the cell's
# source code (which contains print("GCOMPUTE_RESULT_END")).
RESULT_END_LINE_RE = re.compile(r"^GCOMPUTE_RESULT_END\s*$", re.M)


@dataclass(frozen=True)
class ColabResult:
    sha: str
    status: str
    metrics: dict
    raw_output: str = ""


class ColabExecutionError(RuntimeError):
    def __init__(self, message: str, raw_output: str = "") -> None:
        super().__init__(message)
        self.raw_output = raw_output


@dataclass
class BrowserSession:
    profile: Path
    chromium: str | None
    playwright: Any
    browser: Any
    page: Any | None = None

    def colab_page(self) -> Any:
        if self.page is None or self.page.is_closed():
            self.page = self.browser.new_page()
        return self.page

    def close(self) -> None:
        self.browser.close()
        self.playwright.stop()


_BROWSER_SESSION: BrowserSession | None = None


def browser_session(profile: Path, chromium: str | None) -> BrowserSession:
    global _BROWSER_SESSION
    if _BROWSER_SESSION is not None and _BROWSER_SESSION.profile == profile and _BROWSER_SESSION.chromium == chromium:
        return _BROWSER_SESSION
    if _BROWSER_SESSION is not None:
        _BROWSER_SESSION.close()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright with `uv pip install -e '.[colab]'` and run `playwright install chromium`.") from exc
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch_persistent_context(
        str(profile),
        headless=False,
        executable_path=chromium,
        args=["--disable-blink-features=AutomationControlled"],
    )
    _BROWSER_SESSION = BrowserSession(profile, chromium, playwright, browser)
    return _BROWSER_SESSION


def close_browser_session() -> None:
    global _BROWSER_SESSION
    if _BROWSER_SESSION is None:
        return
    _BROWSER_SESSION.close()
    _BROWSER_SESSION = None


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


def github_colab_url(remote_url: str, branch: str, notebook_path: Path) -> str | None:
    match = re.search(r"github\.com[:/](?P<owner>[^/]+)/(?P<repo>[^/.]+)(?:\.git)?$", remote_url)
    if not match:
        return None
    owner = match.group("owner")
    repo = match.group("repo")
    relpath = notebook_path.as_posix()
    return f"https://colab.research.google.com/github/{owner}/{repo}/blob/{branch}/{relpath}"


def prepare_notebook(paths: ProjectPaths, config: LoopConfig, sha: str) -> Path:
    notebook_path = paths.notebooks_dir / f"run-{sha[:12]}.ipynb"
    write_notebook(notebook_path, repo_url(paths.root, config.remote_name), sha, config.run_budget_minutes)
    return notebook_path


def run_colab(
    paths: ProjectPaths,
    config: LoopConfig,
    sha: str,
    dry_run: bool = False,
    branch: str | None = None,
    profile_root: Path | None = None,
) -> ColabResult:
    notebook_path = prepare_notebook(paths, config, sha)
    if dry_run:
        return ColabResult(sha, "dry-run", {"notebook": str(notebook_path)})

    root_for_profile = profile_root or paths.root
    profile = (root_for_profile / config.browser_profile).resolve()
    chromium = shutil.which("chromium")
    target_url = config.colab_url
    if branch:
        relative_notebook = notebook_path.relative_to(paths.root)
        target_url = github_colab_url(repo_url(paths.root, config.remote_name), branch, relative_notebook)
        if target_url is None:
            raise RuntimeError("Real Colab runs require a GitHub remote so the notebook can be opened automatically.")
    try:
        page = browser_session(profile, chromium).colab_page()
        page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
        if target_url == config.colab_url:
            print(f"Open this notebook in Colab and run it: {notebook_path}")
        else:
            print(f"Opened Colab notebook: {target_url}")
        trigger_run_all(page)
        output = wait_for_result_text(page, config.run_budget_minutes)
    except ColabExecutionError as exc:
        return ColabResult(sha, "failed", {"error": str(exc)}, exc.raw_output)
    finally:
        if not config.keep_browser_open:
            close_browser_session()
    return parse_result(output, sha)


def trigger_run_all(page) -> None:
    page.wait_for_timeout(5000)
    page.keyboard.press("Control+F9")
    page.wait_for_timeout(1000)
    click_first_visible_text(page, ["Run anyway", "Run all", "Yes"])


def click_first_visible_text(page, labels: list[str]) -> None:
    for label in labels:
        locator = page.get_by_text(label, exact=True)
        try:
            if locator.count() and locator.first.is_visible(timeout=1000):
                locator.first.click(timeout=1000)
                return
        except Exception:
            continue


def wait_for_result_text(page, budget_minutes: int) -> str:
    deadline = time.time() + max((budget_minutes + 10) * 60, 900)
    last_output = ""
    while time.time() < deadline:
        last_output = page.locator("body").inner_text(timeout=10000)
        if RESULT_END_LINE_RE.search(last_output):
            return last_output
        if "logged in with a Google Account" in last_output or (
            "Sign in" in last_output and "Google" in last_output
        ):
            raise ColabExecutionError(
                "Colab is not signed in. Click Sign in / Connect in the persistent browser profile.",
                last_output,
            )
        time.sleep(10)
    raise ColabExecutionError(
        "Timed out waiting for GCOMPUTE_RESULT_END. Last Colab page text:\n" + last_output[-4000:],
        last_output,
    )


def run_local_train(root: Path, model: str = "team_moe", steps: int = 5) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", "-m", "gcompute_experiment.train", "--model", model, "--steps", str(steps), "--json"],
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
