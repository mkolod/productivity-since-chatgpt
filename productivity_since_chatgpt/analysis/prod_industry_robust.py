"""POST-HOC (draft v2, after the external reviews; triage item 16). Robustness of the industry
regressions, primary exposure measure (E1, Eloundou human-rated) unless stated, all results written:
- C2 rewritten as post-period growth on exposure + baseline growth + hours shock (identical exposure
  coefficient to C2, shown directly);
- the two controls entered one at a time;
- weighted (2019 hours) and unweighted;
- leaving out manufacturing, retail and wholesale in turn;
- sector-clustered uncertainty: CR1 by NAICS sector and a wild cluster bootstrap (Rademacher, null
  imposed, 9,999 draws; unweighted, since the bootstrap routine takes no weights) with few clusters;
- sector shares of 2019 hours and of exposure variation (between-sector share of the weighted variance);
- the industry list: 160 in the file, 151 analysed, the 9 without 2025 data named.
Writes output/C_robust_regressions.csv, C_robust_sectors.csv, C_robust_dropped.csv.
Run: cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 python prod_industry_robust.py
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pyfixest as pf

import prod_analysis as pa
import prod_industry as pi

warnings.filterwarnings("ignore")
Z = "E1_eloundou_human_z"


def build():
    U, _ = pi.exposure_units()
    lp, hrs, names = pi.industry_panel()
    units = {n: pi.p4.unit_of(n, "17") for n in lp.index}
    matched = [n for n, u in units.items() if u is not None and u in U.index]
    E = max(y for y in lp.columns if lp.loc[matched, y].notna().mean() >= 0.8)
    df = pd.DataFrame(index=matched)
    df["industry"] = names.reindex(matched).Industry.values
    df["sector"] = names.reindex(matched).Sector.values
    df["last_year"] = [int(lp.loc[n].dropna().index.max()) for n in matched]
    df["post"] = pi.g(lp.loc[matched], 2022, E)
    df["b1519"] = pi.g(lp.loc[matched], 2014, 2019)
    df["Y1"] = df.post - df.b1519
    df["pand"] = 100 * np.log(hrs.loc[matched, 2020] / hrs.loc[matched, 2019])
    df["w"] = hrs.loc[matched, 2019]
    df["e"] = U.loc[[units[n] for n in matched], "e"].values
    s = df[df.post.notna() & df.b1519.notna() & df.e.notna() & df.w.notna()].copy()
    mu = np.average(s.e, weights=s.w); sd = np.sqrt(np.average((s.e - mu) ** 2, weights=s.w))
    s[Z] = (s.e - mu) / sd
    return df, s, E


def reg(d, y, xs, weighted=True, label=""):
    r, n = pi.wls(d[y], d[xs], d.w, weighted)
    b, se = r.params[Z], r.bse[Z]
    return {"spec": label, "dep": y, "controls": "+".join(x for x in xs if x != Z) or "none",
            "weighted": weighted, "n": n, "est": b, "se": se, "lo90": b - pa.Z90 * se,
            "hi90": b + pa.Z90 * se, "p": r.pvalues[Z], "vcov": "HC3"}


def main():
    df, s, E = build()
    rows = []
    for wt in (True, False):
        rows.append(reg(s, "Y1", [Z], wt, "C1"))
        rows.append(reg(s, "Y1", [Z, "b1519", "pand"], wt, "C2"))
        rows.append(reg(s, "post", [Z, "b1519", "pand"], wt, "C2 as post-period growth"))
        rows.append(reg(s, "Y1", [Z, "b1519"], wt, "C1 + baseline only"))
        rows.append(reg(s, "Y1", [Z, "pand"], wt, "C1 + hours shock only"))
        rows.append(reg(s, "post", [Z], wt, "post-period growth, no controls"))
        for sec in ["Manufacturing", "Retail trade", "Wholesale trade"]:
            d = s[s.sector != sec]
            rows.append(reg(d, "Y1", [Z], wt, f"C1 without {sec}"))
            rows.append(reg(d, "Y1", [Z, "b1519", "pand"], wt, f"C2 without {sec}"))
    # sector-clustered: CR1 (weighted and unweighted) and wild cluster bootstrap (unweighted)
    d = s.rename(columns={Z: "z"}).reset_index(drop=True)
    d["sec"] = pd.factorize(d.sector)[0]
    G = int(d.sec.nunique())
    for spec, fml in [("C1", "Y1 ~ z"), ("C2", "Y1 ~ z + b1519 + pand")]:
        for wt in (True, False):
            m = pf.feols(fml, data=d, vcov={"CRV1": "sec"}, weights="w" if wt else None)
            b, se = float(m.coef()["z"]), float(m.se()["z"])
            row = {"spec": f"{spec}, sector-clustered", "dep": "Y1", "weighted": wt, "n": int(m._N),
                   "est": b, "se": se, "lo90": b - pa.Z90 * se, "hi90": b + pa.Z90 * se,
                   "p": float(m.pvalue()["z"]), "vcov": f"CR1 by sector, G={G}"}
            if not wt:
                wb = m.wildboottest(reps=9999, param="z", cluster="sec", seed=pa.SEED, weights_type="rademacher")
                row["p_wild_cluster"] = float(wb["Pr(>|t|)"]) if "Pr(>|t|)" in wb else float(wb.iloc[1])
            rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(pa.OUT / "C_robust_regressions.csv", index=False)
    # sector shares of hours and exposure variation
    w = s.w / s.w.sum(); zbar = np.average(s[Z], weights=s.w)
    tot = np.average((s[Z] - zbar) ** 2, weights=s.w)
    sec = s.groupby("sector").apply(lambda x: pd.Series({
        "n": len(x), "hours_share": x.w.sum() / s.w.sum(),
        "mean_z": np.average(x[Z], weights=x.w),
        "within_var_contrib": (x.w / s.w.sum() * (x[Z] - np.average(x[Z], weights=x.w)) ** 2).sum() / tot}))
    sec["between_var_contrib"] = sec.hours_share * (sec.mean_z - zbar) ** 2 / tot
    sec.sort_values("hours_share", ascending=False).to_csv(pa.OUT / "C_robust_sectors.csv")
    dropped = df[~df.index.isin(s.index)][["industry", "sector", "last_year"]]
    dropped.to_csv(pa.OUT / "C_robust_dropped.csv")
    print(R.round(3).to_string()); print(sec.round(3).to_string()); print(dropped.to_string())
    print("E", E, "between share", float(sec.between_var_contrib.sum()), "G", G)


if __name__ == "__main__":
    main()
