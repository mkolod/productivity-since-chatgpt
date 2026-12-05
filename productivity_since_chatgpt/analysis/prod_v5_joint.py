"""POST-HOC, author request (2026-12-05, for draft v5). Nothing here was in the analysis plan; every
result is written out and reported, whichever way it comes out.

Cyclical regressors entered TOGETHER in the break model (Table 7 adds them one at a time):
  output per hour: change in unemployment over 4 quarters (dU4), capital deepening (CD), utilization (dutil)
  TFP:             dU4 and dutil (capital deepening is not part of TFP)
Same sample and model as Table 7 (prod_analysis.py block "E"): growth on a constant, a post-2022Q4 dummy
and pandemic dummies 2020Q2-2021Q4; 2005Q1-2026Q3 without 2025Q4 (the quarter is dropped, as in
Table 7, so the asymptotic numbers reproduce Table 7 exactly); Newey-West(4) without small-sample factor,
lag products on calendar distances (2025Q3 and 2026Q1 are two lags apart; fixed in v7, drafts v1-v6.1
summed products over the retained rows).

For each series:
- every coefficient of the joint model (break dummy and each regressor) with asymptotic and calibrated
  90% intervals; calibration exactly as in prod_calibrated.py (same four null fits, same seeds, so the
  same 20,000 draws; the simulated 2005Q1-2026Q3 path is computed on the same rows as the data, i.e.
  2025Q4 dropped). The simulated slopes are all zero, so each simulated t is centered on its own
  generating value; (b_j - beta_j)/SE does not depend on beta_j, and est +/- cv * SE inverts the
  calibrated test (as for the shift). The joint Wald test of the indicators is unchanged by adding
  the intercept, break or pandemic columns to y, so the null's mean and break don't matter (v7 wording;
  v6.1 claimed invariance to any design column, which is too broad);
- a joint HAC Wald test of the added regressors, asymptotic chi2(q) p and calibrated p (share of
  null Wald >= observed);
- adjusted R2 of the break-only model and of the joint model (same quarters);
- the change in the break coefficient and its exact split: b_base - b_joint = sum_j beta_j * delta_j,
  with delta_j the post-dummy coefficient of regressor j on the break-only design (omitted-variable
  identity; co-movement, not attribution).

Run (spark-5856, author-approved cores only):
  cd papers/p18_productivity_since_chatgpt/analysis && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    PYTHONPATH=../../../src:. taskset -c 0,2,3,4,10 ~/ai-labor-program/.venv/bin/python prod_v5_joint.py
Writes output/v5_joint_coefs.csv, output/v5_joint_summary.csv.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

import prod_analysis as pa
import prod_calibrated as pc

REGS = {"bls_lp": ["dU4", "CD", "dutil"], "dtfp": ["dU4", "dutil"]}
SI = {"bls_lp": 0, "dtfp": 1}  # series index in prod_calibrated.main -> identical seeds and draws


def hac_cov(Y: np.ndarray, X: np.ndarray, J: list[int], L: int = 4, t: np.ndarray | None = None):
    """Coefficients J and their Newey-West(L) covariance (Bartlett, no small-sample factor) for
    every row of Y (R x n): returns B (R x q), V (R x q x q). Equal to statsmodels
    OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": L}).cov_params() block (tests) when the rows
    are consecutive quarters; t gives calendar positions when they are not (v7 fix)."""
    P = np.linalg.pinv(X)
    B = Y @ P.T
    E = Y - B @ X.T
    U = pc.calendar_scores(E[:, None, :] * P[J][None, :, :], t)  # R x q x n (calendar positions)
    V = np.einsum("rqn,rpn->rqp", U, U)
    for lag in range(1, L + 1):
        G = np.einsum("rqn,rpn->rqp", U[:, :, lag:], U[:, :, :-lag])
        V += (1 - lag / (L + 1)) * (G + G.transpose(0, 2, 1))
    return B[:, J], V


def wald(B: np.ndarray, V: np.ndarray) -> np.ndarray:
    return np.einsum("rq,rq->r", B, np.linalg.solve(V, B[:, :, None])[:, :, 0])


def cal_pos(idx: pd.PeriodIndex) -> np.ndarray:
    """Calendar position of each row, in quarters from the first."""
    return np.array([(p - idx[0]).n for p in idx], dtype=int)


def sample(k: str):
    f = pa.load_fernald(); lp = pa.load_bls_lp(); dU4 = pa.load_unemp_d4()
    g = {"bls_lp": lp, "dtfp": f.dtfp}[k].dropna()
    gs = g.loc[pa.START:]
    Xall = pd.DataFrame({"dutil": f.dutil, "dU4": dU4, "CD": f.CD}).reindex(gs.index)
    keep = Xall[["dutil", "dU4", "CD"]].notna().all(axis=1).values  # Table 7's common sample
    return g, gs, Xall, keep


def run_one(args):
    k, dgp, seed = args[:3]
    calendar = args[3] if len(args) > 3 else True  # False only in prod_v7_hac_fix.py (old pairing)
    g, gs, Xall, keep = sample(k)
    idx = gs.index[keep]; y = gs.values[keep].astype(float)
    regs = REGS[k]
    X0 = pa.design_X(idx); X1 = pa.design_X(idx, extra=Xall.loc[idx, regs])
    cols1 = list(X1.columns); jpost = cols1.index("post"); J = [cols1.index(r) for r in regs]
    dpar = pc.fit_dgps(g)[dgp]
    rng = np.random.default_rng(seed)
    Y = pc.simulate(dpar, len(gs), rng)[:, keep]  # same call and seed as prod_calibrated.main
    lab = dict(series=k, dgp=dgp, ar_order=len(dpar["phi"]), reps=pc.R, seed=seed, n=len(idx))
    t = cal_pos(idx) if calendar else None  # 2025Q4 is absent: Newey-West lags on calendar distances (v7 fix)
    rows = []
    b0, s0 = pc.hac_t(Y, X0.values, list(X0.columns).index("post"), t=t)
    bo, so = pc.hac_t(y[None, :], X0.values, list(X0.columns).index("post"), t=t)
    rows.append(pc.calib_row(bo[0], so[0], b0 / s0, {**lab, "model": "break_only", "term": "post"}))
    for term in ["post"] + regs:
        j = cols1.index(term)
        b0, s0 = pc.hac_t(Y, X1.values, j, t=t); bo, so = pc.hac_t(y[None, :], X1.values, j, t=t)
        rows.append(pc.calib_row(bo[0], so[0], b0 / s0, {**lab, "model": "joint", "term": term}))
    Bn, Vn = hac_cov(Y, X1.values, J, t=t); Wn = wald(Bn, Vn)
    Bo, Vo = hac_cov(y[None, :], X1.values, J, t=t); Wo = float(wald(Bo, Vo)[0])
    summ = {**lab, "q": len(J), "wald": Wo, "p_wald_asy": float(stats.chi2.sf(Wo, len(J))),
            "p_wald_cal": float((Wn >= Wo).mean()), "wald_cv90_cal": float(np.quantile(Wn, 0.9)),
            "wald_cv90_asy": float(stats.chi2.ppf(0.9, len(J)))}
    return rows, summ, jpost


def deterministic(k: str) -> dict:
    """Adjusted R2, the change in the break coefficient and its exact omitted-variable split."""
    g, gs, Xall, keep = sample(k)
    idx = gs.index[keep]; y = pd.Series(gs.values[keep].astype(float), index=idx)
    regs = REGS[k]
    X0 = pa.design_X(idx); X1 = pa.design_X(idx, extra=Xall.loc[idx, regs])
    r0 = sm.OLS(y, X0).fit(); r1 = sm.OLS(y, X1).fit()
    # adjusted R2 also without the pandemic dummies' fit: R2 of y net of pandemic quarters
    nonp = ~idx.isin(pa.PAND)
    out = {"series": k, "n": len(idx), "adjr2_base": r0.rsquared_adj, "adjr2_joint": r1.rsquared_adj,
           "r2_base": r0.rsquared, "r2_joint": r1.rsquared,
           "b_base": r0.params["post"], "b_joint": r1.params["post"]}
    # adjusted R2 on the non-pandemic quarters only (the 7 dummies fit their quarters exactly)
    n_np = int(nonp.sum())
    for nm, r, kx in [("base", r0, X0.shape[1]), ("joint", r1, X1.shape[1])]:
        e = r.resid[nonp]; yy = y[nonp]
        k_np = kx - len([p for p in pa.PAND if p in idx])
        r2 = 1 - (e ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
        out[f"adjr2_np_{nm}"] = 1 - (1 - r2) * (n_np - 1) / (n_np - k_np)
    out["db"] = out["b_base"] - out["b_joint"]; out["db_share"] = out["db"] / out["b_base"]
    tot = 0.0
    for x in regs:
        d = sm.OLS(Xall.loc[idx, x], X0).fit().params["post"]
        c = r1.params[x] * d; tot += c
        out[f"delta_{x}"] = d; out[f"contrib_{x}"] = c; out[f"contrib_share_{x}"] = c / out["b_base"]
    assert abs(tot - out["db"]) < 1e-10, "omitted-variable identity fails"
    return out


def main():
    jobs = [(k, dgp, pc.SEED + 1000 * SI[k] + di) for k in REGS for di, dgp in enumerate(pc.DGPS)]
    rows, summ = [], []
    with ProcessPoolExecutor(max_workers=5) as ex:
        for r_, s_, _ in ex.map(run_one, jobs):
            rows += r_; summ.append(s_)
    C = pd.DataFrame(rows); S = pd.DataFrame(summ)
    Dt = pd.DataFrame([deterministic(k) for k in REGS])
    S = S.merge(Dt, on=["series", "n"])
    # reproduction checks against Table 7 (prod_analysis block E, asymptotic HAC(4))
    E = pd.read_csv(pa.OUT / "E_exogenous_regressors.csv")
    for k, spec in [("bls_lp", "base"), ("dtfp", "base"), ("dtfp", "+dutil+dU4")]:
        e = E[(E.series == k) & (E.spec == spec) & (E.hac == "hac4")].iloc[0]
        c = C[(C.series == k) & (C.dgp == "fill") & (C.term == "post") &
              (C.model == ("break_only" if spec == "base" else "joint"))].iloc[0]
        assert abs(c.est - e.b_est) < 1e-10 and abs(c.se - e.b_se) < 1e-10, (k, spec)
    C.to_csv(pa.OUT / "v5_joint_coefs.csv", index=False)
    S.to_csv(pa.OUT / "v5_joint_summary.csv", index=False)
    print(C[C.dgp == "fill"][["series", "model", "term", "est", "se", "p_asy", "p_cal", "lo90", "hi90", "cv90"]].round(3).to_string())
    print(S.round(4).T.to_string())


if __name__ == "__main__":
    main()
