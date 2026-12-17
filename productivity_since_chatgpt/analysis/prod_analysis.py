"""US productivity since ChatGPT: sections W, A, B, sup-Wald, E, F and the power study of
docs/notes/productivity_paper_analysis_plan.md (plan + amendment 1). Exploratory throughout.

Run (one core):
  PYTHONPATH=src .venv/bin/python productivity_since_chatgpt/analysis/prod_analysis.py
Writes tidy CSVs to productivity_since_chatgpt/analysis/output/.
"""
from __future__ import annotations

import json
import math
import warnings
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.ar_model import ar_select_order

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = Path(__file__).resolve().parent / "output"
OUT.mkdir(exist_ok=True)
Z90 = 1.6448536269514722
SEED = 20261205
BREAK = pd.Period("2022Q4", "Q")
PAND = list(pd.period_range("2020Q2", "2021Q4", freq="Q"))
START = pd.Period("2005Q1", "Q")
FERNALD = RAW / "sffed_tfp/2026-12-17/quarterly_tfp.xlsx"  # produced 11 Dec 2026; v8.5 used 2026-11-12 (6 Nov)
# BLS Public Data API pull after the 8 Dec 2026 release (fetch_bls_api.py); identical to the
# 2026-11-29 bulk vintage (pr.data.1.AllData) in every quarter except the revised 2026Q3.
BLS_PR = RAW / "bls_productivity/2026-12-09/pr.data.PRS85006093.api.tsv"
REGIMES = {"1947-73": ("1947Q2", "1972Q4"), "1947-2004": ("1947Q2", "2004Q4"),
           "1973-95": ("1973Q1", "1994Q4"), "1995-2004": ("1995Q1", "2004Q4"),
           "2005-22": ("2005Q1", "2022Q3")}


# ------------------------------------------------------------------ data
def load_fernald() -> pd.DataFrame:
    f = pd.read_excel(FERNALD, "quarterly", header=1)
    f = f[f.date.astype(str).str.match(r"^\d{4}:Q\d$")].copy()
    f.index = pd.PeriodIndex(f.date.str.replace(":", "-"), freq="Q")
    f = f.drop(columns="date").apply(pd.to_numeric, errors="coerce")
    f["CD"] = f.alpha * (f.dk - f.dhours)
    f["LC"] = (1 - f.alpha) * f.dLQ
    return f


def load_bls_lp() -> pd.Series:
    b = pd.read_csv(BLS_PR, sep="\t", dtype=str)
    b.columns = [c.strip() for c in b.columns]
    b["series_id"] = b.series_id.str.strip()
    b = b[(b.series_id == "PRS85006093") & b.period.isin(["Q01", "Q02", "Q03", "Q04"])]
    b.index = pd.PeriodIndex(b.year + "Q" + b.period.str[-1], freq="Q")
    lvl = b.value.astype(float).sort_index()
    return (400 * np.log(lvl).diff()).dropna().rename("bls_lp")


def load_unemp_d4() -> pd.Series:
    d = RAW / "fred_us/2026-11-26"
    ce = pd.read_csv(d / "CE16OV.csv", parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    lf = pd.read_csv(d / "CLF16OV.csv", parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    u = 100 * (1 - ce / lf)
    uq = u.groupby(u.index.to_period("Q")).agg(["mean", "count"])
    uq = uq[uq["count"] == 3]["mean"]
    return calendar_d4(uq).rename("dU4")


def calendar_d4(s: pd.Series) -> pd.Series:
    """Four-quarter change on calendar dates. Missing quarters (2025Q4: only two months published)
    stay missing; the series is reindexed to the full quarterly range BEFORE the shift, so a gap never
    turns a four-quarter change into a five-quarter one (bug in v1-v5, fixed in v6)."""
    full = s.reindex(pd.period_range(s.index.min(), s.index.max(), freq="Q"))
    return (full - full.shift(4)).dropna()


# ------------------------------------------------------------------ regression helpers
def slag(n: int) -> int:
    return math.ceil(1.3 * math.sqrt(n))


def design_X(idx: pd.PeriodIndex, brk=BREAK, slope=False, extra: pd.DataFrame | None = None):
    X = pd.DataFrame({"const": 1.0, "post": (idx >= brk).astype(float)}, index=idx)
    if slope:
        tau = np.array([(p - brk).n if p >= brk else 0 for p in idx], dtype=float)
        X["slope"] = tau / 4.0
    for p in PAND:
        if p in idx:
            X[f"d{p}"] = (idx == p).astype(float)
    if extra is not None:
        X = X.join(extra)
    return X


def calendar_hac_cov(X: np.ndarray, e: np.ndarray, t: np.ndarray, L: int) -> np.ndarray:
    """Newey-West(L) covariance (Bartlett, no small-sample factor) with lag products on calendar
    distances: scores sit at calendar positions t with zeros in missing quarters. Equals statsmodels'
    HAC covariance when t has no gap (tests)."""
    t = np.asarray(t, dtype=int) - int(t[0])
    S = np.zeros((t[-1] + 1, X.shape[1])); S[t] = X * e[:, None]
    M = S.T @ S
    for lag in range(1, L + 1):
        G = S[lag:].T @ S[:-lag]
        M += (1 - lag / (L + 1)) * (G + G.T)
    Q = np.linalg.inv(X.T @ X)
    return Q @ M @ Q


def fit(y: pd.Series, X: pd.DataFrame, lags: int):
    """OLS with Newey-West(lags) standard errors. On a consecutive quarterly sample this is exactly
    statsmodels' HAC fit (unchanged results). When quarters are missing inside the sample (2025Q4 in
    Table 7), lag products use calendar distances (v7 fix; drafts v1-v6.1 paired retained rows)."""
    ok = y.notna() & X.notna().all(axis=1)
    yy, XX = y[ok], X[ok]
    idx = yy.index
    t = np.array([(p - idx[0]).n for p in idx], dtype=int) if isinstance(idx, pd.PeriodIndex) else None
    if t is None or t[-1] == len(t) - 1:
        return sm.OLS(yy, XX).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    r = sm.OLS(yy, XX).fit()
    V = calendar_hac_cov(XX.values, r.resid.values, t, lags)
    from scipy import stats
    bse = pd.Series(np.sqrt(np.diag(V)), index=XX.columns)
    z = r.params / bse
    return SimpleNamespace(params=r.params, bse=bse, tvalues=z,
                           pvalues=pd.Series(2 * stats.norm.sf(np.abs(z)), index=XX.columns),
                           nobs=r.nobs, cov=pd.DataFrame(V, index=XX.columns, columns=XX.columns))


def coef(r, name: str) -> dict:
    b, se = r.params[name], r.bse[name]
    return {"est": b, "se": se, "lo90": b - Z90 * se, "hi90": b + Z90 * se, "p": r.pvalues[name]}


def bh(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    q = np.empty(m); prev = 1.0
    for rank, i in reversed(list(enumerate(o, start=1))):
        prev = min(prev, p[i] * m / rank); q[i] = prev
    return q


def block_e(f: pd.DataFrame, lp: pd.Series) -> None:
    """E: full-sample exogenous regressors, no break interactions (Table 7)."""
    dU4 = load_unemp_d4()
    Xall = pd.DataFrame({"dutil": f.dutil, "dU4": dU4, "CD": f.CD})
    specs = {"base": [], "+dutil": ["dutil"], "+dU4": ["dU4"], "+CD": ["CD"], "+dutil+dU4": ["dutil", "dU4"]}
    rowsE = []
    for k, g in {"bls_lp": lp, "dtfp": f.dtfp.dropna()}.items():
        gs = g.loc[START:]
        common = gs.index[Xall.reindex(gs.index)[["dutil", "dU4", "CD"]].notna().all(axis=1)]
        for sp, xs in specs.items():
            if sp == "+CD" and k != "bls_lp":
                continue
            ys = gs.loc[common]
            X = design_X(ys.index, extra=Xall.reindex(ys.index)[xs] if xs else None)
            for lab, L in [("hac4", 4), ("hacS", slag(len(ys)))]:
                r = fit(ys, X, L)
                row = {"series": k, "spec": sp, "hac": lab, "lags": L, "n": int(r.nobs),
                       "last": str(ys.index[-1]), **{f"b_{kk}": v for kk, v in coef(r, "post").items()}}
                for x in xs:
                    row.update({f"{x}_{kk}": v for kk, v in coef(r, x).items()})
                rowsE.append(row)
    pd.DataFrame(rowsE).to_csv(OUT / "E_exogenous_regressors.csv", index=False)


def main():
    f = load_fernald()
    lp = load_bls_lp()
    T = f.dtfp.dropna().index[-1]
    T_lp = lp.index[-1]
    series = {"bls_lp": lp, "fernald_dLP": f.dLP, "dtfp": f.dtfp, "dtfp_util": f.dtfp_util,
              "dutil": f.dutil, "CD": f.CD, "LC": f.LC}
    meta = {"T_fernald": str(T), "T_bls_lp": str(T_lp),
            "post_quarters_fernald": (T - BREAK).n + 1, "post_quarters_bls": (T_lp - BREAK).n + 1}

    # ---------------- A: identity checks
    a = f.loc["1947Q2":T]
    ident = {"dLP=dY-dhours": (a.dLP - (a.dY - a.dhours)).abs().max(),
             "dLP=CD+LC+dtfp": (a.dLP - (a.CD + a.LC + a.dtfp)).abs().max(),
             "dtfp=dutil+dtfp_util": (a.dtfp - (a.dutil + a.dtfp_util)).abs().max()}
    meta["identity_max_abs_residual"] = ident
    resid = (a.dLP - (a.CD + a.LC + a.dtfp))
    if ident["dLP=CD+LC+dtfp"] > 0.01:
        series["residual_A"] = (f.dLP - (f.CD + f.LC + f.dtfp))
    if ident["dtfp=dutil+dtfp_util"] > 0.01:
        series["residual_util"] = (f.dtfp - (f.dutil + f.dtfp_util))
    meta["identity_resid_mean_2005_22"] = float(resid.loc["2005Q1":"2022Q3"].mean())

    # ---------------- A: design for each component
    rowsA = []
    for k, g in series.items():
        g = g.dropna(); gs = g.loc[START:]
        for lab, L in [("hac4", 4), ("hacS", slag(len(gs)))]:
            r = fit(gs, design_X(gs.index), L)
            pre = gs.loc[:"2022Q3"]; pre = pre[~pre.index.isin(PAND)]
            rowsA.append({"series": k, "hac": lab, "lags": L, "n": int(r.nobs),
                          "pre_mean_2005_22_expand": pre.mean(), "post_mean": gs.loc[BREAK:].mean(),
                          "mean_1995_2004": g.loc["1995Q1":"2004Q4"].mean(),
                          "mean_1947_2004": g.loc[:"2004Q4"].mean(),
                          "mean_1947_73": g.loc[:"1972Q4"].mean(), **coef(r, "post")})
    A = pd.DataFrame(rowsA)
    a4 = A[A.hac == "hac4"].set_index("series")
    comp = ["CD", "LC", "dtfp"] + (["residual_A"] if "residual_A" in a4.index else [])
    meta["A_sum_of_component_shifts"] = float(a4.loc[comp, "est"].sum())
    meta["A_dLP_shift"] = float(a4.loc["fernald_dLP", "est"])
    A["share_of_dLP_shift"] = A.est / meta["A_dLP_shift"]
    A.to_csv(OUT / "A_growth_accounting.csv", index=False)

    # ---------------- W: which normal?
    rowsW = []
    post_sl = slice(str(BREAK), None)
    for k, g in series.items():
        if k.startswith("residual"):
            continue
        g = g.dropna()
        for reg, (a0, b0) in REGIMES.items():
            pre = g.loc[a0:b0]
            if len(pre) == 0:
                continue
            s = pd.concat([pre, g.loc[post_sl]])
            X = design_X(s.index)
            for lab, L in [("hac4", 4), ("hacS", slag(len(s)))]:
                r = fit(s, X, L)
                pm = pre[~pre.index.isin(PAND)].mean()
                rowsW.append({"series": k, "regime": reg, "hac": lab, "lags": L, "n": int(r.nobs),
                              "regime_mean": pm, "post_mean": g.loc[post_sl].mean(),
                              **coef(r, "post")})
    W = pd.DataFrame(rowsW)
    W["q_bh_within_series"] = np.nan
    for (k, h), gg in W.groupby(["series", "hac"]):
        W.loc[gg.index, "q_bh_within_series"] = bh(gg.p.values)
    W["ci90_inside_pm_delta"] = (W.lo90 > -0.5) & (W.hi90 < 0.5)
    W.to_csv(OUT / "W_which_normal.csv", index=False)

    # ---------------- B1, B3
    main3 = {"bls_lp": lp, "dtfp": f.dtfp.dropna(), "dtfp_util": f.dtfp_util.dropna()}
    rowsB1, rowsB3 = [], []
    for k, g in main3.items():
        gs = g.loc[START:]
        for lab, L in [("hac4", 4), ("hacS", slag(len(gs)))]:
            X = design_X(gs.index, slope=True)
            r = fit(gs, X, L)
            last = gs.index[-1]; tauT = (last - BREAK).n / 4
            fit_brk = r.params["const"] + r.params["post"]
            rowsB1.append({"series": k, "hac": lab, "lags": L, "n": int(r.nobs),
                           "post_n_effective": int((gs.index >= BREAK).sum()),
                           **{f"b_{kk}": v for kk, v in coef(r, "post").items()},
                           **{f"c_{kk}": v for kk, v in coef(r, "slope").items()},
                           "fitted_2022Q4": fit_brk, "fitted_last": fit_brk + r.params["slope"] * tauT,
                           "last": str(last), "MDE_slope_80pct_10pct": 2.487 * r.bse["slope"],
                           "MDE_implied_extra_growth_at_last": 2.487 * r.bse["slope"] * tauT})
        cands = pd.period_range("2022Q4", "2024Q3", freq="Q")
        ps = []
        for c in cands:
            r = fit(gs, design_X(gs.index, brk=c, slope=True), 4)
            cc = coef(r, "slope"); ps.append(cc["p"])
            rowsB3.append({"series": k, "break": str(c), "post_n": int((gs.index >= c).sum()),
                           **{f"c_{kk}": v for kk, v in cc.items()},
                           **{f"b_{kk}": v for kk, v in coef(r, "post").items()}})
        for row in rowsB3[-len(cands):]:
            row["bonferroni_p_family"] = min(1.0, len(cands) * min(ps))
    pd.DataFrame(rowsB1).to_csv(OUT / "B1_slope_break.csv", index=False)
    pd.DataFrame(rowsB3).to_csv(OUT / "B3_slope_bonferroni.csv", index=False)

    # ---------------- B2
    rowsB2, distB2 = [], []
    for k, g in main3.items():
        a4q = g.rolling(4).mean()
        S = a4q - a4q.shift(8)
        bad = pd.Series(False, index=g.index)
        for t in g.index:
            win = pd.period_range(t - 11, t, freq="Q")
            bad[t] = any(p in PAND for p in win)
        Sd = S[(S.index >= pd.Period("1950Q1", "Q")) & ~bad].dropna()
        last = g.index[-1]; kq = (last - BREAK).n
        m95 = pd.Period("1995Q1", "Q") + kq
        sT, s95 = S[last], S[m95]
        in95 = S.loc["1995Q1":"2004Q4"]
        rowsB2.append({"series": k, "last": str(last), "k_quarters": kq, "S_last": sT,
                       "S_last_percentile": 100 * (Sd < sT).mean() + 50 * (Sd == sT).mean(),
                       "match_1995": str(m95), "S_1995_match": s95,
                       "S_1995_match_percentile": 100 * (Sd < s95).mean(),
                       "S_1995_2004_mean": in95.mean(), "S_1995_2004_min": in95.min(),
                       "S_1995_2004_max": in95.max(), "n_reference": len(Sd),
                       "a4_last": a4q[last], "a4_last_minus8": a4q[last - 8]})
        distB2.append(pd.DataFrame({"series": k, "quarter": Sd.index.astype(str), "S": Sd.values}))
    pd.DataFrame(rowsB2).to_csv(OUT / "B2_acceleration_stat.csv", index=False)
    pd.concat(distB2).to_csv(OUT / "B2_reference_distribution.csv", index=False)

    # ---------------- sup-Wald (Andrews), 15% trimming
    rng = np.random.default_rng(SEED)
    sims, ngrid = 20000, 2000
    r_grid = np.arange(1, ngrid) / ngrid
    keep = (r_grid >= 0.15) & (r_grid <= 0.85)
    supstat = np.empty(sims)
    for i0 in range(0, sims, 1000):
        e = rng.standard_normal((1000, ngrid)) / math.sqrt(ngrid)
        Wp = np.cumsum(e, axis=1)
        Bb = Wp[:, :-1] - r_grid[None, :] * Wp[:, -1:]
        supstat[i0:i0 + 1000] = (Bb[:, keep] ** 2 / (r_grid[keep] * (1 - r_grid[keep]))).max(axis=1)
    cv = {f"cv{int(100*q)}": float(np.quantile(supstat, 1 - q)) for q in (0.10, 0.05, 0.01)}
    rowsSW = []
    for k, g in main3.items():
        for lab, s0 in [("2005-", START), ("1947-", pd.Period("1947Q2", "Q"))]:
            gs = g.loc[s0:].dropna(); n = len(gs); Wl = []
            for j in range(int(math.ceil(0.15 * n)), int(math.floor(0.85 * n)) + 1):
                r = fit(gs, design_X(gs.index, brk=gs.index[j]), 4)
                Wl.append((r.tvalues["post"] ** 2, str(gs.index[j]), r.params["post"]))
            best = max(Wl)
            w22 = [w for w in Wl if w[1] == "2022Q4"]
            rowsSW.append({"series": k, "sample": lab, "n": n, "supW": best[0], "date": best[1],
                           "shift_at_date": best[2], "p_sim": float((supstat >= best[0]).mean()),
                           "W_2022Q4": w22[0][0] if w22 else np.nan,
                           "first_candidate": Wl[0][1], "last_candidate": Wl[-1][1], **cv,
                           "andrews1993_cv10_5_1": "7.12/8.68/12.16"})
            pd.DataFrame(Wl, columns=["W", "date", "shift"]).assign(series=k, sample=lab).to_csv(
                OUT / f"supW_path_{k}_{lab.strip('-')}.csv", index=False)
    pd.DataFrame(rowsSW).to_csv(OUT / "supWald.csv", index=False)

    block_e(f, lp)

    # ---------------- power simulation (B1 slope test and mean-shift test)
    rowsP = []
    rng = np.random.default_rng(SEED)
    for k, g in main3.items():
        gs = g.loc[START:]
        pre = gs.loc[:"2022Q3"].copy()
        pre[pre.index.isin(PAND)] = pre[~pre.index.isin(PAND)].mean()
        sel = ar_select_order(pre.values - pre.mean(), maxlag=4, ic="aic", trend="n")
        p_ar = len(sel.ar_lags) if sel.ar_lags is not None else 0
        if p_ar:
            ar = sm.tsa.AutoReg(pre.values - pre.mean(), lags=p_ar, trend="n").fit()
            phi, sig = ar.params, math.sqrt(ar.sigma2)
        else:
            phi, sig = np.array([]), pre.std(ddof=1)
        n = len(gs); idx = gs.index
        Xs = design_X(idx, slope=True).values; Xm = design_X(idx).values
        tau = design_X(idx, slope=True)["slope"].values; postd = (idx >= BREAK).astype(float)
        jslope = list(design_X(idx, slope=True).columns).index("slope")
        jpost = list(design_X(idx).columns).index("post")
        def sim_base():
            burn = 200; e = rng.standard_normal(n + burn) * sig; y = np.zeros(n + burn)
            for t in range(n + burn):
                y[t] = e[t] + sum(phi[i] * y[t - 1 - i] for i in range(len(phi)) if t - 1 - i >= 0)
            return y[burn:] + pre.mean()
        R = 2000
        for kind, grid in [("slope", [0, 0.25, 0.5, 1.0, 1.5]), ("shift", [0, 0.25, 0.5, 1.0, 1.5])]:
            rej = {c: 0 for c in grid}
            for _ in range(R):
                base = sim_base()
                for c in grid:
                    if kind == "slope":
                        y = base + c * tau
                        r = sm.OLS(y, Xs).fit(cov_type="HAC", cov_kwds={"maxlags": 4}); pv = r.pvalues[jslope]
                    else:
                        y = base + c * postd
                        r = sm.OLS(y, Xm).fit(cov_type="HAC", cov_kwds={"maxlags": 4}); pv = r.pvalues[jpost]
                    rej[c] += pv < 0.10
            for c in grid:
                rowsP.append({"series": k, "test": kind, "true_value": c, "power_10pct": rej[c] / R,
                              "reps": R, "ar_order": p_ar, "sigma": sig, "n": n,
                              "post_n": int(postd.sum())})
    pd.DataFrame(rowsP).to_csv(OUT / "power_simulation.csv", index=False)

    # ---------------- F: forecasts vs our intervals
    fc = [("Acemoglu (2025), TFP, <=0.7% over 10 y", "TFP", 0.07, 0.07),
          ("Aghion & Bunel (2024), TFP, median", "TFP", 0.68, 0.68),
          ("Filippucci, Gal & Schief (OECD 2024), TFP", "TFP", 0.25, 0.6),
          ("Briggs & Kodnani (GS 2023), labor productivity", "LP", 1.5, 1.5)]
    pd.DataFrame(fc, columns=["forecast", "concept", "lo", "hi"]).to_csv(OUT / "F_forecasts.csv", index=False)

    # ---------------- D1: capital input by asset type
    c = pd.read_excel(FERNALD, "Capital-input-details", header=1)
    c = c[c.date.astype(str).str.match(r"^\d{4}:Q\d$")].copy()
    c.index = pd.PeriodIndex(c.date.str.replace(":", "-"), freq="Q")
    c = c.apply(pd.to_numeric, errors="coerce")
    assets = ["info_processing_equip", "software", "r_and_d", "other_equip", "struct"]
    rowsD = []
    for asset in assets:
        for kind in ["growth", "contribution"]:
            g = c[f"dk_{asset}"] if kind == "growth" else f.alpha * c[f"wgt_{asset}"] * c[f"dk_{asset}"]
            gs = g.loc[START:T].dropna()
            r = fit(gs, design_X(gs.index), 4)
            pre = gs.loc[:"2022Q3"]; pre = pre[~pre.index.isin(PAND)]
            rowsD.append({"asset": asset, "kind": kind, "pre_mean": pre.mean(),
                          "post_mean": gs.loc[BREAK:].mean(), "mean_1995_2004": g.loc["1995Q1":"2004Q4"].mean(),
                          **coef(r, "post")})
    pd.DataFrame(rowsD).to_csv(OUT / "D1_capital_by_asset.csv", index=False)

    # time series for figures
    ts = pd.DataFrame({k: v for k, v in series.items() if not k.startswith("resid")})
    ts.index = ts.index.astype(str); ts.index.name = "quarter"
    ts.to_csv(OUT / "series_quarterly.csv")
    json.dump(meta, open(OUT / "meta.json", "w"), indent=1, default=float)
    print(json.dumps(meta, indent=1, default=float))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["E"]:  # rerun Table 7 only (v6 dU4 fix)
        block_e(load_fernald(), load_bls_lp())
    else:
        main()
