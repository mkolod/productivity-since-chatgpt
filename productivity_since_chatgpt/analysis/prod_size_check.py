"""POST-HOC (not in the plan; deviation D2 in the results note). The planned power simulation
showed that the HAC(4) tests over-reject under the null (about 0.18-0.21 for the mean shift and
0.33-0.35 for the slope at nominal 10%). This script computes Monte Carlo p-values for the
headline statistics under the same AR null used in the power study (fitted to 2005Q1-2022Q3,
pandemic quarters set to the pre-period mean; no break): the 2022Q4 mean-shift t, the B1 slope t,
the Bonferroni min-p over the 8 mean-shift dates and the 2005- sup-Wald. 2,000 draws, seed
20261205 + 1. Reported beside the asymptotic p-values; nothing is replaced.
"""
from __future__ import annotations

import math
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.ar_model import ar_select_order

import prod_analysis as pa

warnings.filterwarnings("ignore")


def stats(y: np.ndarray, idx: pd.PeriodIndex, Xm, Xs, jp, js, cand_X, sw_X):
    rm = sm.OLS(y, Xm).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    rs = sm.OLS(y, Xs).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    pmin = min(sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4}).pvalues[j] for X, j in cand_X)
    supw = max(sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4}).tvalues[j] ** 2 for X, j in sw_X)
    return abs(rm.tvalues[jp]), abs(rs.tvalues[js]), pmin, supw


def main():
    f = pa.load_fernald(); lp = pa.load_bls_lp()
    rng = np.random.default_rng(pa.SEED + 1)
    rows = []
    for k, g in {"bls_lp": lp, "dtfp": f.dtfp.dropna(), "dtfp_util": f.dtfp_util.dropna()}.items():
        gs = g.loc[pa.START:]; idx = gs.index; n = len(gs)
        Dm = pa.design_X(idx); Ds = pa.design_X(idx, slope=True)
        Xm, Xs = Dm.values, Ds.values
        jp, js = list(Dm.columns).index("post"), list(Ds.columns).index("slope")
        cand_X = []
        for c in pd.period_range("2022Q4", "2024Q3", freq="Q"):
            D = pa.design_X(idx, brk=c); cand_X.append((D.values, list(D.columns).index("post")))
        sw_X = []
        for j in range(int(math.ceil(0.15 * n)), int(math.floor(0.85 * n)) + 1):
            D = pa.design_X(idx, brk=idx[j]); sw_X.append((D.values, list(D.columns).index("post")))
        obs = stats(gs.values, idx, Xm, Xs, jp, js, cand_X, sw_X)
        pre = gs.loc[:"2022Q3"].copy()
        pre[pre.index.isin(pa.PAND)] = pre[~pre.index.isin(pa.PAND)].mean()
        sel = ar_select_order(pre.values - pre.mean(), maxlag=4, ic="aic", trend="n")
        p_ar = len(sel.ar_lags) if sel.ar_lags is not None else 0
        if p_ar:
            ar = sm.tsa.AutoReg(pre.values - pre.mean(), lags=p_ar, trend="n").fit()
            phi, sig = ar.params, math.sqrt(ar.sigma2)
        else:
            phi, sig = np.array([]), pre.std(ddof=1)
        R = 2000; sims = np.empty((R, 4))
        for r in range(R):
            burn = 200; e = rng.standard_normal(n + burn) * sig; y = np.zeros(n + burn)
            for t in range(n + burn):
                y[t] = e[t] + sum(phi[i] * y[t - 1 - i] for i in range(len(phi)) if t - 1 - i >= 0)
            sims[r] = stats(y[burn:] + pre.mean(), idx, Xm, Xs, jp, js, cand_X, sw_X)
        rows.append({"series": k, "reps": R, "ar_order": p_ar,
                     "t_shift_obs": obs[0], "p_mc_shift": (sims[:, 0] >= obs[0]).mean(),
                     "t_slope_obs": obs[1], "p_mc_slope": (sims[:, 1] >= obs[1]).mean(),
                     "minp_8dates_obs": obs[2], "p_mc_bonferroni_family": (sims[:, 2] <= obs[2]).mean(),
                     "supW_obs": obs[3], "p_mc_supW": (sims[:, 3] >= obs[3]).mean(),
                     "mc_t_shift_90pct_crit": np.quantile(sims[:, 0], 0.90),
                     "mc_supW_90pct_crit": np.quantile(sims[:, 3], 0.90)})
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(pa.OUT / "posthoc_mc_pvalues.csv", index=False)


if __name__ == "__main__":
    main()
