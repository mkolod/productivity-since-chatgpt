"""Draft v6 (2026-12-05): disclosure numbers for the dU4 lag bug (author decision D1).

Drafts v1-v5 built the four-quarter change in unemployment by dropping 2025Q4 (two months published)
and then shifting by POSITION, so 2026Q1-Q3 held five-quarter changes. prod_analysis.load_unemp_d4()
now shifts on calendar dates (calendar_d4). This script recomputes the old (positional) series only to
document the size of the correction: the 2026Q1-Q3 values and the joint-model break coefficients
(point estimates, Newey-West(4)) under the old and the corrected series. Deterministic, seconds.

Run: cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 python prod_v6_du4_fix.py
Writes output/v6_du4_fix.json.
"""
from __future__ import annotations

import json

import pandas as pd

import prod_analysis as pa
import prod_v5_joint as pj


def positional_d4() -> pd.Series:
    """The v1-v5 construction, kept only to measure the bug."""
    d = pa.RAW / "fred_p16_us/2026-11-26"
    ce = pd.read_csv(d / "CE16OV.csv", parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    lf = pd.read_csv(d / "CLF16OV.csv", parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    u = 100 * (1 - ce / lf)
    uq = u.groupby(u.index.to_period("Q")).agg(["mean", "count"])
    uq = uq[uq["count"] == 3]["mean"]
    return (uq - uq.shift(4)).rename("dU4")


def joint_break(k: str, dU4: pd.Series) -> float:
    import statsmodels.api as sm
    f = pa.load_fernald(); g = {"bls_lp": pa.load_bls_lp(), "dtfp": f.dtfp}[k].dropna()
    gs = g.loc[pa.START:]
    X = pd.DataFrame({"dutil": f.dutil, "dU4": dU4, "CD": f.CD}).reindex(gs.index)
    keep = X.notna().all(axis=1)
    idx = gs.index[keep.values]
    Xd = pa.design_X(idx, extra=X.loc[idx, pj.REGS[k]])
    return float(sm.OLS(gs.loc[idx], Xd).fit().params["post"])


def main():
    old, new = positional_d4(), pa.load_unemp_d4()
    out = {}
    for q in ["2026Q1", "2026Q2", "2026Q3"]:
        out[f"old_{q}"] = float(old.loc[q]); out[f"new_{q}"] = float(new.loc[q])
    assert (old.loc[:"2025Q3"] - new.loc[:"2025Q3"]).abs().max() < 1e-12  # identical before the gap
    for k in pj.REGS:
        out[f"brk_old_{k}"] = joint_break(k, old); out[f"brk_new_{k}"] = joint_break(k, new)
    json.dump(out, open(pa.OUT / "v6_du4_fix.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
