from __future__ import annotations

from pathlib import Path

from gcompute.ledger import TrialRecord


def render_digest(records: list[TrialRecord], limit: int = 20) -> str:
    if not records:
        return "# Loop Digest\n\nNo autonomous cycles have run yet.\n"

    recent = records[-limit:]
    best = min(
        (record for record in records if record.val_loss is not None),
        key=lambda record: record.val_loss,
        default=None,
    )
    lines = ["# Loop Digest", ""]
    if best is not None:
        lines += [
            "## Current Best",
            "",
            f"- SHA: `{best.sha}`",
            f"- Branch: `{best.branch or 'n/a'}`",
            f"- GPU: `{best.gpu_class}`",
            f"- Validation loss: `{best.val_loss}`",
            f"- Decision: `{best.decision}`",
            "",
        ]

    lines += ["## Recent Trials", ""]
    for record in recent:
        metric = "n/a" if record.val_loss is None else f"{record.val_loss:.6f}"
        summary = record.interpretation or record.diff_summary or record.hypothesis
        branch = f" branch=`{record.branch}`" if record.branch else ""
        lines.append(
            f"- Cycle {record.cycle}: `{record.decision}` loss={metric} sha=`{record.sha}`{branch} {summary}"
        )
    lines.append("")
    return "\n".join(lines)


def update_digest(path: Path, records: list[TrialRecord]) -> None:
    path.write_text(render_digest(records))
