"""POST-HOC (draft v2, after the external reviews; triage items 6, 8, 11, 12, 13). Descriptive checks,
no estimation beyond the v1 design:
- window rank: the post-2022Q4 average among all overlapping 16-quarter windows ending by 2004Q4
  (A's descriptive rank) and among all windows to 2022Q3 outside the pandemic;
- the pre-period without 2022Q1-Q3 (their mean) and the four-year windows ending 2020Q3 and 2021Q2
  (intro sentence, A);
- capital-deepening bridge: asset contributions alpha*w_a*dk_a, other assets and aggregation
  residual, and the hours term -alpha*dln H, whose shifts sum exactly to the CD shift;
- utilization share of the TFP and of the output-per-hour shift (named denominators);
- the common-sample baselines of the explanatory-regressor section (series, quarters, n), and
  the quarter whose absence moves them (2025Q4).
Writes output/v2_checks.json and output/v2_capital_bridge.csv.
Run: cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 python prod_v2_checks.py
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import prod_analysis as pa

ASSETS = ["info_processing_equip", "software", "r_and_d", "other_equip", "struct"]


def shift(g: pd.Series) -> dict:
    gs = g.loc[pa.START:].dropna()
    r = pa.fit(gs, pa.design_X(gs.index), 4)
    return pa.coef(r, "post")


def main():
    f = pa.load_fernald(); lp = pa.load_bls_lp()
    out = {}
    # ---- window ranks (16-quarter windows = four-year average annualized growth)
    roll = lp.rolling(16).mean()
    post = lp.loc[str(pa.BREAK):]; pm = post.mean()
    hist = roll.loc[:"2004Q4"].dropna()
    out["rank_post_mean"] = pm
    out["rank_n_windows_to_2004"] = int(len(hist))
    out["rank_first_window_end"] = str(hist.index[0])
    out["rank_pct_to_2004"] = float(100 * (hist < pm).mean())
    bad = pd.Series([any(p in pa.PAND for p in pd.period_range(t - 15, t, freq="Q")) for t in roll.index], index=roll.index)
    h2 = roll.loc[:"2022Q3"][~bad.loc[:"2022Q3"]].dropna()
    out["rank_n_windows_to_2022Q3_nonpand"] = int(len(h2))
    out["rank_pct_to_2022Q3_nonpand"] = float(100 * (h2 < pm).mean())
    out["window_2020Q3"] = float(roll.loc["2020Q3"]); out["window_2021Q2"] = float(roll.loc["2021Q2"])
    # fastest non-pandemic window since 2005 before the post period, and the last such window above pm
    since05 = roll.loc["2005Q1":"2022Q3"][~bad.loc["2005Q1":"2022Q3"]].dropna()
    above = roll.loc[:"2022Q3"][~bad.loc[:"2022Q3"]].dropna(); above = above[above >= pm]
    out["last_nonpand_window_ge_post"] = str(above.index[-1]) if len(above) else ""
    out["last_nonpand_window_ge_post_value"] = float(above.iloc[-1]) if len(above) else np.nan
    out["max_window_2005_2022_nonpand"] = float(since05.max())
    out["max_window_2005_2022_nonpand_end"] = str(since05.idxmax())
    out["mean_2022Q1_Q3"] = float(lp.loc["2022Q1":"2022Q3"].mean())
    out["mean_2005_2019"] = float(lp.loc["2005Q1":"2019Q4"].mean())
    out["post_mean_from_2023Q1"] = float(lp.loc["2023Q1":].mean())
    out["post_n_from_2023Q1"] = int(len(lp.loc["2023Q1":]))
    out["four_q_growth_last"] = float(lp.iloc[-4:].mean())
    out["lp_2025Q4"] = float(lp.loc["2025Q4"])
    out["tfp_2025Q4"] = float(f.dtfp.loc["2025Q4"])
    # ---- utilization shares, named denominators
    s_tfp = shift(f.dtfp)["est"]; s_u = shift(f.dutil)["est"]; s_dlp = shift(f.dLP)["est"]
    s_cd = shift(f.CD)["est"]; s_bls = shift(lp)["est"]
    out.update({"shift_tfp": s_tfp, "shift_dutil": s_u, "shift_fernald_dLP": s_dlp, "shift_CD": s_cd,
                "shift_bls_lp": s_bls, "util_share_of_tfp_shift": s_u / s_tfp,
                "util_share_of_dlp_shift": s_u / s_dlp, "cd_share_of_dlp_shift": s_cd / s_dlp})
    # ---- capital-deepening bridge
    c = pd.read_excel(pa.FERNALD, "Capital-input-details", header=1)
    c = c[c.date.astype(str).str.match(r"^\d{4}:Q\d$")].copy()
    c.index = pd.PeriodIndex(c.date.str.replace(":", "-"), freq="Q")
    c = c.apply(pd.to_numeric, errors="coerce")
    T = f.dtfp.dropna().index[-1]
    parts = {a: f.alpha * c[f"wgt_{a}"] * c[f"dk_{a}"] for a in ASSETS}
    parts["other_assets_and_residual"] = f.alpha * f.dk - sum(parts.values())
    parts["hours_term"] = -f.alpha * f.dhours
    rows = []
    for k, g in parts.items():
        g = g.loc[:T]
        cc = shift(g)
        rows.append({"part": k, **cc, "pre_mean": g.loc[pa.START:"2022Q3"][~g.loc[pa.START:"2022Q3"].index.isin(pa.PAND)].mean(),
                     "post_mean": g.loc[str(pa.BREAK):].mean()})
    Bdf = pd.DataFrame(rows)
    Bdf.loc[len(Bdf)] = {"part": "total_CD", "est": Bdf.est.sum()}
    Bdf.to_csv(pa.OUT / "v2_capital_bridge.csv", index=False)
    out["bridge_sum"] = float(Bdf.est.iloc[:-1].sum()); out["bridge_cd_direct"] = s_cd
    out["bridge_assets5_sum"] = float(Bdf.set_index("part").loc[ASSETS, "est"].sum())
    # ---- common-sample baselines of section E
    E = pd.read_csv(pa.OUT / "E_exogenous_regressors.csv")
    for k in ["bls_lp", "dtfp"]:
        z = E[(E.series == k) & (E.spec == "base") & (E.hac == "hac4")].iloc[0]
        out[f"E_base_{k}"] = float(z.b_est); out[f"E_n_{k}"] = int(z.n)
    out["E_sample"] = "2005Q1-2026Q3 except 2025Q4"
    # ---- forecasts, with each one's estimand (checked 2026-12-05; see the v1 response note)
    fc = [("Acemoglu (2025)", "TFP", 0.064, 0.064, "upper bound",
           "<=0.66% cumulative TFP over 10 years; the paper's own annual figure is ~0.064 pp/yr (PDF checked)"),
          ("Filippucci, Gal & Schief (OECD 2024)", "TFP", 0.25, 0.6, "scenario range",
           "annual TFP contribution over 10 years across scenarios (prior-art note, verified at source)"),
          ("Aghion & Bunel (2024)", "TFP", 0.68, 0.68, "median",
           "median annual TFP contribution over 10 years, task-based approach (prior-art note)"),
          ("Briggs & Kodnani (Goldman Sachs 2023)", "LP", 1.5, 1.5, "scenario point",
           "about 1.5 pp/yr labor productivity over 10 years after widespread adoption (prior-art note)")]
    pd.DataFrame(fc, columns=["forecast", "concept", "lo", "hi", "type", "note"]).to_csv(
        pa.OUT / "F_forecasts_v2.csv", index=False)
    json.dump(out, open(pa.OUT / "v2_checks.json", "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float)); print(Bdf.round(3).to_string())


if __name__ == "__main__":
    main()
