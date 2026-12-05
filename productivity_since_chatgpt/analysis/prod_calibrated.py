"""POST-HOC (draft v2, after the two external reviews of 2026-12-05; triage items 1-6 in
docs/notes/productivity_v1_critique_triage.md). Calibrated (size-corrected) inference for the
break design, the slope test and the which-normal comparisons. Nothing here was in the analysis
plan; every result is written out and reported, whichever way it comes out.

What it does
- Null DGPs (no break), each fitted to the 2005-22 pre-period of each series, order by AIC <= 4:
    fill      AR on 2005Q1-2022Q3 with the 7 pandemic quarters set to the pre-period mean (v1's DGP)
    pre2019   AR on 2005Q1-2019Q4 only (contiguous, no imputation)
    kalman    AR by exact ML (state space) on 2005Q1-2022Q3 with the pandemic quarters missing
    boot      the pre2019 AR with innovations resampled from its own residuals (not Gaussian)
- 20,000 series of the actual length (2005Q1-2026Q3) per DGP. On each, every statistic is computed
  exactly as on the data (OLS, Bartlett HAC with 4 lags and no df correction = statsmodels'
  cov_type="HAC"; pandemic quarters and any excluded quarters get their own dummies, so the HAC
  never treats quarters across a gap as adjacent).
- Calibrated two-sided critical values are the 50/90/95% quantiles of |t| under the null;
  calibrated intervals are est +/- cv * SE (test inversion: adding c * regressor to the data moves
  the estimate by c and leaves the residuals and SE unchanged); calibrated p = share of |t_null|
  >= |t_obs|; power at slope c = share of |t_null + c / SE_null| > cv90 (the same identity).
- Which normal?: post-2022Q4 mean minus regime mean with a seam-free variance,
  V(post mean) + V(regime mean), each Newey-West(4) within its own contiguous segment. Null:
  regime segment from an AR fitted to that regime, post segment from the fill DGP, independent
  (they are decades apart); for 2005-22 one continuous fill path. Sensitivity: the regime's own
  AR for both segments. BH q over the five regimes within each series.

Run (spark-5856, author-approved cores only):
  cd papers/p18_productivity_since_chatgpt/analysis && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    PYTHONPATH=../../../src:. taskset -c 0,2,3,4,10 ~/ai-labor-program/.venv/bin/python prod_calibrated.py
Writes output/cal_*.csv.
"""
from __future__ import annotations

import math
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from statsmodels.tsa.ar_model import AutoReg, ar_select_order
from statsmodels.tsa.statespace.sarimax import SARIMAX

import prod_analysis as pa

warnings.filterwarnings("ignore")
R = 20000
BURN = 200
SEED = pa.SEED + 2
LEVELS = (0.5, 0.9, 0.95)
SLOPE_GRID = np.round(np.arange(0, 4.001, 0.01), 2)
REPORT_SLOPES = (0.25, 0.4, 1.0, 1.7)
DGPS = ("fill", "pre2019", "kalman", "boot")
MAIN3 = ("bls_lp", "dtfp", "dtfp_util")
COMPONENTS = ("fernald_dLP", "CD", "LC", "dutil")


# ------------------------------------------------------------------ batch OLS + HAC
def calendar_scores(U: np.ndarray, t: np.ndarray | None) -> np.ndarray:
    """Place the n score columns (last axis) at their calendar positions t (integers, quarters from
    the first row) with zeros in missing quarters, so the Newey-West lag j pairs rows exactly j
    calendar quarters apart (v7 fix: with 2025Q4 absent, 2025Q3/2026Q1 are two lags apart, not one).
    t=None or a gap-free t returns U itself, so gap-free results are bit-identical."""
    if t is None:
        return U
    t = np.asarray(t, dtype=int) - int(t[0])
    if t[-1] == len(t) - 1:
        return U
    full = np.zeros(U.shape[:-1] + (t[-1] + 1,), dtype=U.dtype)
    full[..., t] = U
    return full


def hac_t(Y: np.ndarray, X: np.ndarray, j: int, L: int = 4, t: np.ndarray | None = None):
    """Coefficient j and its Newey-West SE (Bartlett, L lags, no small-sample factor) for every
    row of Y (R x n). Equal to statsmodels OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": L})
    row by row (tests/unit/test_pprod_calibrated.py). t: calendar positions of the rows when the
    sample has a gap (see calendar_scores); lag products then use calendar distances."""
    P = np.linalg.pinv(X)
    B = Y @ P.T
    E = Y - B @ X.T
    U = calendar_scores(E * P[j], t)
    return B[:, j], np.sqrt(nw_sum(U, L))


def nw_sum(U: np.ndarray, L: int) -> np.ndarray:
    """Bartlett-weighted long-run sum of the score rows U (R x n): sum u_t^2 + 2 sum_j w_j u_t u_{t-j},
    w_j = 1 - j/(L+1), pairs j COLUMNS apart (calendar quarters after calendar_scores)."""
    V = (U ** 2).sum(axis=1)
    for lag in range(1, L + 1):
        V += 2 * (1 - lag / (L + 1)) * (U[:, lag:] * U[:, :-lag]).sum(axis=1)
    return V


def mean_hac(Y: np.ndarray, X: np.ndarray | None = None, L: int = 4):
    """Mean (excluding dummied quarters) and its NW(L) SE within one contiguous segment."""
    n = Y.shape[1]
    X = np.ones((n, 1)) if X is None else X
    return hac_t(Y, X, 0, L)


# ------------------------------------------------------------------ designs on 2005Q1-2026Q3
def dummies(idx, periods):
    return pd.DataFrame({f"x{p}": (idx == p).astype(float) for p in periods if p in idx}, index=idx)


def designs(idx: pd.PeriodIndex) -> dict[str, tuple[np.ndarray, int]]:
    """Every design whose t statistic is calibrated: name -> (X, column of interest)."""
    q = lambda s: pd.Period(s, "Q")  # noqa: E731
    gap19 = list(pd.period_range("2020Q1", "2022Q3", freq="Q"))
    y23 = list(pd.period_range("2023Q1", "2023Q4", freq="Q"))
    out = {}

    def add(name, D, col):
        D = D.loc[:, (D != 0).any()]  # drop all-zero dummies
        out[name] = (D.values, list(D.columns).index(col))

    D = pa.design_X(idx); add("shift", D, "post")
    D = pa.design_X(idx, slope=True); add("slope", D, "slope"); add("slope_level", D, "post")
    # benchmark 2005Q1-2019Q4: 2020Q1-2022Q3 dummied (pandemic dummies are a subset)
    D = pa.design_X(idx); D = D[[c for c in D.columns if not c.startswith("d")]].join(dummies(idx, gap19))
    add("shift_pre2019", D, "post")
    Ds = pa.design_X(idx, slope=True); Ds = Ds[[c for c in Ds.columns if not c.startswith("d")]].join(dummies(idx, gap19))
    add("slope_pre2019", Ds, "slope")
    # post window from 2023Q1 (2022Q4 dummied)
    D = pa.design_X(idx, brk=q("2023Q1")).join(dummies(idx, [q("2022Q4")])); add("shift_post2023", D, "post")
    D = pa.design_X(idx, brk=q("2023Q1")); D = D[[c for c in D.columns if not c.startswith("d")]]
    D = D.join(dummies(idx, gap19 + [q("2022Q4")])); add("shift_pre2019_post2023", D, "post")
    # slope without the 2023 quarters
    D = pa.design_X(idx, slope=True).join(dummies(idx, y23)); add("slope_no2023", D, "slope")
    # eight-date family and sup-Wald (as in v1)
    for c in pd.period_range("2022Q4", "2024Q3", freq="Q"):
        add(f"shift_at_{c}", pa.design_X(idx, brk=c), "post")
    n = len(idx)
    for jj in range(int(math.ceil(0.15 * n)), int(math.floor(0.85 * n)) + 1):
        add(f"sw_{idx[jj]}", pa.design_X(idx, brk=idx[jj]), "post")
    return out


# ------------------------------------------------------------------ null DGPs
def ar_aic(x: np.ndarray):
    x = x - x.mean()
    sel = ar_select_order(x, maxlag=4, ic="aic", trend="n")
    p = len(sel.ar_lags) if sel.ar_lags is not None else 0
    if p:
        r = AutoReg(x, lags=p, trend="n").fit()
        return np.asarray(r.params), math.sqrt(r.sigma2), np.asarray(r.resid)
    return np.array([]), float(x.std(ddof=1)), x


def kalman_aic(x: pd.Series):
    best = None
    for p in range(5):
        m = SARIMAX(x.values, order=(p, 0, 0), trend="c").fit(disp=False)
        if best is None or m.aic < best[0]:
            best = (m.aic, p, m)
    _, p, m = best
    names = m.model.param_names
    phi = np.array([m.params[names.index(f"ar.L{i}")] for i in range(1, p + 1)])
    return phi, math.sqrt(m.params[names.index("sigma2")])


def fit_dgps(g: pd.Series) -> dict:
    pre = g.loc[pa.START:"2022Q3"].copy()
    fill = pre.copy(); fill[fill.index.isin(pa.PAND)] = pre[~pre.index.isin(pa.PAND)].mean()
    out = {}
    phi, s, _ = ar_aic(fill.values); out["fill"] = dict(phi=phi, sigma=s, resid=None)
    p19 = g.loc[pa.START:"2019Q4"].values
    phi, s, res = ar_aic(p19); out["pre2019"] = dict(phi=phi, sigma=s, resid=None)
    out["boot"] = dict(phi=phi, sigma=s, resid=res - res.mean())
    kx = pre.copy(); kx[kx.index.isin(pa.PAND)] = np.nan
    phi, s = kalman_aic(kx); out["kalman"] = dict(phi=phi, sigma=s, resid=None)
    return out


def simulate(d: dict, n: int, rng: np.random.Generator, reps: int = R) -> np.ndarray:
    T = n + BURN
    if d["resid"] is None:
        e = rng.standard_normal((reps, T)) * d["sigma"]
    else:
        e = rng.choice(d["resid"], size=(reps, T), replace=True)
    phi = d["phi"]; y = np.zeros((reps, T))
    for t in range(T):
        acc = e[:, t].copy()
        for i, ph in enumerate(phi):
            if t - 1 - i >= 0:
                acc += ph * y[:, t - 1 - i]
        y[:, t] = acc
    return y[:, BURN:]


# ------------------------------------------------------------------ one series x one DGP
def calib_row(est, se, tnull, label: dict) -> dict:
    a = np.abs(tnull); tobs = est / se
    row = {**label, "est": est, "se": se, "t_obs": tobs, "p_asy": 2 * (1 - _ncdf(abs(tobs))),
           "p_cal": float((a >= abs(tobs)).mean()), "size_nominal10": float((a > pa.Z90).mean())}
    for lv in LEVELS:
        cv = float(np.quantile(a, lv))
        row[f"cv{int(lv * 100)}"] = cv
        row[f"lo{int(lv * 100)}"] = est - cv * se
        row[f"hi{int(lv * 100)}"] = est + cv * se
    return row


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def run_series_dgp(args):
    k, dgp, y_obs, idx_str, dpar, seed = args
    idx = pd.PeriodIndex(idx_str, freq="Q")
    D = designs(idx)
    rng = np.random.default_rng(seed)
    Y = simulate(dpar, len(idx), rng)
    rows, power = [], []
    stats_null, stats_obs = {}, {}
    for name, (X, j) in D.items():
        b0, s0 = hac_t(Y, X, j); bo, so = hac_t(y_obs[None, :], X, j)
        stats_null[name] = (b0 / s0, s0); stats_obs[name] = (bo[0], so[0])
    lab = dict(series=k, dgp=dgp, ar_order=len(dpar["phi"]), sigma=dpar["sigma"],
               phi=";".join(f"{v:.3f}" for v in dpar["phi"]), reps=R, seed=seed)
    for name in ["shift", "slope", "slope_level", "shift_pre2019", "slope_pre2019", "shift_post2023",
                 "shift_pre2019_post2023", "slope_no2023"]:
        rows.append(calib_row(*stats_obs[name], stats_null[name][0], {**lab, "stat": name}))
    # families: eight dates (max |t|) and sup-Wald (max t^2)
    fam8 = [n for n in D if n.startswith("shift_at_")]
    T8 = np.max(np.abs(np.column_stack([stats_null[n][0] for n in fam8])), axis=1)
    o8 = max(abs(stats_obs[n][0] / stats_obs[n][1]) for n in fam8)
    sw = [n for n in D if n.startswith("sw_")]
    SW = np.max(np.column_stack([stats_null[n][0] for n in sw]) ** 2, axis=1)
    osw_all = [(stats_obs[n][0] / stats_obs[n][1]) ** 2 for n in sw]
    osw = max(osw_all)
    rows.append({**lab, "stat": "max|t|_8dates", "t_obs": o8, "p_cal": float((T8 >= o8).mean()),
                 "cv90": float(np.quantile(T8, 0.9))})
    rows.append({**lab, "stat": "supW_2005", "t_obs": osw, "p_cal": float((SW >= osw).mean()),
                 "cv90": float(np.quantile(SW, 0.9)), "date": sw[int(np.argmax(osw_all))][3:]})
    # power for the slope tests and the shift (identity: t(c) = t0 + c / se0)
    for name in ["slope", "slope_pre2019", "slope_no2023", "shift"]:
        t0, s0 = stats_null[name]; cv = float(np.quantile(np.abs(t0), 0.9))
        for c in SLOPE_GRID:
            tc = t0 + c / s0
            power.append({**lab, "stat": name, "true_value": float(c),
                          "power_cal10": float((np.abs(tc) > cv).mean()),
                          "power_asy10": float((np.abs(tc) > pa.Z90).mean()), "cv90": cv})
    return rows, power


# ------------------------------------------------------------------ which normal (seam-free)
def which_normal(series: dict, dgp_fill: dict, rng_seed: int):
    rows = []
    for si, (k, g) in enumerate(series.items()):
        g = g.dropna()
        post = g.loc[str(pa.BREAK):]; npost = len(post)
        mp, sp = mean_hac(post.values[None, :])
        for ri, (reg, (a0, b0)) in enumerate(pa.REGIMES.items()):
            seg = g.loc[a0:b0]
            if len(seg) == 0:
                continue
            idx = seg.index
            Xr = pa.design_X(idx); Xr = Xr[["const"] + [c for c in Xr.columns if c.startswith("d")]]
            Xr = Xr.loc[:, (Xr != 0).any()].values
            mr, sr = mean_hac(seg.values[None, :], Xr)
            est, se = mp[0] - mr[0], math.sqrt(sp[0] ** 2 + sr[0] ** 2)
            rng = np.random.default_rng(rng_seed + 100 * si + ri)
            segfill = seg.copy(); segfill[segfill.index.isin(pa.PAND)] = seg[~seg.index.isin(pa.PAND)].mean()
            phi_r, s_r, _ = ar_aic(segfill.values)
            dreg = dict(phi=phi_r, sigma=s_r, resid=None)
            tn = {}
            if reg == "2005-22":
                Y = simulate(dgp_fill[k], len(seg) + npost, rng)
                Yr, Yp = Y[:, :len(seg)], Y[:, len(seg):]
                YrA = YpA = None
            else:
                Yr = simulate(dreg, len(seg), rng); Yp = simulate(dgp_fill[k], npost, rng)
                YrA, YpA = Yr, simulate(dreg, npost, rng)
            m1, s1 = mean_hac(Yp); m2, s2 = mean_hac(Yr, Xr)
            tn["main"] = (m1 - m2) / np.sqrt(s1 ** 2 + s2 ** 2)
            if YrA is not None:
                m1, s1 = mean_hac(YpA); tn["regime_ar_both"] = (m1 - m2) / np.sqrt(s1 ** 2 + s2 ** 2)
            base = calib_row(est, se, tn["main"], dict(series=k, regime=reg, n_regime=len(seg), n_post=npost,
                                                         regime_mean=mr[0], post_mean=mp[0],
                                                         regime_ar_order=len(phi_r), reps=R))
            if "regime_ar_both" in tn:
                alt = calib_row(est, se, tn["regime_ar_both"], {})
                base.update({"alt_cv90": alt["cv90"], "alt_lo90": alt["lo90"], "alt_hi90": alt["hi90"],
                             "alt_p_cal": alt["p_cal"]})
            rows.append(base)
    W = pd.DataFrame(rows)
    W["q_bh_cal"] = np.nan; W["q_bh_asy"] = np.nan
    for k, gg in W.groupby("series"):
        W.loc[gg.index, "q_bh_cal"] = pa.bh(gg.p_cal.values)
        W.loc[gg.index, "q_bh_asy"] = pa.bh(gg.p_asy.values)
    return W


def main():
    f = pa.load_fernald(); lp = pa.load_bls_lp()
    allser = {"bls_lp": lp, "dtfp": f.dtfp, "dtfp_util": f.dtfp_util, "fernald_dLP": f.dLP,
              "CD": f.CD, "LC": f.LC, "dutil": f.dutil}
    jobs, fits = [], {}
    for si, k in enumerate(MAIN3 + COMPONENTS):
        g = allser[k].dropna(); gs = g.loc[pa.START:]
        fits[k] = fit_dgps(g)
        for di, dgp in enumerate(DGPS if k in MAIN3 else ("fill",)):
            jobs.append((k, dgp, gs.values.astype(float), gs.index.astype(str).tolist(), fits[k][dgp],
                         SEED + 1000 * si + di))
    rows, power = [], []
    with ProcessPoolExecutor(max_workers=5) as ex:
        for r_, p_ in ex.map(run_series_dgp, jobs):
            rows += r_; power += p_
            print(r_[0]["series"], r_[0]["dgp"], "done", flush=True)
    C = pd.DataFrame(rows); P = pd.DataFrame(power)
    C.to_csv(pa.OUT / "cal_break_slope.csv", index=False)
    P.to_csv(pa.OUT / "cal_power.csv", index=False)
    # power summary: report slopes and the 80% MDE (smallest grid value with power >= 0.8)
    summ = []
    for (k, dgp, st), gg in P.groupby(["series", "dgp", "stat"]):
        gg = gg.sort_values("true_value")
        row = {"series": k, "dgp": dgp, "stat": st, "cv90": gg.cv90.iloc[0]}
        for c in REPORT_SLOPES:
            z = gg[np.isclose(gg.true_value, c)].iloc[0]
            row[f"power_cal_{c}"] = z.power_cal10; row[f"power_asy_{c}"] = z.power_asy10
        ok = gg[gg.power_cal10 >= 0.8]
        row["mde80_cal"] = float(ok.true_value.iloc[0]) if len(ok) else np.nan
        summ.append(row)
    pd.DataFrame(summ).to_csv(pa.OUT / "cal_power_summary.csv", index=False)
    W = which_normal({k: allser[k] for k in MAIN3 + ("CD",)}, {k: fits[k]["fill"] for k in MAIN3 + ("CD",)},
                     SEED + 50000)
    W.to_csv(pa.OUT / "cal_which_normal.csv", index=False)
    print(pd.DataFrame(summ).round(3).to_string())
    print(C[C.dgp == "fill"][["series", "stat", "est", "lo90", "hi90", "p_asy", "p_cal", "cv90"]].round(3).to_string())
    print(W[["series", "regime", "est", "se", "lo90", "hi90", "p_cal", "q_bh_cal", "cv90", "alt_lo90", "alt_hi90"]].round(3).to_string())


if __name__ == "__main__":
    main()
