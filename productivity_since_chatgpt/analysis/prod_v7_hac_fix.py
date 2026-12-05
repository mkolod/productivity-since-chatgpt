"""Draft v7 (2026-12-05): disclosure numbers for the Newey-West lag-pairing fix (reviewer A, fourth round).

Tables 7 and 11 use 2005Q1-2026Q3 without 2025Q4. Drafts v1-v6.1 summed lagged score products over the
86 retained rows, so 2025Q3 and 2026Q1 were paired at lag one (weight 0.8, not 0.6) and some pairs five
calendar quarters apart entered at lag four. v7 places the scores at calendar positions with a zero in
2025Q4 (prod_calibrated.calendar_scores, prod_analysis.calendar_hac_cov). This script recomputes the old
pairing only to document the size of the correction: Table 7 asymptotic intervals and Table 11 standard
errors, asymptotic and calibrated intervals (fill null, same seeds and draws as prod_v5_joint.py).
Point estimates are unaffected. About a minute.

Run: cd papers/p18_productivity_since_chatgpt/analysis && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  PYTHONPATH=../../../src:. taskset -c 0,2,3,4,10 python prod_v7_hac_fix.py
Reads output/E_exogenous_regressors.csv and output/v5_joint_coefs.csv (calendar pairing, v7).
Writes output/v7_hac_fix.json.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import statsmodels.api as sm

import prod_analysis as pa
import prod_calibrated as pc
import prod_v5_joint as pj

Z90 = pa.Z90


def table7_positional() -> pd.DataFrame:
    """Block E with the v1-v6.1 positional pairing (statsmodels HAC on the retained rows)."""
    f = pa.load_fernald(); lp = pa.load_bls_lp(); dU4 = pa.load_unemp_d4()
    Xall = pd.DataFrame({"dutil": f.dutil, "dU4": dU4, "CD": f.CD})
    specs = {"base": [], "+dutil": ["dutil"], "+dU4": ["dU4"], "+CD": ["CD"], "+dutil+dU4": ["dutil", "dU4"]}
    rows = []
    for k, g in {"bls_lp": lp, "dtfp": f.dtfp.dropna()}.items():
        gs = g.loc[pa.START:]
        common = gs.index[Xall.reindex(gs.index)[["dutil", "dU4", "CD"]].notna().all(axis=1)]
        ys = gs.loc[common]
        for sp, xs in specs.items():
            if sp == "+CD" and k != "bls_lp":
                continue
            X = pa.design_X(ys.index, extra=Xall.reindex(ys.index)[xs] if xs else None)
            r = sm.OLS(ys, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
            for term in ["post"] + xs:
                rows.append({"series": k, "spec": sp, "term": term, "se": r.bse[term],
                             "lo90": r.params[term] - Z90 * r.bse[term], "hi90": r.params[term] + Z90 * r.bse[term]})
    return pd.DataFrame(rows)


def main():
    out = {}
    # Table 7 (asymptotic, hac4): old vs new endpoints
    old = table7_positional()
    E = pd.read_csv(pa.OUT / "E_exogenous_regressors.csv"); E = E[E.hac == "hac4"]
    dmax = 0.0
    for r in old.itertuples():
        e = E[(E.series == r.series) & (E.spec == r.spec)].iloc[0]
        pre = "b" if r.term == "post" else r.term
        dmax = max(dmax, abs(e[f"{pre}_lo90"] - r.lo90), abs(e[f"{pre}_hi90"] - r.hi90))
    out["t7_max_endpoint_change"] = dmax
    # Table 11 (fill null): old pairing rerun with the same seeds
    jobs = [(k, "fill", pc.SEED + 1000 * pj.SI[k] + 0, False) for k in pj.REGS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(pj.run_one, jobs))
    Cold = pd.DataFrame([r for rr, _, _ in res for r in rr])
    Sold = pd.DataFrame([s for _, s, _ in res])
    Cnew = pd.read_csv(pa.OUT / "v5_joint_coefs.csv"); Cnew = Cnew[Cnew.dgp == "fill"]
    m = Cold.merge(Cnew, on=["series", "model", "term"], suffixes=("_old", "_new"))
    out["t11_max_endpoint_change"] = float(np.max(np.abs(np.r_[m.lo90_new - m.lo90_old, m.hi90_new - m.hi90_old,
                                                              (m.est_new - Z90 * m.se_new) - (m.est_old - Z90 * m.se_old),
                                                              (m.est_new + Z90 * m.se_new) - (m.est_old + Z90 * m.se_old)])))
    out["t11_max_est_change"] = float(np.max(np.abs(m.est_new - m.est_old)))
    for r in m.itertuples():
        key = f"{r.series}_{r.model}_{r.term}"
        out[key] = {"se_old": r.se_old, "se_new": r.se_new, "lo_old": r.lo90_old, "hi_old": r.hi90_old,
                    "lo_new": r.lo90_new, "hi_new": r.hi90_new, "pcal_old": r.p_cal_old, "pcal_new": r.p_cal_new}
    for s in Sold.itertuples():
        out[f"{s.series}_wald_pcal_old"] = s.p_wald_cal
    json.dump(out, open(pa.OUT / "v7_hac_fix.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if "post" in k or "max" in k or "wald" in k}, indent=1))


if __name__ == "__main__":
    main()
