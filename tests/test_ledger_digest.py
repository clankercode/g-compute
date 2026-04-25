from __future__ import annotations

from gcompute.digest import render_digest
from gcompute.ledger import Ledger, TrialRecord


def test_ledger_round_trips_records(tmp_path):
    ledger = Ledger(tmp_path / "ledger.jsonl")
    ledger.append(
        TrialRecord(
            cycle=1,
            sha="abc",
            status="ok",
            hypothesis="try x",
            branch="experiment/cycle-1",
            base_sha="base",
            val_loss=1.2,
        )
    )

    records = ledger.read()

    assert len(records) == 1
    assert records[0].sha == "abc"
    assert records[0].branch == "experiment/cycle-1"
    assert ledger.next_cycle() == 2


def test_digest_names_current_best():
    records = [
        TrialRecord(cycle=1, sha="bad", status="ok", hypothesis="a", val_loss=3.0),
        TrialRecord(cycle=2, sha="good", status="ok", hypothesis="b", val_loss=2.0),
    ]

    digest = render_digest(records)

    assert "`good`" in digest
    assert "Cycle 2" in digest


def test_ledger_lists_abandoned_branches(tmp_path):
    ledger = Ledger(tmp_path / "ledger.jsonl")
    ledger.append(TrialRecord(cycle=1, sha="bad", status="failed", hypothesis="x", branch="experiment/cycle-1"))
    ledger.append(
        TrialRecord(cycle=2, sha="good", status="ok", hypothesis="y", branch="experiment/cycle-2", decision="keep")
    )

    abandoned = ledger.abandoned()

    assert [record.branch for record in abandoned] == ["experiment/cycle-1"]
