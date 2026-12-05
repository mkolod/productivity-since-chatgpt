"""POST-HOC, author-requested (draft v2, 2026-12-05; triage section 5). Bottom-up cross-check from the
Real-Time Population Survey (Bick, Blandin and Deming), St. Louis Fed GenAI tracker workbook.
Descriptive, no estimation. Inputs already in the repo (no download):
  data/raw/stlfed_rps_genai/2026-12-01/genai_tracker_All_Results.xlsx
  data/raw/fred_p7v3_rps/2026-11-26/RPSGENAITSALL.csv, RPSGENAIASSISTWRKHRSALL.csv (FRED copies; checked equal)
Conversion: Bick, Blandin and Deming (NBER WP 32966, rev. Feb 2025, section 'The Aggregate
Productivity Gain from Generative AI'): 1.4% of all work hours saved (Nov 2024) -> 1.1% potential
aggregate productivity gain, i.e. 1.1 / 1.4 = 0.786 points of productivity per point of hours saved.
Writes output/rps_aggregate.csv, rps_occupation.csv, rps_summary.json.
Run: cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 python prod_rps.py
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import prod_analysis as pa

X = pa.RAW / "stlfed_rps_genai/2026-12-01/genai_tracker_All_Results.xlsx"
FRED = pa.RAW / "fred_p7v3_rps/2026-11-26"
CONV = 1.1 / 1.4
WAVE_DATES = {"08/24": "2024-08", "11/24": "2024-11", "02/25": "2025-02", "05/25": "2025-05", "08/25": "2025-08",
              "11/25": "2025-11", "02/26": "2026-02", "05/26": "2026-05", "08/26": "2026-08"}


def summary_tab(sheet: str, name: str) -> pd.DataFrame:
    d = pd.read_excel(X, sheet, header=None).iloc[1:, :3]
    d.columns = ["wave", name, name + "_se"]
    return d.set_index("wave").apply(pd.to_numeric, errors="coerce")


def occ_tab(sheet: str, start_row: int) -> pd.DataFrame:
    d = pd.read_excel(X, sheet, header=None)
    heads = d.iloc[0, 1::2].tolist()
    body = d.iloc[start_row:].set_index(0)
    out = {}
    for i, h in enumerate(heads):
        out[(h, "mean")] = pd.to_numeric(body.iloc[:, 2 * i], errors="coerce")
        out[(h, "se")] = pd.to_numeric(body.iloc[:, 2 * i + 1], errors="coerce")
    return pd.DataFrame(out)


def _covshare(o: pd.DataFrame) -> float:
    """Share of the cross-occupation variance of log savings carried by log adoption:
    var(ln s) = cov(ln s, ln a) + cov(ln s, ln s/a), so the two shares sum to one."""
    ls, la = np.log(o.saved), np.log(o.adoption)
    return float(np.cov(ls, la)[0, 1] / np.var(ls, ddof=1))


def main():
    a = pd.read_excel(X, "GenAI_All", header=None)
    # employed, for work: columns 7-12 (any use, last week, every day last week; mean and SE)
    allw = a.iloc[5:, [0, 7, 8, 9, 10]].copy()
    allw.columns = ["wave", "work_any", "work_any_se", "work_lastweek", "work_lastweek_se"]
    allw = allw.set_index("wave").apply(pd.to_numeric, errors="coerce")
    agg = allw.join(summary_tab("GenAI_HoursShare_Summary", "hours_share")).join(
        summary_tab("GenAI_TimeSavings_Summary", "saved"))
    agg["saved_per_lastweek_user"] = 100 * agg.saved / agg.work_lastweek
    agg["implied_level_gain"] = CONV * agg.saved
    agg["date"] = [WAVE_DATES[w] for w in agg.index]
    # FRED copies equal the tracker
    ts = pd.read_csv(FRED / "RPSGENAITSALL.csv"); hs = pd.read_csv(FRED / "RPSGENAIASSISTWRKHRSALL.csv")
    fred_ts = ts.iloc[:, 1].dropna().astype(float).values; fred_hs = hs.iloc[:, 1].dropna().astype(float).values
    trk_ts = agg.saved.dropna().values; trk_hs = agg.hours_share.dropna().values
    fred_match = bool(np.allclose(np.sort(np.round(fred_ts, 2)), np.sort(np.round(trk_ts, 2))[:len(fred_ts)], atol=0.01)
                      if len(fred_ts) <= len(trk_ts) else False)
    agg.to_csv(pa.OUT / "rps_aggregate.csv")
    # occupations: adoption at any frequency for work, hours saved (all workers); latest wave 08/26
    # is the paper's table, 05/26 kept for comparison
    ad = occ_tab("GenAI_Occ", 3); sv = occ_tab("GenAI_TimeSavings_Occ", 3); hsh = occ_tab("GenAI_HoursShare_Occ", 3)
    short = [h for h, _ in sv.columns[::2]]
    longn = [h for h, _ in ad.columns[::2]]
    hs_heads = [h for h, _ in hsh.columns[::2]]

    def occ_wave(W):
        o = pd.DataFrame({"occupation": short, "occupation_long": longn, "wave": W,
                          "adoption": [ad.loc[W, (h, "mean")] for h in longn],
                          "adoption_se": [ad.loc[W, (h, "se")] for h in longn],
                          "saved": [sv.loc[W, (h, "mean")] for h in short],
                          "saved_se": [sv.loc[W, (h, "se")] for h in short]})
        o["hours_share"] = [hsh.loc[W, (h, "mean")] for h in hs_heads] if len(hs_heads) == len(short) else np.nan
        o["saved_per_user"] = 100 * o.saved / o.adoption
        return o.sort_values("saved", ascending=False)

    occ_wave("05/26").to_csv(pa.OUT / "rps_occupation_0526.csv", index=False)
    W = "08/26"
    occ = occ_wave(W)
    occ.to_csv(pa.OUT / "rps_occupation.csv", index=False)
    allrow = {"all_adoption": agg.loc[W, "work_any"], "all_saved": agg.loc[W, "saved"],
              "all_per_user": 100 * agg.loc[W, "saved"] / agg.loc[W, "work_any"]}
    # cross-occupation decomposition: share of the variance of log savings due to log adoption
    ls, la, lu = np.log(occ.saved), np.log(occ.adoption), np.log(occ.saved_per_user)
    s1, s2 = agg.loc["11/24"], agg.loc["05/26"]; s3 = agg.loc["08/26"]
    years_since_break = {"05/26": (pd.Period("2026Q2", "Q") - pa.BREAK).n / 4,
                         "08/26": (pd.Period("2026Q3", "Q") - pa.BREAK).n / 4}
    summ = {
        "conversion": CONV, "fred_matches_tracker": fred_match,
        "saved_1124": s1.saved, "saved_1124_se": s1.saved_se, "saved_0526": s2.saved, "saved_0526_se": s2.saved_se,
        "saved_0826": s3.saved, "saved_0826_se": s3.saved_se, "saved_0225": agg.loc["02/25", "saved"],
        "lastweek_1124": s1.work_lastweek, "lastweek_0526": s2.work_lastweek, "lastweek_0826": s3.work_lastweek,
        "lastweek_0824": agg.loc["08/24", "work_lastweek"],
        "hours_share_1124": s1.hours_share, "hours_share_0526": s2.hours_share, "hours_share_0826": s3.hours_share,
        "per_user_1124": s1.saved_per_lastweek_user, "per_user_0526": s2.saved_per_lastweek_user,
        "per_user_0826": s3.saved_per_lastweek_user,
        "level_gain_0526": CONV * s2.saved, "level_gain_0826": CONV * s3.saved,
        "ppyr_since_break_0526": CONV * s2.saved / years_since_break["05/26"],
        "ppyr_since_break_0826": CONV * s3.saved / years_since_break["08/26"],
        "years_since_break_0526": years_since_break["05/26"], "years_since_break_0826": years_since_break["08/26"],
        "ppyr_observed_1124_0526": CONV * (s2.saved - s1.saved) / 1.5,
        "occ_var_share_adoption": float(np.var(la) / np.var(ls)),
        "occ_cov_share_adoption": float(np.cov(ls, la)[0, 1] / np.var(ls, ddof=1)),
        "occ_cov_share_adoption_0526": _covshare(pd.read_csv(pa.OUT / "rps_occupation_0526.csv")),
        "occ_var_share_per_user": float(np.var(lu) / np.var(ls)),
        "occ_corr_adoption_saved": float(np.corrcoef(occ.adoption, occ.saved)[0, 1]),
        "occ_per_user_min": float(occ.saved_per_user.min()), "occ_per_user_max": float(occ.saved_per_user.max()),
        "occ_per_user_median": float(occ.saved_per_user.median()),
        "occ_adoption_ratio_cm_food": float(occ.set_index("occupation").loc["Computer & Math", "adoption"]
                                            / occ.set_index("occupation").loc["Food Prep & Serving", "adoption"]),
        "occ_saved_ratio_cm_food": float(occ.set_index("occupation").loc["Computer & Math", "saved"]
                                         / occ.set_index("occupation").loc["Food Prep & Serving", "saved"]),
        "n_occ": int(len(occ)), "wave_occ": W, **allrow,
        "all_per_user_0526": 100 * agg.loc["05/26", "saved"] / agg.loc["05/26", "work_any"],
        "work_any_0526": agg.loc["05/26", "work_any"],
    }
    for k in ["Computer & Math", "Office & Admin", "Production", "Food Prep & Serving", "Management"]:
        r = occ.set_index("occupation").loc[k]
        key = k.split()[0].lower()
        summ[f"occ_{key}_saved"] = r.saved; summ[f"occ_{key}_adoption"] = r.adoption
    json.dump(summ, open(pa.OUT / "rps_summary.json", "w"), indent=1, default=float)
    print(agg.round(2).to_string()); print(occ.round(2).to_string()); print(json.dumps(summ, indent=1, default=float))


if __name__ == "__main__":
    main()
