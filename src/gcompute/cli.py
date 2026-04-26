from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

from gcompute.colab import prepare_notebook, run_colab
from gcompute.config import LoopConfig
from gcompute.doctor import run_doctor
from gcompute.gitops import list_experiment_branches
from gcompute.ledger import Ledger
from gcompute.loop import run_loop
from gcompute.paths import ProjectPaths, ensure_dirs, find_project_root
from gcompute.setup_wizard import run_setup


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gcompute")
    parser.add_argument("--root", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("setup")
    doctor = sub.add_parser("doctor")
    doctor.add_argument("--full", action="store_true")

    loop = sub.add_parser("loop")
    loop.add_argument("--dry-run", action="store_true")
    loop.add_argument("--max-cycles", type=int, default=None)

    notebook = sub.add_parser("notebook")
    notebook.add_argument("--sha", required=True)

    run = sub.add_parser("run-colab")
    run.add_argument("sha")
    run.add_argument("--dry-run", action="store_true")

    sub.add_parser("ledger")
    sub.add_parser("branches")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = find_project_root(args.root)
    paths = ProjectPaths(root)
    ensure_dirs(paths)
    config = LoopConfig.from_file(paths.config_file)

    if args.command == "setup":
        return run_setup(paths)
    if args.command == "doctor":
        return run_doctor(paths, full=args.full)
    if args.command == "loop":
        return run_loop(paths, config, dry_run=args.dry_run, max_cycles=args.max_cycles)
    if args.command == "notebook":
        path = prepare_notebook(paths, config, args.sha)
        print(path)
        return 0
    if args.command == "run-colab":
        result = run_colab(paths, config, args.sha, dry_run=args.dry_run)
        print(result)
        return 0
    if args.command == "ledger":
        for record in Ledger(paths.ledger_file).read():
            print(record.to_json())
        return 0
    if args.command == "branches":
        ledger = Ledger(paths.ledger_file)
        known = {record.branch: record for record in ledger.read() if record.branch}
        for branch in list_experiment_branches(paths.root):
            record = known.get(branch)
            if record is None:
                print(f"{branch}\tunknown\tunlogged")
            else:
                print(f"{branch}\t{record.decision}\t{record.sha}\t{record.hypothesis}")
        return 0
    raise AssertionError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
