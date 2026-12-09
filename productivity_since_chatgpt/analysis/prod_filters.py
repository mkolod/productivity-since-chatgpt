"""Trend filters beside the break model, for the main-text figure (draft v3.1, author request
2026-12-05). Presentation and description only; no test. Reuses the pre-plan filter code in
tools/figures/us_productivity_tfp_three_filters.py (an exploratory script, not shipped; hp_S, boosted_hp, hamilton are copied from it
unchanged in substance):
- two-sided Hodrick-Prescott, lambda = 1600 (Hodrick and Prescott 1997);
- boosted HP with the Phillips-Shi (2021) BIC stopping rule;
- Hamilton (2018) regression filter, h = 8, p = 4 (appendix only).
Filters run on 100 x log level over the full history (1947Q1-2026Q3; log levels are cumulated log
differences); trend growth is 400 x the quarterly log change of each trend, the same units as the
data. The break model's regime means (2005Q1-2022Q3 outside the pandemic, 2022Q4-2026Q3) and the
1995-2004 mean are added as step functions.
Run: cd productivity_since_chatgpt/analysis && PYTHONPATH=../../src:. python prod_filters.py
Writes output/filters_quarterly.csv, output/filters_summary.json.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

import prod_analysis as pa

LAM = 1600


def hp_S(n, lam=LAM):
    D = np.zeros((n - 2, n)); i = np.arange(n - 2); D[i, i] = 1; D[i, i + 1] = -2; D[i, i + 2] = 1
    return np.linalg.inv(np.eye(n) + lam * D.T @ D)


def boosted_hp(y, lam=LAM, mmax=200):
    """Phillips & Shi (2021) boosted HP, BIC stop: IC(m) = c_m'c_m / c_1'c_1 + log(n)/(n - tr(B_m)) tr(B_m)."""
    n = len(y); S = hp_S(n, lam); IS = np.eye(n) - S; P = IS.copy(); c1 = IS @ y; best = None
    for m in range(1, mmax + 1):
        c = P @ y; tB = n - np.trace(P); ic = (c @ c) / (c1 @ c1) + np.log(n) / (n - tB) * tB
        if best is not None and ic > best[0]:
            break
        best = (ic, m, y - c); P = IS @ P
    return best[2], best[1]


def boosted_hp_fixed(y, m, lam=LAM):
    """Boosted HP trend with a fixed number of iterations m (for the end-point check)."""
    n = len(y); IS = np.eye(n) - hp_S(n, lam); P = np.linalg.matrix_power(IS, m)
    return y - P @ y


def hamilton(y: pd.Series, h=8, p=4):
    X = sm.add_constant(pd.concat({f"l{k}": y.shift(k) for k in range(h, h + p)}, axis=1)).dropna()
    return pd.Series(sm.OLS(y.loc[X.index], X).fit().fittedvalues, X.index)


def main():
    f = pa.load_fernald()
    ser = {"bls_lp": pa.load_bls_lp(), "dtfp": f.dtfp.dropna()}
    rows, summ = [], {}
    for k, g in ser.items():
        g = g.dropna(); y = 100 * (g / 400).cumsum()
        hp = pd.Series(hp_S(len(y)) @ y.values, y.index)
        bt, m = boosted_hp(y.values); bhp = pd.Series(bt, y.index); ham = hamilton(y)
        tg = lambda t: 4 * t.diff()  # noqa: E731  annualized quarterly trend growth
        pre = g.loc[pa.START:"2022Q3"]; pre = pre[~pre.index.isin(pa.PAND)].mean()
        post = g.loc[str(pa.BREAK):].mean(); m95 = g.loc["1995Q1":"2004Q4"].mean()
        step = pd.Series(np.nan, g.index)
        step.loc["1995Q1":"2004Q4"] = m95; step.loc[pa.START:"2022Q3"] = pre; step.loc[str(pa.BREAK):] = post
        d = pd.DataFrame({"g": g, "hp": tg(hp), "bhp": tg(bhp), "ham": tg(ham), "step": step})
        d["pandemic"] = d.index.isin(pa.PAND); d["series"] = k
        rows.append(d.loc["1995Q1":].reset_index(names="quarter"))
        s05 = d.loc[pa.START:]; s05 = s05[~s05.pandemic]
        summ[k] = {"boost_iter": int(m), "mean_pre": pre, "mean_post": post, "mean_9504": m95,
                   "hp_last": float(d.hp.iloc[-1]), "bhp_last": float(d.bhp.iloc[-1]),
                   "hp_2022Q4": float(d.hp.loc["2022Q4"]), "bhp_2022Q4": float(d.bhp.loc["2022Q4"]),
                   "sd_raw_05": float(s05.g.std()), "sd_ham_05": float(s05.ham.std()),
                   "sd_hp_05": float(s05.hp.std()), "ham_sd_ratio": float(s05.ham.std() / s05.g.std())}
        # v6 (review A of draft v5): boosted-HP trend growth averaged over the break model's own
        # quarters (pre: 2005Q1-2022Q3 outside the pandemic; post: 2022Q4-end), the 2022 trough, and
        # the end-point check (same iteration count, sample truncated at 2022Q4)
        bp = d.bhp.loc[pa.START:"2022Q3"]; bp = bp[~bp.index.isin(pa.PAND)]
        bq = d.bhp.loc[str(pa.BREAK):]
        yt = y.loc[:str(pa.BREAK)]
        bt_tr = pd.Series(boosted_hp_fixed(yt.values, m), yt.index)
        summ[k].update({"bhp_mean_pre": float(bp.mean()), "bhp_mean_post": float(bq.mean()),
                        "bhp_mean_diff": float(bq.mean() - bp.mean()),
                        "step_diff": float(post - pre),
                        "bhp_2022Q2": float(d.bhp.loc["2022Q2"]), "bhp_2022Q3": float(d.bhp.loc["2022Q3"]),
                        "bhp_min_2010_19": float(d.bhp.loc["2010Q1":"2019Q4"].min()),
                        "bhp_2022Q4_trunc": float(4 * bt_tr.diff().iloc[-1])})
    out = pd.concat(rows); out["quarter"] = out.quarter.astype(str)
    out.to_csv(pa.OUT / "filters_quarterly.csv", index=False)
    json.dump(summ, open(pa.OUT / "filters_summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
