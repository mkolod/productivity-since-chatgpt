"""Paper 18 draft v3: the weighted wild cluster bootstrap and the 2022Q4 leverage design."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

ANA = Path(__file__).resolve().parents[2] / "papers/p18_productivity_since_chatgpt/analysis"
sys.path.insert(0, str(ANA))
v3 = pytest.importorskip("prod_v3_checks")


def _data(seed=3, G=6, per=7):
    rng = np.random.default_rng(seed)
    cl = np.repeat(np.arange(G), per); n = len(cl)
    x = rng.standard_normal(n) + 0.5 * rng.standard_normal(G)[cl]
    X = np.column_stack([np.ones(n), x, rng.standard_normal(n)])
    y = 0.3 * x + rng.standard_normal(n) + rng.standard_normal(G)[cl]
    w = rng.uniform(0.5, 3, n)
    return y, X, cl, w


@pytest.mark.parametrize("weighted", [False, True])
def test_wcr_estimate_and_cr1_match_statsmodels(weighted):
    y, X, cl, w = _data()
    b, se, t, p = v3.wcr_enum(y, X, 1, cl, w if weighted else None)
    m = (sm.WLS(y, X, weights=w) if weighted else sm.OLS(y, X)).fit(
        cov_type="cluster", cov_kwds={"groups": cl, "use_correction": True})
    assert b == pytest.approx(m.params[1], rel=1e-10)
    assert se == pytest.approx(m.bse[1], rel=1e-8)
    assert 0 < p <= 1


def test_wcr_null_true_gives_uniformish_p():
    ps = []
    for s in range(40):
        rng = np.random.default_rng(100 + s)
        cl = np.repeat(np.arange(8), 6); n = len(cl)
        X = np.column_stack([np.ones(n), rng.standard_normal(n)])
        y = rng.standard_normal(n)
        ps.append(v3.wcr_enum(y, X, 1, cl)[3])
    assert 0.25 < np.mean(ps) < 0.75


def test_wcr_unweighted_matches_v2_pyfixest_value():
    WB = pd.read_csv(ANA / "output/v3_wild_weighted.csv")
    CR = pd.read_csv(ANA / "output/C_robust_regressions.csv")
    a = WB[(WB.spec == "C2, sector-clustered") & ~WB.weighted].iloc[0].p_wild_enum
    b = CR[(CR.spec == "C2, sector-clustered") & ~CR.weighted.astype(bool)].iloc[0].p_wild_cluster
    assert a == pytest.approx(b, abs=0.01)


def test_leverage_design_dummies_2022Q4():
    idx = pd.period_range("2005Q1", "2026Q3", freq="Q")
    D = v3.leverage_designs(idx)
    X0, j0, n0 = D["slope_no2023"]; X1, j1, n1 = D["slope_no2023_no22q4"]
    assert (n0, n1) == (12, 11)
    assert X1.shape[1] == X0.shape[1] + 1
    k = list(idx).index(pd.Period("2022Q4", "Q"))
    # in the new design, 2022Q4 has its own dummy, so its residual is zero for any y
    y = np.random.default_rng(0).standard_normal(len(idx))
    e = y - X1 @ np.linalg.lstsq(X1, y, rcond=None)[0]
    assert abs(e[k]) < 1e-10
