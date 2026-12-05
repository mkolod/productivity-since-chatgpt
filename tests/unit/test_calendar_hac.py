"""Paper 18 v7: Newey-West lag products use calendar distances when a quarter is missing.

Table 7 and Table 11 drop 2025Q4 (two months of household-survey data published). Drafts v1-v6.1
summed lagged score products over the retained rows, so 2025Q3 and 2026Q1 were paired at lag one
(weight 0.8) instead of lag two (weight 0.6). These tests fail on that construction, and check that
gap-free (87-quarter headline) results are bit-identical to the earlier code."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

ANA = Path(__file__).resolve().parents[2] / "papers/p18_productivity_since_chatgpt/analysis"
sys.path.insert(0, str(ANA))
pc = pytest.importorskip("prod_calibrated")
pa = pytest.importorskip("prod_analysis")
pj = pytest.importorskip("prod_v5_joint")

IDX = pd.period_range("2005Q1", "2026Q3", freq="Q").drop(pd.Period("2025Q4", "Q"))  # 86 quarters
T = np.array([(p - IDX[0]).n for p in IDX])


def brute_lrv_matrix(S: np.ndarray, t: np.ndarray, L: int) -> np.ndarray:
    """sum_{a,b} w(|t_a - t_b|) s_a s_b', w(d) = 1 - d/(L+1) for d <= L, else 0."""
    M = np.zeros((S.shape[1], S.shape[1]))
    for a in range(len(t)):
        for b in range(len(t)):
            d = abs(int(t[a]) - int(t[b]))
            if d <= L:
                M += (1 - d / (L + 1)) * np.outer(S[a], S[b])
    return M


def test_2025q3_2026q1_pair_gets_lag_two_weight():
    i3, i1 = IDX.get_loc(pd.Period("2025Q3", "Q")), IDX.get_loc(pd.Period("2026Q1", "Q"))
    assert i1 == i3 + 1  # adjacent rows once 2025Q4 is gone
    a, b = 1.3, -0.7
    U = np.zeros((1, len(IDX))); U[0, i3] = a; U[0, i1] = b
    v = pc.nw_sum(pc.calendar_scores(U, T), 4)[0]
    assert v == pytest.approx(a * a + b * b + 2 * 0.6 * a * b)
    # the v1-v6.1 positional pairing gave the lag-one weight 0.8
    assert pc.nw_sum(U, 4)[0] == pytest.approx(a * a + b * b + 2 * 0.8 * a * b)
    # and a pair five calendar quarters apart (2025Q1/2026Q2, four rows apart) gets no weight
    U2 = np.zeros((1, len(IDX)))
    U2[0, IDX.get_loc(pd.Period("2025Q1", "Q"))] = a; U2[0, IDX.get_loc(pd.Period("2026Q2", "Q"))] = b
    assert pc.nw_sum(pc.calendar_scores(U2, T), 4)[0] == pytest.approx(a * a + b * b)


def _design(rng):
    n = len(IDX)
    return np.column_stack([np.ones(n), (IDX >= pd.Period("2022Q4", "Q")).astype(float),
                            rng.standard_normal((n, 3))])


def test_hac_t_and_hac_cov_with_gap_equal_brute_force():
    rng = np.random.default_rng(11)
    X = _design(rng); Y = rng.standard_normal((3, len(IDX)))
    Q = np.linalg.inv(X.T @ X)
    J = [2, 3, 4]
    B, V = pj.hac_cov(Y, X, J, t=T)
    for j in (1, 2, 4):
        b, se = pc.hac_t(Y, X, j, t=T)
        for i in range(3):
            e = Y[i] - X @ np.linalg.lstsq(X, Y[i], rcond=None)[0]
            Vb = Q @ brute_lrv_matrix(X * e[:, None], T, 4) @ Q
            assert se[i] == pytest.approx(np.sqrt(Vb[j, j]), rel=1e-10)
            np.testing.assert_allclose(V[i], Vb[np.ix_(J, J)], rtol=1e-9, atol=1e-13)


def test_prod_analysis_fit_with_gap_equals_brute_force():
    rng = np.random.default_rng(5)
    X = pd.DataFrame(_design(rng), index=IDX, columns=["const", "post", "a", "b", "c"])
    y = pd.Series(rng.standard_normal(len(IDX)), index=IDX)
    for L in (4, 13):
        r = pa.fit(y, X, L)
        e = y.values - X.values @ r.params.values
        Q = np.linalg.inv(X.values.T @ X.values)
        Vb = Q @ brute_lrv_matrix(X.values * e[:, None], T, L) @ Q
        np.testing.assert_allclose(r.bse.values, np.sqrt(np.diag(Vb)), rtol=1e-10)


def test_gap_free_results_are_bit_identical():
    rng = np.random.default_rng(2)
    idx = pd.period_range("2005Q1", "2026Q3", freq="Q")  # 87 quarters, the headline sample
    n = len(idx)
    X = np.column_stack([np.ones(n), (idx >= pd.Period("2022Q4", "Q")).astype(float)])
    Y = rng.standard_normal((4, n))
    t = np.arange(n)
    b0, s0 = pc.hac_t(Y, X, 1); b1, s1 = pc.hac_t(Y, X, 1, t=t)
    assert np.array_equal(b0, b1) and np.array_equal(s0, s1)
    B0, V0 = pj.hac_cov(Y, X, [1]); B1, V1 = pj.hac_cov(Y, X, [1], t=t)
    assert np.array_equal(B0, B1) and np.array_equal(V0, V1)
    Xd = pd.DataFrame(X, index=idx, columns=["const", "post"]); y = pd.Series(Y[0], index=idx)
    r = pa.fit(y, Xd, 4)
    ref = sm.OLS(y, Xd).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    assert np.array_equal(r.bse.values, ref.bse.values) and np.array_equal(r.params.values, ref.params.values)
    # with a gap, the calendar SE differs from the positional (v1-v6.1) one
    Xg, yg = Xd.drop(pd.Period("2025Q4", "Q")), y.drop(pd.Period("2025Q4", "Q"))
    old = sm.OLS(yg, Xg).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    assert not np.allclose(pa.fit(yg, Xg, 4).bse.values, old.bse.values)
