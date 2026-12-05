"""Paper 18 v6: the four-quarter unemployment change is computed on calendar dates (dU4 lag bug).

Drafts v1-v5 dropped 2025Q4 (two months published) and then shifted by position, so 2026Q1-Q3 held
five-quarter changes. These tests fail on that construction."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ANA = Path(__file__).resolve().parents[2] / "papers/p18_productivity_since_chatgpt/analysis"
sys.path.insert(0, str(ANA))
pa = pytest.importorskip("prod_analysis")


def test_calendar_d4_keeps_calendar_distance_across_a_gap():
    idx = pd.period_range("2024Q1", "2026Q3", freq="Q")
    s = pd.Series(np.arange(len(idx), dtype=float) ** 2, index=idx)  # nonlinear: distance matters
    s = s.drop(pd.Period("2025Q4", "Q"))
    d = pa.calendar_d4(s)
    for q in ["2025Q1", "2025Q2", "2025Q3", "2026Q1", "2026Q2", "2026Q3"]:
        p = pd.Period(q, "Q")
        assert d.loc[p] == pytest.approx(s.loc[p] - s.loc[p - 4])
    assert pd.Period("2025Q4", "Q") not in d.index
    # the positional shift (v1-v5 bug) gives a different, five-quarter change in 2026Q1
    wrong = (s - s.shift(4)).loc[pd.Period("2026Q1", "Q")]
    assert wrong != pytest.approx(d.loc[pd.Period("2026Q1", "Q")])


def test_loaded_series_is_calendar_four_quarter_change():
    try:
        d = pa.load_unemp_d4()
    except FileNotFoundError:
        pytest.skip("raw FRED files not present")
    assert pd.Period("2025Q4", "Q") not in d.index
    # corrected four-quarter changes (triage 2026-12-05); the positional bug gave 0.190, 0.151, -0.055
    assert d.loc["2026Q1"] == pytest.approx(0.2168, abs=1e-3)  # corrected value (triage, 2026-12-05)
    assert d.loc["2026Q2"] == pytest.approx(0.0826, abs=1e-3)
    assert d.loc["2026Q3"] == pytest.approx(-0.2074, abs=1e-3)
