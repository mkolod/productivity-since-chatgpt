"""POST-HOC (draft v3, after the second-round reviews of draft v2, 2026-12-05; triage
an internal review note (not shipped), items N1-N6, N14, N16; author decisions D7-D10). Nothing here
was in the analysis plan; every result is written out and reported, whichever way it comes out.

1. Leverage of 2022Q4 in the slope test without 2023 (N16, D8). The v2 design dummies only the four
   2023 quarters (prod_calibrated.designs, "slope_no2023"), so 2022Q4 (tau = 0) is the only
   undummied post quarter before 2024Q1. Variant "slope_no2023_no22q4" also dummies 2022Q4, so the
   post level and trend are fitted on 2024Q1-2026Q3 alone. Calibrated exactly as in
   prod_calibrated.py (same null fits, same seeds, 20,000 draws, all four null models); the v2
   "slope_no2023" row is recomputed from the same draws as a reproduction check.
2. Hours-weighted wild cluster bootstrap for the industry regressions (N14). Restricted (null
   imposed) wild cluster bootstrap with Rademacher weights on the sqrt(w)-transformed regression,
   CR1 t statistic, by full enumeration of the 2^G sign vectors (G = 12 sectors, 4,096 draws, so no
   simulation noise); weighted and unweighted, C1 and C2. The unweighted C2 value checks against the
   v2 pyfixest value (9,999 random draws).
3. Survey arithmetic (N1-N6), no estimation: matched-unit timing table (implied four-quarter growth
   contribution of the survey vs BLS four-quarter growth), both observed-window endpoints, the
   sampling interval of the launch-to-wave rate, the survey rate as a ratio of the measured shift
   under three baselines, the last-week-user ratio, and mean-shift power at the survey's sizes.

Run (single-threaded):
  cd productivity_since_chatgpt/analysis && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    PYTHONPATH=../../src:. <repo>/.venv/bin/python prod_v3_checks.py
Writes output/v3_leverage.csv, v3_leverage_power.csv, v3_wild_weighted.csv, v3_survey_timing.csv,
v3_checks.json.
"""
from __future__ import annotations

import itertools
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import prod_analysis as pa
import prod_calibrated as pc

q = lambda s: pd.Period(s, "Q")  # noqa: E731
STATS = ("slope_no2023", "slope_no2023_no22q4")


# ------------------------------------------------------------------ 1. leverage of 2022Q4
def leverage_designs(idx: pd.PeriodIndex) -> dict[str, tuple[np.ndarray, int]]:
    y23 = list(pd.period_range("2023Q1", "2023Q4", freq="Q"))
    out = {}
    for name, dq in [("slope_no2023", y23), ("slope_no2023_no22q4", [q("2022Q4")] + y23)]:
        D = pa.design_X(idx, slope=True).join(pc.dummies(idx, dq))
        D = D.loc[:, (D != 0).any()]
        nfree = int(sum(1 for t in idx if t >= q("2022Q4") and t not in dq))
        out[name] = (D.values, list(D.columns).index("slope"), nfree)
    return out


def run_one(args):
    k, dgp, y_obs, idx_str, dpar, seed = args
    idx = pd.PeriodIndex(idx_str, freq="Q")
    rng = np.random.default_rng(seed)
    Y = pc.simulate(dpar, len(idx), rng)  # identical draws to prod_calibrated (same seed, same call)
    lab = dict(series=k, dgp=dgp, ar_order=len(dpar["phi"]), reps=pc.R, seed=seed)
    rows, power = [], []
    for name, (X, j, nfree) in leverage_designs(idx).items():
        b0, s0 = pc.hac_t(Y, X, j); bo, so = pc.hac_t(y_obs[None, :], X, j)
        t0 = b0 / s0
        rows.append({**pc.calib_row(bo[0], so[0], t0, {**lab, "stat": name}), "n_undummied_post": nfree})
        cv = float(np.quantile(np.abs(t0), 0.9)); row = {**lab, "stat": name, "cv90": cv}
        for c in pc.SLOPE_GRID:
            row[f"p{c:.2f}"] = float((np.abs(t0 + c / s0) > cv).mean())
        power.append(row)
    return rows, power


def leverage():
    f = pa.load_fernald(); lp = pa.load_bls_lp()
    allser = {"bls_lp": lp, "dtfp": f.dtfp, "dtfp_util": f.dtfp_util}
    jobs = []
    for si, k in enumerate(pc.MAIN3):  # same si, di -> same seeds as prod_calibrated.main
        g = allser[k].dropna(); gs = g.loc[pa.START:]
        fits = pc.fit_dgps(g)
        for di, dgp in enumerate(pc.DGPS):
            jobs.append((k, dgp, gs.values.astype(float), gs.index.astype(str).tolist(), fits[dgp],
                         pc.SEED + 1000 * si + di))
    rows, power = [], []
    with ProcessPoolExecutor(max_workers=5) as ex:
        for r_, p_ in ex.map(run_one, jobs):
            rows += r_; power += p_
    L = pd.DataFrame(rows)
    PW = []
    for p in power:
        grid = np.array([p[f"p{c:.2f}"] for c in pc.SLOPE_GRID]); ok = np.where(grid >= 0.8)[0]
        PW.append({k: p[k] for k in ("series", "dgp", "stat", "cv90")} |
                  {f"power_cal_{c}": p[f"p{c:.2f}"] for c in pc.REPORT_SLOPES} |
                  {"mde80_cal": float(pc.SLOPE_GRID[ok[0]]) if len(ok) else np.nan})
    return L, pd.DataFrame(PW)


# ------------------------------------------------------------------ 2. weighted wild cluster bootstrap
def wcr_enum(y, X, j, cl, w=None):
    """Restricted wild cluster bootstrap p-value (Rademacher, full enumeration) for coefficient j,
    CR1 t statistic; WLS via sqrt(w) transformation. Returns (est, cr1 se, t, p)."""
    y = np.asarray(y, float); X = np.asarray(X, float)
    if w is not None:
        sw = np.sqrt(np.asarray(w, float)); y = y * sw; X = X * sw[:, None]
    cl = np.asarray(cl); groups = np.unique(cl); G = len(groups); n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    fac = G / (G - 1) * (n - 1) / (n - k)
    gidx = [np.where(cl == g)[0] for g in groups]

    def t_of(Ym):  # Ym: (B, n)
        B = Ym @ X @ XtXi  # (B, k)
        E = Ym - B @ X.T
        a = X @ XtXi[:, j]  # influence weights for coefficient j
        S = np.column_stack([(E[:, ix] * a[ix]).sum(axis=1) for ix in gidx])  # (B, G)
        se = np.sqrt(fac * (S ** 2).sum(axis=1))
        return B[:, j], se
    b, se = t_of(y[None, :]); t = b[0] / se[0]
    Xr = np.delete(X, j, axis=1)
    br = np.linalg.lstsq(Xr, y, rcond=None)[0]; fit = Xr @ br; u = y - fit
    V = np.array(list(itertools.product([-1.0, 1.0], repeat=G)))  # (2^G, G)
    vn = np.zeros((len(V), n))
    for gi, ix in enumerate(gidx):
        vn[:, ix] = V[:, [gi]]
    bs, ses = t_of(fit[None, :] + vn * u[None, :])
    tb = bs / ses
    return float(b[0]), float(se[0]), float(t), float((np.abs(tb) >= abs(t)).mean())


def wild_weighted():
    import prod_industry_robust as pir
    _, s, _ = pir.build()
    s = s.reset_index(drop=True)
    rows = []
    for spec, xs in [("C1", [pir.Z]), ("C2", [pir.Z, "b1519", "pand"])]:
        X = np.column_stack([np.ones(len(s))] + [s[x].values for x in xs])
        for wt in (True, False):
            b, se, t, p = wcr_enum(s.Y1.values, X, 1, s.sector.values, s.w.values if wt else None)
            rows.append({"spec": f"{spec}, sector-clustered", "weighted": wt, "n": len(s), "est": b,
                         "se_cr1": se, "t": t, "p_wild_enum": p, "G": int(s.sector.nunique()),
                         "draws": 2 ** int(s.sector.nunique())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 3. survey arithmetic
WAVE_Q = {"11/24": "2024Q4", "02/25": "2025Q1", "05/25": "2025Q2", "08/25": "2025Q3", "11/25": "2025Q4",
          "02/26": "2026Q1", "05/26": "2026Q2", "08/26": "2026Q3"}


def survey():
    RA = pd.read_csv(pa.OUT / "rps_aggregate.csv", dtype={"wave": str}).set_index("wave")
    RS = json.load(open(pa.OUT / "rps_summary.json"))
    conv = RS["conversion"]
    lp = pd.read_csv(pa.OUT / "series_quarterly.csv").set_index("quarter").bls_lp
    lp.index = pd.PeriodIndex(lp.index, freq="Q")
    g4 = lp.rolling(4).sum() / 4  # 100 x four-quarter log change
    s = pd.Series({pd.Period(WAVE_Q[w], "Q"): RA.loc[w, "saved"] for w in WAVE_Q})
    rows = []
    for qq in pd.period_range("2025Q4", "2026Q3", freq="Q"):
        rows.append({"quarter": str(qq), "saved": s[qq], "saved_4q_earlier": s[qq - 4],
                     "implied_4q_gain": conv * (s[qq] - s[qq - 4]), "bls_4q_growth": float(g4[qq])})
    T = pd.DataFrame(rows)
    C = pd.read_csv(pa.OUT / "cal_break_slope.csv")
    W = pd.read_csv(pa.OUT / "cal_which_normal.csv")
    shift = float(C[(C.series == "bls_lp") & (C.stat == "shift") & (C.dgp == "fill")].est.iloc[0])
    shift19 = float(C[(C.series == "bls_lp") & (C.stat == "shift_pre2019") & (C.dgp == "fill")].est.iloc[0])
    gap47 = float(W[(W.series == "bls_lp") & (W.regime == "1947-2004")].est.iloc[0])
    yr0826 = RS["ppyr_since_break_0826"]; yr0526 = RS["ppyr_since_break_0526"]
    obs0526 = RS["ppyr_observed_1124_0526"]
    obs0826 = conv * (RS["saved_0826"] - RS["saved_1124"]) / 1.75
    se0826 = conv * RS["saved_0826_se"] / RS["years_since_break_0826"]
    se0526 = conv * RS["saved_0526_se"] / RS["years_since_break_0526"]
    P = pd.read_csv(pa.OUT / "cal_power.csv")
    pz = P[(P.series == "bls_lp") & (P.dgp == "fill") & (P.stat == "shift")].set_index("true_value").power_cal10

    def pw(x):
        return float(pz.loc[round(round(x, 2), 2)]) if round(x, 2) in pz.index else float(np.interp(x, pz.index, pz.values))
    J = {
        "obs_1124_0826": obs0826, "obs_1124_0526": obs0526,
        "se_launch_0826": se0826, "lo90_launch_0826": yr0826 - pa.Z90 * se0826,
        "hi90_launch_0826": yr0826 + pa.Z90 * se0826,
        "se_launch_0526": se0526, "lo90_launch_0526": yr0526 - pa.Z90 * se0526,
        "hi90_launch_0526": yr0526 + pa.Z90 * se0526,
        "range_lo": min(obs0826, obs0526, yr0826), "range_hi": max(obs0826, obs0526, yr0826, yr0526),
        "shift_lp": shift, "shift19_lp": shift19, "gap47_lp": gap47,
        "ratio_0826_shift": yr0826 / shift, "ratio_0826_shift19": yr0826 / shift19,
        "ratio_0826_gap47": yr0826 / gap47,
        "ratio_obs0826_shift": obs0826 / shift, "ratio_0526_shift": yr0526 / shift,
        "per_lastweek_user_0826": 100 * RS["saved_0826"] / RS["lastweek_0826"],
        "per_any_user_0826": RS["all_per_user"],
        "shiftpow_030": pw(0.30), "shiftpow_040": pw(0.40), "shiftpow_050": pw(0.50),
        "shiftpow_yr0826": pw(yr0826), "shiftpow_obs0826": pw(obs0826), "shiftpow_yr0526": pw(yr0526),
        "timing_first_gain": T.implied_4q_gain.iloc[0], "timing_last_gain": T.implied_4q_gain.iloc[-1],
        "timing_first_bls": T.bls_4q_growth.iloc[0], "timing_last_bls": T.bls_4q_growth.iloc[-1],
        "timing_max_bls": T.bls_4q_growth.max(),
        "saved_0825": float(RA.loc["08/25", "saved"]), "saved_0525": float(RA.loc["05/25", "saved"]),
        "saved_0226": float(RA.loc["02/26", "saved"]), "saved_1125": float(RA.loc["11/25", "saved"]),
        "se_earlier_min": float(RA.loc[["11/24", "02/25", "05/25", "08/25", "11/25", "02/26", "05/26"], "saved_se"].min()),
        "se_earlier_max": float(RA.loc[["11/24", "02/25", "05/25", "08/25", "11/25", "02/26", "05/26"], "saved_se"].max()),
    }
    return T, J


def main():
    if (pa.OUT / "rps_aggregate.csv").exists():
        T, J = survey()
        T.to_csv(pa.OUT / "v3_survey_timing.csv", index=False)
    else:  # RPS tracker files withheld (WITHHELD.json): keep the stored survey outputs
        print("rps_aggregate.csv absent (withheld, see WITHHELD.json): survey step skipped, stored outputs kept")
        T, J = pd.read_csv(pa.OUT / "v3_survey_timing.csv"), json.load(open(pa.OUT / "v3_checks.json"))
    WB = wild_weighted()
    WB.to_csv(pa.OUT / "v3_wild_weighted.csv", index=False)
    L, PW = leverage()
    L.to_csv(pa.OUT / "v3_leverage.csv", index=False); PW.to_csv(pa.OUT / "v3_leverage_power.csv", index=False)
    json.dump(J, open(pa.OUT / "v3_checks.json", "w"), indent=1, default=float)
    print(T.round(3).to_string()); print(WB.round(4).to_string())
    print(L[["series", "dgp", "stat", "est", "se", "lo90", "hi90", "p_cal", "cv90"]].round(3).to_string())
    print(PW.round(3).to_string()); print(json.dumps(J, indent=1, default=float))


if __name__ == "__main__":
    main()
