from __future__ import annotations

import json
from pathlib import Path


def build_notebook(repo_url: str, sha: str, budget_minutes: int) -> dict:
    source = f"""
import json, os, subprocess, sys, time

try:
    from google.colab import userdata
except Exception:
    userdata = None

repo_url = {repo_url!r}
sha = {sha!r}
budget_minutes = {budget_minutes!r}
workdir = "/content/g-compute"

def github_token():
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        return token
    if userdata is None:
        return ""
    try:
        return userdata.get("GITHUB_TOKEN") or ""
    except Exception:
        return ""

def clone_url(url):
    if url.startswith("git@github.com:"):
        url = "https://github.com/" + url[len("git@github.com:"):]
    token = github_token()
    if token and url.startswith("https://github.com/"):
        return url.replace("https://github.com/", f"https://x-access-token:{{token}}@github.com/", 1)
    return url

if not os.path.exists(workdir):
    subprocess.check_call(["git", "clone", clone_url(repo_url), workdir])
os.chdir(workdir)
subprocess.check_call(["git", "fetch", "--all"])
subprocess.check_call(["git", "checkout", sha])
subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "-e", ".[train]"])

cmd = [
    sys.executable,
    "-m",
    "gcompute_experiment.train",
    "--model",
    "team_moe",
    "--budget-minutes",
    str(budget_minutes),
    "--json",
]
started = time.time()
completed = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
print(completed.stdout)
print("GCOMPUTE_RESULT_BEGIN")
print(json.dumps({{
    "sha": sha,
    "returncode": completed.returncode,
    "elapsed_seconds": time.time() - started,
}}))
print("GCOMPUTE_RESULT_END")
if completed.returncode != 0:
    raise SystemExit(completed.returncode)
"""
    return {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": ["# g-compute Colab run\n", f"Commit: `{sha}`\n"],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [line + "\n" for line in source.strip().splitlines()],
            },
        ],
        "metadata": {
            "accelerator": "GPU",
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_notebook(path: Path, repo_url: str, sha: str, budget_minutes: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build_notebook(repo_url, sha, budget_minutes), indent=2))
