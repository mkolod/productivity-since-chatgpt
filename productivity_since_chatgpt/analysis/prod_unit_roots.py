"""Stationarity pretests behind the break design (draft v3, author request 2026-12-05). The same
pretests were run before the plan with tools/figures/us_productivity_unit_roots.py (printed only);
this script reruns them on the paper's data vintages and writes the statistics out.

For output per hour (BLS PRS85006093) and Fernald TFP, on 1947- and 2005Q1-:
- growth (400 x log difference; the seven pandemic quarters 2020Q2-2021Q4 bridged by linear
  interpolation, as in the pre-plan run): ADF with a constant, KPSS (level stationarity);
- log levels (cumulated log differences, exact for these series): ADF with constant and trend,
  KPSS (trend stationarity).
ADF lags chosen by AIC up to statsmodels' default maximum, 12 (n/100)^(1/4); KPSS bandwidth by the
data-dependent rule (nlags="auto"). KPSS p-values are interpolated from the KPSS (1992) table and
bounded to [0.01, 0.10].
Run: cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 python prod_unit_roots.py
v6 (2026-12-05, review A of draft v5): also ADF/KPSS on observed growth (no interpolation), form
"growth_obs". Note that the bridge interpolates growth rates, not log levels.
Writes output/unit_roots.csv.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

import prod_analysis as pa

warnings.filterwarnings("ignore")


def tests(x: pd.Series, reg: str) -> dict:
    a = adfuller(x.values, regression=reg, autolag="AIC")
    k = kpss(x.values, regression=reg, nlags="auto")
    return {"n": len(x), "adf_stat": a[0], "adf_p": a[1], "adf_lags": int(a[2]), "adf_maxlag":
            int(np.ceil(12 * (len(x) / 100) ** 0.25)), "kpss_stat": k[0], "kpss_p": k[1], "kpss_lags": int(k[2])}


def main():
    f = pa.load_fernald()
    ser = {"bls_lp": pa.load_bls_lp(), "dtfp": f.dtfp.dropna()}
    rows = []
    for k, g in ser.items():
        g = g.dropna()
        gx = g.copy(); gx[gx.index.isin(pa.PAND)] = np.nan; gx = gx.interpolate()
        lvl = (g / 400).cumsum()
        for start, lab in [(g.index[0], "1947"), (pa.START, "2005")]:
            rows.append({"series": k, "sample": lab, "form": "growth", "det": "c", **tests(gx.loc[start:], "c")})
            # v6 (third-round review A): growth as observed, pandemic quarters not interpolated
            rows.append({"series": k, "sample": lab, "form": "growth_obs", "det": "c", **tests(g.loc[start:], "c")})
            rows.append({"series": k, "sample": lab, "form": "loglevel", "det": "ct", **tests(lvl.loc[start:], "ct")})
    R = pd.DataFrame(rows)
    R.to_csv(pa.OUT / "unit_roots.csv", index=False)
    print(R.round(3).to_string())


if __name__ == "__main__":
    main()
