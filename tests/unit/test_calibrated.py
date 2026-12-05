"""Paper 18: the batch OLS + Newey-West routine used for calibration equals statsmodels."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import statsmodels.api as sm

ANA = Path(__file__).resolve().parents[2] / "papers/p18_productivity_since_chatgpt/analysis"
sys.path.insert(0, str(ANA))
pc = pytest.importorskip("prod_calibrated")


@pytest.mark.parametrize("L", [0, 1, 4, 13])
def test_hac_t_matches_statsmodels(L):
    rng = np.random.default_rng(L + 7)
    n = 87
    X = np.column_stack([np.ones(n), (np.arange(n) >= 71).astype(float),
                         np.where(np.arange(n) >= 71, (np.arange(n) - 71) / 4, 0.0),
                         *[(np.arange(n) == q).astype(float) for q in range(61, 68)]])
    Y = rng.standard_normal((5, n)).cumsum(axis=1) * 0.3 + rng.standard_normal((5, n))
    for j in (1, 2):
        b, se = pc.hac_t(Y, X, j, L)
        for i in range(Y.shape[0]):
            r = sm.OLS(Y[i], X).fit(cov_type="HAC", cov_kwds={"maxlags": L})
            assert b[i] == pytest.approx(r.params[j], rel=1e-10)
            assert se[i] == pytest.approx(r.bse[j], rel=1e-8)


def test_simulated_ar_has_the_fitted_dynamics():
    d = {"phi": np.array([0.5]), "sigma": 1.0, "resid": None}
    y = pc.simulate(d, 2000, np.random.default_rng(1), reps=50)
    lag1 = np.mean([np.corrcoef(r[1:], r[:-1])[0, 1] for r in y])
    assert lag1 == pytest.approx(0.5, abs=0.03)


def test_location_shift_identity():
    """Adding c * regressor moves the estimate by c and leaves the SE unchanged (basis of the power calc)."""
    rng = np.random.default_rng(3); n = 60
    X = np.column_stack([np.ones(n), (np.arange(n) >= 45).astype(float)])
    Y = rng.standard_normal((4, n))
    b0, s0 = pc.hac_t(Y, X, 1); b1, s1 = pc.hac_t(Y + 0.7 * X[:, 1], X, 1)
    assert np.allclose(b1 - b0, 0.7) and np.allclose(s1, s0)


def test_v5_joint_hac_cov_and_wald_match_statsmodels():
    import statsmodels.api as sm
    import prod_v5_joint as pj
    rng = np.random.default_rng(3)
    n = 86
    X = np.column_stack([np.ones(n), (np.arange(n) > 70).astype(float), rng.standard_normal((n, 3))])
    Y = rng.standard_normal((4, n))
    J = [2, 3, 4]
    B, V = pj.hac_cov(Y, X, J)
    W = pj.wald(B, V)
    for i in range(4):
        r = sm.OLS(Y[i], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        np.testing.assert_allclose(B[i], r.params[J], atol=1e-12)
        np.testing.assert_allclose(V[i], r.cov_params()[np.ix_(J, J)], atol=1e-12)
        R = np.zeros((3, X.shape[1])); R[[0, 1, 2], J] = 1
        np.testing.assert_allclose(W[i], float(np.squeeze(r.wald_test(R, use_f=False, scalar=True).statistic)), rtol=1e-10)
