from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass
class TrialRecord:
    cycle: int
    sha: str
    status: str
    hypothesis: str
    branch: str = ""
    base_sha: str = ""
    gpu_class: str = "unknown"
    val_loss: float | None = None
    perplexity: float | None = None
    seed: int | None = None
    runtime_seconds: float | None = None
    decision: str = "pending"
    diff_summary: str = ""
    interpretation: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_json(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True)


class Ledger:
    def __init__(self, path: Path):
        self.path = path

    def read(self) -> list[TrialRecord]:
        if not self.path.exists():
            return []
        records: list[TrialRecord] = []
        for line in self.path.read_text().splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            records.append(TrialRecord(**data))
        return records

    def append(self, record: TrialRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(record.to_json() + "\n")

    def next_cycle(self) -> int:
        records = self.read()
        if not records:
            return 1
        return max(record.cycle for record in records) + 1

    def best_by_gpu(self) -> dict[str, TrialRecord]:
        best: dict[str, TrialRecord] = {}
        for record in self.read():
            if record.val_loss is None or record.decision not in {"keep", "confirmed"}:
                continue
            current = best.get(record.gpu_class)
            if current is None or current.val_loss is None or record.val_loss < current.val_loss:
                best[record.gpu_class] = record
        return best

    def abandoned(self) -> list[TrialRecord]:
        return [
            record
            for record in self.read()
            if record.branch and record.decision not in {"keep", "confirmed"}
        ]


def write_best_file(path: Path, best: dict[str, TrialRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {gpu: record.__dict__ for gpu, record in best.items()}
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
