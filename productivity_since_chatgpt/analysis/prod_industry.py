"""Section C of the plan: industry labor-productivity growth after 2022 vs AI exposure.
Data: BLS detailed industries (manual download in the repo, amendment 1a); exposure from the
earlier exposure pipeline (OEWS May 2019 4-digit staffing). Exploratory; descriptive association.
Webb scores are read from data/raw only; only derived coefficients are written.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm

from productivity.analysis import exposure_load as exl
from productivity.utils import io

import prod_analysis as pa

warnings.filterwarnings("ignore")
IND = io.ROOT / "data/raw/manual/labor-productivity-detailed-industries.xlsx"
AEI = io.ROOT / "data/raw/aei/2026-11-28/labor_market_impacts_job_exposure.csv"
MEASURES = {"E1_eloundou_human": "e", "E2_aei_observed": "e_aei", "E3_felten_aioe": "e_aioe",
            "E4_webb_ai": "e_webb_ai", "E5_eloundou_gpt4": "e_gpt4_beta"}


def exposure_units():
    c = exl.cfg()
    ex = exl.exposure_occ(c)
    a = pd.read_csv(AEI, dtype={"occ_code": str})
    m = exl.soc_to_occ2010(a.occ_code)
    m = m[m.occ2010.notna()].merge(a, left_on="soc", right_on="occ_code")
    aei = m.groupby(m.occ2010.astype(int)).observed_exposure.mean()
    ex["e_aei"] = exl._std(ex.occ2010.map(aei), ex.w)
    st = exl.oews_staffing(c, ex)
    U = pd.DataFrame({"unit": st["units"], "emp_oews": st["emp"], "e": st["E"]})
    for k, v in st["alt"].items():
        U[k] = v
    # alt columns fill missing occupation scores with 0 (an earlier study convention); record coverage of e_aei
    U["aei_coverage"] = st["shares"] @ ex.e_aei.notna().to_numpy().astype(float)
    return U.set_index("unit"), ex


def industry_panel():
    d = pd.read_excel(IND, "MachineReadable", dtype=str)
    d = d[(d.Digit == "4-Digit") & (d.Basis == "All workers")]
    d["Year"] = d.Year.astype(int); d["Value"] = pd.to_numeric(d.Value, errors="coerce")
    lp = d[(d.Measure == "Labor productivity") & (d.Units == "Index (2017=100)")].pivot_table(
        index="NAICS", columns="Year", values="Value")
    hrs = d[(d.Measure == "Hours worked") & (d.Units == "Millions of hours")].pivot_table(
        index="NAICS", columns="Year", values="Value")
    names = d.drop_duplicates("NAICS").set_index("NAICS")[["Industry", "Sector"]]
    return lp, hrs, names


def g(lp, a, b):
    return 100 * np.log(lp[b] / lp[a]) / (b - a)


def wls(y, X, w, weighted=True):
    ok = y.notna() & X.notna().all(axis=1) & (w > 0)
    mod = sm.WLS(y[ok], sm.add_constant(X[ok]), weights=w[ok]) if weighted else sm.OLS(y[ok], sm.add_constant(X[ok]))
    return mod.fit(cov_type="HC3"), int(ok.sum())


def main():
    U, ex = exposure_units()
    lp, hrs, names = industry_panel()
    # end year E: latest year with LP for >= 80% of matched industries
    units = {n: exl.unit_of(n, "17") for n in lp.index}
    matched = [n for n, u in units.items() if u is not None and u in U.index]
    E = max(y for y in lp.columns if lp.loc[matched, y].notna().mean() >= 0.8)
    df = pd.DataFrame(index=matched)
    df["unit"] = [units[n] for n in matched]
    df["industry"] = names.reindex(matched).Industry.values
    df["sector"] = names.reindex(matched).Sector.values
    df["post"] = g(lp.loc[matched], 2022, E)
    df["b1519"] = g(lp.loc[matched], 2014, 2019)
    df["b0519"] = g(lp.loc[matched], 2004, 2019)
    df["b0514"] = g(lp.loc[matched], 2004, 2014)
    df["Y1"] = df.post - df.b1519
    df["Y2"] = df.post - df.b0519
    df["P"] = df.b1519 - df.b0514
    df["pand"] = 100 * np.log(hrs.loc[matched, 2020] / hrs.loc[matched, 2019])
    df["w"] = hrs.loc[matched, 2019]
    for k, col in MEASURES.items():
        df[k] = U.loc[df.unit, col].values
    df["aei_coverage"] = U.loc[df.unit, "aei_coverage"].values

    rows = []
    for k in MEASURES:
        base = df[df.post.notna() & df.b1519.notna() & df[k].notna() & df.w.notna()]
        mu = np.average(base[k], weights=base.w)
        sd = np.sqrt(np.average((base[k] - mu) ** 2, weights=base.w))
        df[k + "_z"] = (df[k] - mu) / sd
        z = k + "_z"
        specs = {"C1": ("Y1", [z]), "C2": ("Y1", [z, "b1519", "pand"]), "C3": ("Y2", [z, "b0519", "pand"]),
                 "placebo": ("P", [z])}
        for sp, (yv, xs) in specs.items():
            for wt in (True, False):
                r, n = wls(df[yv], df[xs], df.w, wt)
                b, se = r.params[z], r.bse[z]
                rows.append({"measure": k, "spec": sp, "weighted": wt, "n": n, "est": b, "se": se,
                             "lo90": b - pa.Z90 * se, "hi90": b + pa.Z90 * se, "p": r.pvalues[z],
                             "sd_industry_exposure_occ_units": sd, "E_year": E,
                             "MDE_80pct_10pct": 2.487 * se})
    R = pd.DataFrame(rows)
    R["q_bh_over_measures"] = np.nan
    for (sp, wt), gg in R.groupby(["spec", "weighted"]):
        R.loc[gg.index, "q_bh_over_measures"] = pa.bh(gg.p.values)
    R.to_csv(pa.OUT / "C_industry_regressions.csv", index=False)

    # descriptive: weighted mean outcomes, coverage, exposure correlations
    s = df[df.post.notna() & df.b1519.notna()]
    cov = {"E_year": int(E), "n_4digit_in_file": int(len(lp)), "n_matched": int(len(matched)),
           "n_analysis": int(len(s)), "hours_2019_analysis_bn": float(s.w.sum() / 1000),
           "w_mean_post": float(np.average(s.post, weights=s.w)),
           "w_mean_b1519": float(np.average(s.b1519, weights=s.w)),
           "w_mean_Y1": float(np.average(s.Y1, weights=s.w)),
           "sector_counts": s.sector.value_counts().to_dict(),
           "aei_min_coverage": float(s.aei_coverage.min())}
    corr = s[[k for k in MEASURES]].corr().round(3)
    corr.to_csv(pa.OUT / "C_exposure_correlations.csv")
    pd.Series(cov).to_json(pa.OUT / "C_coverage.json", indent=1)
    # figure data: industry outcomes and E1 (derived index only; no raw Webb scores)
    s[["industry", "sector", "w", "post", "b1519", "Y1", "P", "E1_eloundou_human_z", "E2_aei_observed_z"]].to_csv(
        pa.OUT / "C_industry_points.csv")
    print(cov); print(corr)
    print(R[(R.weighted)][["measure", "spec", "n", "est", "lo90", "hi90", "p", "q_bh_over_measures", "MDE_80pct_10pct"]].round(3).to_string())


if __name__ == "__main__":
    main()
