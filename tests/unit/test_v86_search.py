"""Version 8.6 extended break-date search on simulated data with known parameters."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "productivity_since_chatgpt/analysis"))
import prod_analysis as pa  # noqa: E402
import prod_calibrated as pc  # noqa: E402
import prod_v86_search as v  # noqa: E402

IDX = pd.period_range("2005Q1", "2026Q3", freq="Q")
WN = dict(phi=np.array([]), sigma=2.4, resid=None)
REPS = 4000


@pytest.fixture(scope="module")
def null():
    b, s = v.path_t(pc.simulate(WN, len(IDX), np.random.default_rng(1), REPS), IDX, v.candidates())
    return v.NullDist(b / s)


def test_candidates():
    c = v.candidates()
    assert str(c[0]) == "2008Q3" and str(c[-1]) == "2025Q4"
    assert (IDX >= c[-1]).sum() == 4
    assert len(c) == 70 - 7


def test_equivalent_candidates_share_one_fit():
    y = np.random.default_rng(2).standard_normal((3, len(IDX)))
    b, s = v.path_t(y, IDX, list(pd.period_range("2020Q2", "2022Q1", freq="Q")))
    assert np.allclose(b, b[:, :1]) and np.allclose(s, s[:, :1])


@pytest.mark.parametrize("c", ["2015Q2", "2022Q4", "2025Q4"])
def test_path_equals_statsmodels(c):
    y = np.random.default_rng(3).standard_normal(len(IDX))
    b, s = v.path_t(y[None, :], IDX, [pd.Period(c, "Q")])
    r = sm.OLS(y, pa.design_X(IDX, brk=pd.Period(c, "Q"))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    assert np.isclose(b[0, 0], r.params["post"]) and np.isclose(s[0, 0], r.bse["post"])


@pytest.mark.parametrize("stat", ["S1", "S2"])
def test_family_size_on_fresh_draws(null, stat):
    b, s = v.path_t(pc.simulate(WN, len(IDX), np.random.default_rng(4), REPS), IDX, v.candidates())
    assert abs((null.family_p(b / s, stat) <= 0.10).mean() - 0.10) < 0.025


@pytest.mark.parametrize("stat", ["S1", "S2"])
def test_simultaneous_interval_matches_family_test(null, stat):
    """Some |t(c)| exceeds its simultaneous critical value about when the family test rejects."""
    b, s = v.path_t(pc.simulate(WN, len(IDX), np.random.default_rng(5), REPS), IDX, v.candidates())
    T = b / s
    out = (np.abs(T) > null.cv(stat, 0.9)).any(axis=1)
    assert (out == (null.family_p(T, stat) <= 0.10)).mean() > 0.99


def test_large_known_break_is_found(null):
    Y = pc.simulate(WN, len(IDX), np.random.default_rng(6), 500) + 8 * np.asarray(IDX >= pd.Period("2022Q4", "Q"), float)
    b, s = v.path_t(Y, IDX, v.candidates())
    c = v.candidates(); true = c.index(pd.Period("2022Q4", "Q"))
    assert (np.abs(null.select(b / s, "S2") - true) <= 2).mean() > 0.8


def test_end_test_size_and_power():
    brk = pd.Period("2022Q4", "Q")
    E0 = v.end_stats(pc.simulate(WN, len(IDX), np.random.default_rng(7), REPS), IDX, brk)
    Y = pc.simulate(WN, len(IDX), np.random.default_rng(8), REPS)
    cv = np.quantile(E0, 0.9, axis=0)
    assert np.all(np.abs((v.end_stats(Y, IDX, brk) > cv).mean(axis=0) - 0.10) < 0.025)
    Y2 = Y + 10 * np.asarray(IDX >= pd.Period("2026Q1", "Q"), float)
    assert (v.end_stats(Y2, IDX, brk) > cv).mean(axis=0)[2] > 0.95
    Y3 = Y + 5 * np.asarray(IDX >= brk, float)  # a shift at the modeled break leaves the test unchanged
    assert np.allclose(v.end_stats(Y3, IDX, brk), v.end_stats(Y, IDX, brk))
