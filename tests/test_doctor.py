from __future__ import annotations

from gcompute.doctor import module_check


def test_module_check_reports_missing_module():
    result = module_check("missing", "definitely_missing_gcompute_module")

    assert not result.ok
    assert "missing Python module" in result.detail

