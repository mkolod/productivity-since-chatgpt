"""The paper numbers: every number quoted in paper/paper.tex comes from analysis/output via this file.

Writes
  paper/numbers.tex   \\V{key} values (an undefined key stops the LaTeX build)
  paper/tab_*.tex     tables built from the same outputs
Run (no compute): cd productivity_since_chatgpt/analysis && python make_macros.py
Test: tests/unit/test_macros.py regenerates both and checks them against the outputs.
"""
from __future__ import annotations

import json
import re
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
PAPER = HERE.parent / "paper"
MINUS = "−"
SER = {"LP": "bls_lp", "TFP": "dtfp", "UTFP": "dtfp_util", "FLP": "fernald_dLP", "CD": "CD", "LC": "LC",
       "UTIL": "dutil"}
BBD_PER_USER_1124 = 5.4  # Bick, Blandin & Deming (2025, On the Economy, 27 Feb): users saved 5.4% of work hours
# Filippucci, Gal & Schief (2024, OECD AI Papers No. 29), abstract: "annual aggregate total-factor
# productivity growth due to AI range between 0.25-0.6 percentage points (0.4-0.9 pp. for labour
# productivity)" (checked read-only 2026-12-05, IDEAS/RePEc abstract page)
OECD_LP = (0.4, 0.9)
REG = {"4773": "1947-73", "4704": "1947-2004", "7395": "1973-95", "9504": "1995-2004", "0522": "2005-22"}


def f(x, d=2, sign=False):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    if s.lstrip("+-").strip("0.") == "":  # rounds to zero: no sign
        s = f"{abs(x):.{d}f}"
    return s.replace("-", MINUS)


def fp(p):
    """p-values: three decimals, '<0.001' below."""
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def fpk(p):
    """KPSS p-values are interpolated from a table and bounded to [0.01, 0.10]."""
    if p <= 0.01:
        return "$\\le$0.01"
    if p >= 0.10:
        return "$\\ge$0.10"
    return f"{p:.3f}"


def pct(x, d=0):
    return f"{100 * x:.{d}f}".replace("-", MINUS)


def ordinal(s: str) -> str:
    """'66' -> '66th', '72' -> '72nd' (English ordinal suffix for an integer string)."""
    n = int(s)
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _rps_csv(name):
    """RPS tracker files are withheld from the public repository (WITHHELD.json): None when absent."""
    p = OUT / name
    return pd.read_csv(p) if p.exists() else None


def _stored(keys) -> dict:
    """Values of keys computed from withheld files, read back from the committed paper/numbers.tex."""
    txt = (PAPER / "numbers.tex").read_text()
    return {k: re.search(r"\\csname pv@" + re.escape(k) + r"\\endcsname\{(.*)\}$", txt, re.M).group(1)
            for k in keys}


def load():
    C = pd.read_csv(OUT / "cal_break_slope.csv")
    return dict(
        C=C, P=pd.read_csv(OUT / "cal_power_summary.csv"), W=pd.read_csv(OUT / "cal_which_normal.csv"),
        W1=pd.read_csv(OUT / "W_which_normal.csv"), A=pd.read_csv(OUT / "A_growth_accounting.csv"),
        B2=pd.read_csv(OUT / "B2_acceleration_stat.csv"), SW=pd.read_csv(OUT / "supWald.csv"),
        MC1=pd.read_csv(OUT / "posthoc_mc_pvalues.csv"), E=pd.read_csv(OUT / "E_exogenous_regressors.csv"),
        K=json.load(open(OUT / "v2_checks.json")), BR=pd.read_csv(OUT / "v2_capital_bridge.csv"),
        CI=pd.read_csv(OUT / "C_industry_regressions.csv"), CR=pd.read_csv(OUT / "C_robust_regressions.csv"),
        CS=pd.read_csv(OUT / "C_robust_sectors.csv"), CC=json.load(open(OUT / "C_coverage.json")),
        CX=pd.read_csv(OUT / "C_exposure_correlations.csv", index_col=0),
        RA=_rps_csv("rps_aggregate.csv"), RO=_rps_csv("rps_occupation.csv"),
        RS=json.load(open(OUT / "rps_summary.json")), FC=pd.read_csv(OUT / "F_forecasts_v2.csv"),
        BT=pd.read_csv(OUT / "D2_btos_ai_use.csv"), META=json.load(open(OUT / "meta.json")),
        B1=pd.read_csv(OUT / "B1_slope_break.csv"), PW1=pd.read_csv(OUT / "power_simulation.csv"),
        # v3 (post-hoc, second-round reviews): prod_v3_checks.py
        L3=pd.read_csv(OUT / "v3_leverage.csv"), LP3=pd.read_csv(OUT / "v3_leverage_power.csv"),
        WB3=pd.read_csv(OUT / "v3_wild_weighted.csv"), ST3=pd.read_csv(OUT / "v3_survey_timing.csv"),
        K3=json.load(open(OUT / "v3_checks.json")),
        DR=pd.read_csv(OUT / "C_robust_dropped.csv"), UR=pd.read_csv(OUT / "unit_roots.csv", dtype={"sample": str}),
        FS=json.load(open(OUT / "filters_summary.json")),
        # v5 (post-hoc, author request): cyclical regressors entered jointly, prod_v5_joint.py
        JC=pd.read_csv(OUT / "v5_joint_coefs.csv"), JS=pd.read_csv(OUT / "v5_joint_summary.csv"),
        # v6: dU4 lag-bug disclosure, prod_v6_du4_fix.py
        FX=json.load(open(OUT / "v6_du4_fix.json")),
        # v7: Newey-West calendar-pairing disclosure, prod_v7_hac_fix.py
        HF=json.load(open(OUT / "v7_hac_fix.json")),
        # v8.6: extended break-date search, prod_v86_search.py
        XS=pd.read_csv(OUT / "v86_search.csv"), XP=pd.read_csv(OUT / "v86_path.csv"),
        XD=pd.read_csv(OUT / "v86_dates.csv"), XW=pd.read_csv(OUT / "v86_power.csv"),
        XE=pd.read_csv(OUT / "v86_endtest.csv"), XR=json.load(open(OUT / "v86_sim_rule.json")))


def cal(C, s, stat, dgp="fill"):
    return C[(C.series == s) & (C.stat == stat) & (C.dgp == dgp)].iloc[0]


def values(D) -> dict[str, str]:
    C, P, W, K = D["C"], D["P"], D["W"], D["K"]
    V: dict[str, str] = {}
    # ---- break design, calibrated (fill DGP = v1's null), all series
    for tag, s in SER.items():
        r = cal(C, s, "shift")
        V[f"shift-{tag}"] = f(r.est); V[f"shift-{tag}-s"] = f(r.est, sign=True)
        V[f"shift-{tag}-lo"] = f(r.lo90); V[f"shift-{tag}-hi"] = f(r.hi90)
        V[f"shift-{tag}-alo"] = f(r.est - 1.6448536 * r.se); V[f"shift-{tag}-ahi"] = f(r.est + 1.6448536 * r.se)
        V[f"shift-{tag}-pa"] = fp(r.p_asy); V[f"shift-{tag}-pc"] = fp(r.p_cal)
        V[f"shift-{tag}-cv"] = f(r.cv90); V[f"shift-{tag}-size"] = pct(r.size_nominal10)
    for tag in ["LP", "TFP", "UTFP"]:
        s = SER[tag]
        for stat, key in [("slope", "slope"), ("slope_no2023", "slopeno23"), ("shift_pre2019", "shift19"),
                          ("shift_post2023", "shift23"), ("shift_pre2019_post2023", "shift1923")]:
            r = cal(C, s, stat)
            V[f"{key}-{tag}"] = f(r.est, sign=key.startswith("slope")); V[f"{key}-{tag}-lo"] = f(r.lo90)
            V[f"{key}-{tag}-hi"] = f(r.hi90); V[f"{key}-{tag}-pc"] = fp(r.p_cal); V[f"{key}-{tag}-pa"] = fp(r.p_asy)
            V[f"{key}-{tag}-alo"] = f(r.est - 1.6448536 * r.se); V[f"{key}-{tag}-ahi"] = f(r.est + 1.6448536 * r.se)
            V[f"{key}-{tag}-cv"] = f(r.cv90); V[f"{key}-{tag}-size"] = pct(r.size_nominal10)
        r8 = cal(C, s, "max|t|_8dates"); rs = cal(C, s, "supW_2005")
        V[f"eight-{tag}-pc"] = fp(r8.p_cal); V[f"supw-{tag}-pc"] = fp(rs.p_cal)
        sw = D["SW"][(D["SW"].series == s) & (D["SW"]["sample"] == "2005-")].iloc[0]
        V[f"supw-{tag}"] = f(sw.supW, 1); V[f"supw-{tag}-date"] = sw.date; V[f"supw-{tag}-pa"] = fp(sw.p_sim)
        sw47 = D["SW"][(D["SW"].series == s) & (D["SW"]["sample"] == "1947-")].iloc[0]
        V[f"supw47-{tag}-date"] = sw47.date
        # ranges over the four null DGPs
        for stat, key in [("shift", "shift"), ("slope", "slope")]:
            rr = C[(C.series == s) & (C.stat == stat)]
            V[f"{key}-{tag}-lomin"] = f(rr.lo90.min()); V[f"{key}-{tag}-lomax"] = f(rr.lo90.max())
            V[f"{key}-{tag}-himin"] = f(rr.hi90.min()); V[f"{key}-{tag}-himax"] = f(rr.hi90.max())
            V[f"{key}-{tag}-pcmin"] = fp(rr.p_cal.min()); V[f"{key}-{tag}-pcmax"] = fp(rr.p_cal.max())
        rr = C[(C.series == s) & (C.stat.isin(["max|t|_8dates", "supW_2005"]))]
        V[f"search-{tag}-pcmin"] = fp(rr.p_cal.min()); V[f"search-{tag}-pcmax"] = fp(rr.p_cal.max())
        # power of the slope test, calibrated 10% size
        p = P[(P.series == s) & (P.stat == "slope") & (P.dgp == "fill")].iloc[0]
        for c in ["0.25", "0.4", "1.0", "1.7"]:
            k = c.replace(".", "")
            V[f"pow-{tag}-{k}"] = pct(p[f"power_cal_{c}"]); V[f"powasy-{tag}-{k}"] = pct(p[f"power_asy_{c}"])
        V[f"mde-{tag}"] = f(p.mde80_cal, 1)
        pp = P[(P.series == s) & (P.stat == "slope")]
        V[f"mde-{tag}-min"] = f(pp.mde80_cal.min(), 1); V[f"mde-{tag}-max"] = f(pp.mde80_cal.max(), 1)
        V[f"pow40-{tag}-min"] = pct(pp["power_cal_0.4"].min()); V[f"pow40-{tag}-max"] = pct(pp["power_cal_0.4"].max())
        q = P[(P.series == s) & (P.stat == "slope_no2023") & (P.dgp == "fill")].iloc[0]
        V[f"mdeno23-{tag}"] = f(q.mde80_cal, 1)
        b1 = D["B1"][(D["B1"].series == s) & (D["B1"].hac == "hac4")].iloc[0]
        V[f"v1mde-{tag}"] = f(b1.MDE_slope_80pct_10pct, 1)
    pall = P[(P.stat == "slope") & P.series.isin(["bls_lp", "dtfp", "dtfp_util"])]
    V["mde-all-min"] = f(pall.mde80_cal.min(), 1); V["mde-all-max"] = f(pall.mde80_cal.max(), 1)
    V["pow40-all-min"] = pct(pall["power_cal_0.4"].min()); V["pow40-all-max"] = pct(pall["power_cal_0.4"].max())
    V["v1-slope-size-lo"] = pct(D["PW1"][(D["PW1"].test == "slope") & (D["PW1"].true_value == 0)].power_10pct.min())
    V["v1-slope-size-hi"] = pct(D["PW1"][(D["PW1"].test == "slope") & (D["PW1"].true_value == 0)].power_10pct.max())
    V["v1-shift-size-lo"] = pct(D["PW1"][(D["PW1"].test == "shift") & (D["PW1"].true_value == 0)].power_10pct.min())
    V["v1-shift-size-hi"] = pct(D["PW1"][(D["PW1"].test == "shift") & (D["PW1"].true_value == 0)].power_10pct.max())
    r = C[(C.series == "bls_lp") & (C.stat == "slope") & (C.dgp == "fill")].iloc[0]
    V["reps"] = f"{int(r.reps):,}"
    V["ar-LP"] = str(int(r.ar_order)); V["phi-LP"] = f(float(r.phi), 3) if isinstance(r.phi, str) and r.phi else "n/a"
    # ---- which normal, seam-free + calibrated
    for tag in ["LP", "TFP", "UTFP", "CD"]:
        s = SER[tag]
        for rk, reg in REG.items():
            w = W[(W.series == s) & (W.regime == reg)].iloc[0]
            b = f"wn-{tag}-{rk}"
            V[b] = f(w.est, sign=True); V[b + "-lo"] = f(w.lo90); V[b + "-hi"] = f(w.hi90)
            V[b + "-pc"] = fp(w.p_cal); V[b + "-q"] = fp(w.q_bh_cal); V[b + "-cv"] = f(w.cv90)
            V[b + "-alo"] = f(w.est - 1.6448536 * w.se); V[b + "-ahi"] = f(w.est + 1.6448536 * w.se)
            V[f"mean-{tag}-{rk}"] = f(w.regime_mean)
            w1 = D["W1"][(D["W1"].series == s) & (D["W1"].regime == reg) & (D["W1"].hac == "hac4")].iloc[0]
            V[b + "-v1lo"] = f(w1.lo90); V[b + "-v1hi"] = f(w1.hi90)
        V[f"post-{tag}"] = f(W[W.series == s].post_mean.iloc[0])
    # ---- descriptive checks
    V["rank-pct"] = f(K["rank_pct_to_2004"], 0); V["rank-n"] = str(K["rank_n_windows_to_2004"])
    V["rank-ord"] = ordinal(V["rank-pct"]); V["rank22-ord"] = ordinal(f(K["rank_pct_to_2022Q3_nonpand"], 0))
    V["rank-first"] = K["rank_first_window_end"]
    V["rank22-pct"] = f(K["rank_pct_to_2022Q3_nonpand"], 0); V["rank22-n"] = str(K["rank_n_windows_to_2022Q3_nonpand"])
    V["win2020Q3"] = f(K["window_2020Q3"]); V["win2021Q2"] = f(K["window_2021Q2"])
    V["lastge"] = K["last_nonpand_window_ge_post"]; V["lastge-v"] = f(K["last_nonpand_window_ge_post_value"])
    V["mean22Q13"] = f(K["mean_2022Q1_Q3"]); V["mean0519"] = f(K["mean_2005_2019"])
    V["post23"] = f(K["post_mean_from_2023Q1"]); V["post23-n"] = str(K["post_n_from_2023Q1"])
    V["g4last"] = f(K["four_q_growth_last"], 1)
    V["utilshare-tfp"] = pct(K["util_share_of_tfp_shift"]); V["utilshare-flp"] = pct(K["util_share_of_dlp_shift"])
    V["cdshare-flp"] = pct(K["cd_share_of_dlp_shift"])
    V["tfpshare-flp"] = pct(K["shift_tfp"] / K["shift_fernald_dLP"])
    br = D["BR"].set_index("part")
    for k, nm in [("ipe", "info_processing_equip"), ("sw", "software"), ("rd", "r_and_d"), ("oe", "other_equip"),
                  ("st", "struct"), ("oth", "other_assets_and_residual"), ("hrs", "hours_term")]:
        V[f"br-{k}"] = f(br.loc[nm, "est"], sign=True); V[f"br-{k}-lo"] = f(br.loc[nm, "lo90"])
        V[f"br-{k}-hi"] = f(br.loc[nm, "hi90"]); V[f"br-{k}-post"] = f(br.loc[nm, "post_mean"])
    V["br-assets5"] = f(K["bridge_assets5_sum"], sign=True); V["br-total"] = f(K["bridge_sum"], sign=True)
    V["br-assets-all"] = f(K["bridge_assets5_sum"] + br.loc["other_assets_and_residual", "est"], sign=True)
    E = D["E"]
    for k, sname in [("LP", "bls_lp"), ("TFP", "dtfp")]:
        for spec, key in [("base", "base"), ("+dutil", "u"), ("+dU4", "du"), ("+CD", "cd"), ("+dutil+dU4", "udu")]:
            z = E[(E.series == sname) & (E.spec == spec) & (E.hac == "hac4")]
            if len(z):
                z = z.iloc[0]
                V[f"E-{k}-{key}"] = f(z.b_est); V[f"E-{k}-{key}-lo"] = f(z.b_lo90); V[f"E-{k}-{key}-hi"] = f(z.b_hi90)
        V[f"E-{k}-n"] = str(K[f"E_n_{SER[k]}"])
    V["lp2025Q4"] = f(K["lp_2025Q4"], 1)
    b2 = D["B2"].set_index("series")
    for tag in ["LP", "TFP", "UTFP"]:
        r = b2.loc[SER[tag]]
        V[f"S-{tag}"] = f(r.S_last, 1, sign=True); V[f"Spct-{tag}"] = f(r.S_last_percentile, 0)
        V[f"Spct-{tag}-ord"] = ordinal(V[f"Spct-{tag}"])
        V[f"S95-{tag}"] = f(r.S_1995_match, 1, sign=True); V[f"S95pct-{tag}"] = f(r.S_1995_match_percentile, 0)
        V[f"a4-{tag}"] = f(r.a4_last, 1); V[f"a4m8-{tag}"] = f(r.a4_last_minus8, 1)
    V["S-match"] = b2.loc["bls_lp", "match_1995"]
    mc1 = D["MC1"].set_index("series")
    V["v1mc-LP-slope"] = fp(mc1.loc["bls_lp", "p_mc_slope"])
    # ---- industry
    CC = D["CC"]; V["ind-n"] = str(CC["n_analysis"]); V["ind-nfile"] = str(CC["n_4digit_in_file"])
    V["ind-post"] = f(CC["w_mean_post"], 1); V["ind-pre"] = f(CC["w_mean_b1519"], 1)
    V["ind-man"] = str(CC["sector_counts"]["Manufacturing"]); V["ind-ret"] = str(CC["sector_counts"]["Retail trade"])
    V["ind-whl"] = str(CC["sector_counts"]["Wholesale trade"]); V["ind-info"] = str(CC["sector_counts"]["Information"])
    V["ind-ndrop"] = str(CC["n_matched"] - CC["n_analysis"])
    CR = D["CR"]

    def cr(spec, wt=True):
        return CR[(CR.spec == spec) & (CR.weighted == wt)].iloc[0]
    for spec, key in [("C1", "c1"), ("C2", "c2"), ("C1 + baseline only", "base"), ("C1 + hours shock only", "hrs"),
                      ("post-period growth, no controls", "post")]:
        for wt, wk in [(True, "w"), (False, "u")]:
            r = cr(spec, wt)
            V[f"ind-{key}-{wk}"] = f(r.est); V[f"ind-{key}-{wk}-lo"] = f(r.lo90); V[f"ind-{key}-{wk}-hi"] = f(r.hi90)
    for sec, key in [("Manufacturing", "man"), ("Retail trade", "ret"), ("Wholesale trade", "whl")]:
        for wt, wk in [(True, "w"), (False, "u")]:
            r = cr(f"C2 without {sec}", wt)
            V[f"ind-c2no{key}-{wk}"] = f(r.est); V[f"ind-c2no{key}-{wk}-lo"] = f(r.lo90)
            V[f"ind-c2no{key}-{wk}-hi"] = f(r.hi90)
    r = cr("C2, sector-clustered", False); V["ind-wild-c2"] = fp(r.p_wild_cluster)
    r = cr("C1, sector-clustered", False); V["ind-wild-c1"] = fp(r.p_wild_cluster)
    V["ind-G"] = str(int(CR[CR.spec == "C2, sector-clustered"].vcov.iloc[0].split("G=")[1]))
    V["ind-between"] = pct(D["CS"].between_var_contrib.sum())
    ci = D["CI"]; ci = ci[ci.weighted.astype(str) == "True"]
    z = ci[(ci.measure == "E1_eloundou_human") & (ci.spec == "placebo")].iloc[0]
    V["ind-plac"] = f(z.est); V["ind-plac-lo"] = f(z.lo90); V["ind-plac-hi"] = f(z.hi90)
    z = ci[(ci.measure == "E4_webb_ai") & (ci.spec == "placebo")].iloc[0]; V["ind-webbplac"] = f(z.est)
    z = ci[(ci.measure == "E1_eloundou_human") & (ci.spec == "C1")].iloc[0]; V["ind-mde"] = f(z.MDE_80pct_10pct, 1)
    # ---- RPS
    R = D["RS"]
    V["rps-conv"] = f(R["conversion"]); V["rps-s1124"] = f(R["saved_1124"]); V["rps-s0526"] = f(R["saved_0526"])
    V["rps-s0826"] = f(R["saved_0826"]); V["rps-s0225"] = f(R["saved_0225"])
    V["rps-s0826-se"] = f(R["saved_0826_se"]); V["rps-s0526-se"] = f(R["saved_0526_se"])
    V["rps-lw0824"] = f(R["lastweek_0824"], 1); V["rps-lw0526"] = f(R["lastweek_0526"], 1)
    V["rps-lw0826"] = f(R["lastweek_0826"], 1)
    V["rps-hs1124"] = f(R["hours_share_1124"], 1); V["rps-hs0526"] = f(R["hours_share_0526"], 1)
    V["rps-lvl0526"] = f(R["level_gain_0526"], 1); V["rps-lvl0826"] = f(R["level_gain_0826"], 1)
    V["rps-yr0526"] = f(R["ppyr_since_break_0526"]); V["rps-yr0826"] = f(R["ppyr_since_break_0826"])
    V["rps-yrobs"] = f(R["ppyr_observed_1124_0526"])
    lo = min(R["ppyr_since_break_0826"], R["ppyr_observed_1124_0526"]); hi = R["ppyr_since_break_0526"]
    V["rps-yr-lo"] = f(lo, 1); V["rps-yr-hi"] = f(hi, 1)
    V["rps-share-lo"] = pct(lo / float(cal(C, "bls_lp", "shift").est)); V["rps-share-hi"] = pct(hi / float(cal(C, "bls_lp", "shift").est))
    V["rps-covshare"] = pct(R["occ_cov_share_adoption"]); V["rps-covshare0526"] = pct(R["occ_cov_share_adoption_0526"])
    V["rps-corr"] = f(R["occ_corr_adoption_saved"])
    V["rps-all-ad"] = f(R["all_adoption"], 1); V["rps-all-pu"] = f(R["all_per_user"], 1)
    V["rps-all-s"] = f(R["all_saved"], 1)
    V["rps-pu-med"] = f(R["occ_per_user_median"], 1)
    if D["RO"] is not None:
        RO = D["RO"].set_index("occupation")
        # v3: one worked example only (author decision, 2026-12-05: no occupation table or figure)
        V["rps-cm-ad"] = f(RO.loc["Computer & Math", "adoption"], 1); V["rps-cm-s"] = f(RO.loc["Computer & Math", "saved"], 1)
        # Illustrative example, v6 (author decision D3, 2026-12-05): the tracker's directly measured hours
        # saved in computer & math occupations (non-users count as zero) and the adoption share, both from
        # the August 2026 wave, so waves and definitions are not mixed. No conversion to output.
        V["rps-cm-wave"] = str(RO.loc["Computer & Math", "wave"])
        V["rps-cm-se"] = f(RO.loc["Computer & Math", "saved_se"], 2)
        V["rps-cm-s2"] = f(RO.loc["Computer & Math", "saved"], 2)
    else:  # withheld tracker file: values as last generated
        V.update(_stored(['rps-cm-ad', 'rps-cm-s', 'rps-cm-wave', 'rps-cm-se', 'rps-cm-s2']))
    V["oecd-lp-lo"] = f(OECD_LP[0], 1); V["oecd-lp-hi"] = f(OECD_LP[1], 1)
    # ---- forecasts and BTOS
    FC = D["FC"].set_index("forecast")
    V["fc-acem"] = f(FC.iloc[0].lo, 3); V["fc-oecd-lo"] = f(FC.iloc[1].lo); V["fc-oecd-hi"] = f(FC.iloc[1].hi, 1)
    V["fc-ab"] = f(FC.iloc[2].lo); V["fc-gs"] = f(FC.iloc[3].lo, 1)
    bt = D["BT"][D["BT"].series == "uses_ai_now"].sort_values("ref_end")
    V["btos-last"] = f(bt.pct.iloc[-1], 0); V["btos-first"] = f(bt.pct.iloc[0], 1)
    dr = pd.read_csv(OUT / "C_robust_dropped.csv")
    V["ind-drop24"] = str(int((dr.last_year == 2024).sum())); V["ind-drop23"] = str(int((dr.last_year == 2023).sum()))
    V["rps-years-lo"] = f(R["years_since_break_0526"], 1); V["rps-years-hi"] = f(R["years_since_break_0826"], 2)
    p = P[(P.series == "bls_lp") & (P.stat == "slope") & (P.dgp == "fill")].iloc[0]
    V["mde-LP-extra"] = f(p.mde80_cal * (int(D["META"]["post_quarters_fernald"]) - 1) / 4, 1)
    V["T"] = D["META"]["T_fernald"]; V["npost"] = str(D["META"]["post_quarters_fernald"])
    V.update(values_v3(D))
    V.update(values_v5(D))
    return V


def values_v3(D) -> dict[str, str]:
    """Numbers added in draft v3 (post-hoc, after the second-round reviews)."""
    V: dict[str, str] = {}
    C, P, W, K3, L3, LP3 = D["C"], D["P"], D["W"], D["K3"], D["L3"], D["LP3"]
    # N16 / D8: slope without 2023 and without 2022Q4 (trend on 2024Q1-2026Q3)
    for tag in ["LP", "TFP", "UTFP"]:
        s = SER[tag]
        for stat, key in [("slope_no2023", "lev23"), ("slope_no2023_no22q4", "slopeno2223")]:
            r = L3[(L3.series == s) & (L3.stat == stat) & (L3.dgp == "fill")].iloc[0]
            V[f"{key}-{tag}"] = f(r.est, sign=True); V[f"{key}-{tag}-lo"] = f(r.lo90); V[f"{key}-{tag}-hi"] = f(r.hi90)
            V[f"{key}-{tag}-pc"] = fp(r.p_cal); V[f"{key}-{tag}-cv"] = f(r.cv90)
            rr = L3[(L3.series == s) & (L3.stat == stat)]
            V[f"{key}-{tag}-pcmin"] = fp(rr.p_cal.min()); V[f"{key}-{tag}-pcmax"] = fp(rr.p_cal.max())
            pw = LP3[(LP3.series == s) & (LP3.stat == stat) & (LP3.dgp == "fill")].iloc[0]
            V[f"{key}-{tag}-mde"] = f(pw.mde80_cal, 1)
        V[f"slopeno2223-{tag}-n"] = str(int(L3[(L3.series == s) & (L3.stat == "slope_no2023_no22q4")].n_undummied_post.iloc[0]))
    # reproduction check: the v2 row recomputed from the same draws
    for tag in ["LP", "TFP", "UTFP"]:
        a = L3[(L3.series == SER[tag]) & (L3.stat == "slope_no2023") & (L3.dgp == "fill")].iloc[0]
        b = cal(C, SER[tag], "slope_no2023")
        assert abs(a.lo90 - b.lo90) < 1e-9 and abs(a.p_cal - b.p_cal) < 1e-12, "v3 leverage run does not reproduce v2"
    # N15: white-noise nulls and the slope critical values
    z = C[(C.stat == "slope") & C.series.isin(["bls_lp", "dtfp", "dtfp_util"])]
    wn = z[z.ar_order == 0]
    V["wn-count"] = str(len(wn)); V["wn-total"] = str(len(z))
    V["cvslope-wn-min"] = f(wn.cv90.min()); V["cvslope-wn-max"] = f(wn.cv90.max())
    V["cvslope-LP-fill"] = f(cal(C, "bls_lp", "slope").cv90)
    # N11: calibrated regime p and q for output per hour (used in text)
    for rk, reg in REG.items():
        w = W[(W.series == "bls_lp") & (W.regime == reg)].iloc[0]
        V[f"wnp-LP-{rk}"] = fp(w.p_cal); V[f"wnq-LP-{rk}"] = f(w.q_bh_cal)
    # N14: weighted and unweighted wild cluster bootstrap (full enumeration)
    WB = D["WB3"]
    for spec, k in [("C1", "c1"), ("C2", "c2")]:
        for wt, wk in [(True, "w"), (False, "u")]:
            r = WB[(WB.spec == f"{spec}, sector-clustered") & (WB.weighted == wt)].iloc[0]
            V[f"wild3-{k}-{wk}"] = fp(r.p_wild_enum)
    V["wild3-draws"] = f"{int(WB.draws.iloc[0]):,}"
    DR = D["DR"].sort_values(["last_year", "sector", "industry"], ascending=[False, True, True])
    V["ind-dropped-names"] = "; ".join(f"{r.industry} ({r.last_year})" for r in DR.itertuples()).replace("&", "\\&")
    # N1-N6: survey
    V["rps-yrobs26"] = f(K3["obs_1124_0826"]); V["rps-se26"] = f(K3["se_launch_0826"], 3)
    V["rps-se26-2"] = f(K3["se_launch_0826"])
    V["rps-ci26-lo"] = f(K3["lo90_launch_0826"]); V["rps-ci26-hi"] = f(K3["hi90_launch_0826"])
    V["rps-range-lo"] = f(K3["range_lo"], 1); V["rps-range-hi"] = f(K3["range_hi"], 1)
    V["rps-ratio-0522"] = pct(K3["ratio_0826_shift"]); V["rps-ratio-0519"] = pct(K3["ratio_0826_shift19"])
    V["rps-ratio-4704"] = pct(K3["ratio_0826_gap47"])
    V["rps-shift-unr"] = f(K3["shift_lp"], 3); V["rps-shift19-unr"] = f(K3["shift19_lp"], 3)
    V["rps-gap47-unr"] = f(K3["gap47_lp"], 3); V["rps-yr0826-unr"] = f(D["RS"]["ppyr_since_break_0826"], 3)
    V["rps-lwratio"] = f(K3["per_lastweek_user_0826"], 1)
    V["shiftpow-030"] = pct(K3["shiftpow_030"]); V["shiftpow-040"] = pct(K3["shiftpow_040"])
    V["shiftpow-050"] = pct(K3["shiftpow_050"]); V["shiftpow-yr0826"] = pct(K3["shiftpow_yr0826"])
    V["shiftpow-yr0526"] = pct(K3["shiftpow_yr0526"])
    V["shiftmde-LP"] = f(P[(P.series == "bls_lp") & (P.stat == "shift") & (P.dgp == "fill")].mde80_cal.iloc[0], 1)
    V["tim-g-first"] = f(K3["timing_first_gain"]); V["tim-g-last"] = f(K3["timing_last_gain"])
    V["tim-b-first"] = f(K3["timing_first_bls"]); V["tim-b-last"] = f(K3["timing_last_bls"])
    V["tim-b-max"] = f(K3["timing_max_bls"])
    V["rps-s0825"] = f(K3["saved_0825"]); V["rps-s0525"] = f(K3["saved_0525"]); V["rps-s1125"] = f(K3["saved_1125"])
    if D["RA"] is not None:
        RA = D["RA"].set_index("wave")
        V["rps-se-ratio"] = f(D["RS"]["saved_0826_se"] / RA.loc[["11/24", "02/25", "05/25", "08/25", "11/25", "02/26", "05/26"], "saved_se"].mean(), 1)
    else:  # withheld tracker file: values as last generated
        V.update(_stored(['rps-se-ratio']))
    V["rps-se-early-lo"] = f(K3["se_earlier_min"]); V["rps-se-early-hi"] = f(K3["se_earlier_max"])
    # trend filters (prod_filters.py), v4 figure
    for tag, k in [("LP", "bls_lp"), ("TFP", "dtfp")]:
        z = D["FS"][k]
        V[f"flt-{tag}-hp"] = f(z["hp_last"]); V[f"flt-{tag}-bhp"] = f(z["bhp_last"])
        V[f"flt-{tag}-bhp22"] = f(z["bhp_2022Q4"]); V[f"flt-{tag}-hp22"] = f(z["hp_2022Q4"]); V[f"flt-{tag}-iter"] = str(z["boost_iter"])
        V[f"flt-{tag}-hamsd"] = f(z["ham_sd_ratio"], 1); V[f"flt-{tag}-pre"] = f(z["mean_pre"])
        V[f"flt-{tag}-post"] = f(z["mean_post"])
        # v6: same-quarter boosted-HP averages, the 2022 trough and the end-point check
        V[f"flt-{tag}-bpre"] = f(z["bhp_mean_pre"]); V[f"flt-{tag}-bpost"] = f(z["bhp_mean_post"])
        V[f"flt-{tag}-bdiff"] = f(z["bhp_mean_diff"], sign=True); V[f"flt-{tag}-sdiff"] = f(z["step_diff"], sign=True)
        V[f"flt-{tag}-b22q2"] = f(z["bhp_2022Q2"]); V[f"flt-{tag}-b22q3"] = f(z["bhp_2022Q3"])
        V[f"flt-{tag}-bmin1019"] = f(z["bhp_min_2010_19"]); V[f"flt-{tag}-btrunc"] = f(z["bhp_2022Q4_trunc"])
    # stationarity pretests (prod_unit_roots.py)
    UR = D["UR"]
    for r in UR.itertuples():
        b = f"ur-{'LP' if r.series == 'bls_lp' else 'TFP'}-{r.sample}-{UR_FORM[r.form]}"
        V[b + "-adf"] = f(r.adf_stat); V[b + "-adfp"] = fp(r.adf_p); V[b + "-lags"] = str(r.adf_lags)
        V[b + "-kpss"] = f(r.kpss_stat, 3); V[b + "-kpssp"] = fpk(r.kpss_p); V[b + "-max"] = str(r.adf_maxlag)
        # N17: bridge column totals (rows sum exactly to capital deepening)
    br = D["BR"].set_index("part"); parts = br.drop(index="total_CD")
    V["br-pre-total"] = f(parts.pre_mean.sum()); V["br-post-total"] = f(parts.post_mean.sum())
    return V


JTAG = {"bls_lp": "LP", "dtfp": "TFP"}
WORDS = {12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen",
         18: "eighteen", 19: "nineteen", 20: "twenty"}
JTERMS = {"post": "brk", "dU4": "du", "CD": "cd", "dutil": "u"}


def values_v5(D) -> dict[str, str]:
    """Numbers added for draft v5 (post-hoc, author request 2026-12-05): joint cyclical regressors."""
    V: dict[str, str] = {}
    JC, JS = D["JC"], D["JS"]
    for s_, tag in JTAG.items():
        c = JC[(JC.series == s_) & (JC.dgp == "fill")]
        for r in c.itertuples():
            b = f"J-{tag}-{'base' if r.model == 'break_only' else JTERMS[r.term]}"
            V[b] = f(r.est); V[b + "-s"] = f(r.est, sign=True)
            V[b + "-alo"] = f(r.est - 1.6448536 * r.se); V[b + "-ahi"] = f(r.est + 1.6448536 * r.se)
            V[b + "-clo"] = f(r.lo90); V[b + "-chi"] = f(r.hi90); V[b + "-pc"] = fp(r.p_cal); V[b + "-pa"] = fp(r.p_asy)
        z = JS[(JS.series == s_) & (JS.dgp == "fill")].iloc[0]
        zz = JS[JS.series == s_]
        V[f"J-{tag}-n"] = str(int(z.n)); V[f"J-{tag}-q"] = str(int(z.q))
        V[f"J-{tag}-wald"] = f(z.wald, 1); V[f"J-{tag}-wpa"] = fp(z.p_wald_asy); V[f"J-{tag}-wpc"] = fp(z.p_wald_cal)
        V[f"J-{tag}-wpcmin"] = fp(zz.p_wald_cal.min()); V[f"J-{tag}-wpcmax"] = fp(zz.p_wald_cal.max())
        V[f"J-{tag}-r2b"] = f(z.adjr2_base); V[f"J-{tag}-r2j"] = f(z.adjr2_joint)
        V[f"J-{tag}-r2nb"] = f(z.adjr2_np_base); V[f"J-{tag}-r2nj"] = f(z.adjr2_np_joint)
        V[f"J-{tag}-db"] = f(z.db); V[f"J-{tag}-dbsh"] = pct(z.db_share); V[f"J-{tag}-db3"] = f(z.db, 3, sign=True)
        # v6: post-break quarters in the cyclical-model sample (the full post window less dropped quarters)
        T = pd.Period(D["META"]["T_bls_lp"], "Q"); n_full = (T - pd.Period("2005Q1", "Q")).n + 1
        V[f"J-{tag}-npost-w"] = WORDS[int(D["META"]["post_quarters_bls"]) - (n_full - int(z.n))]
        for x in ["dU4", "CD", "dutil"]:
            if not pd.isna(z.get(f"contrib_{x}", float("nan"))):
                V[f"J-{tag}-ct-{JTERMS[x]}"] = f(z[f"contrib_{x}"], sign=True)
                V[f"J-{tag}-ct3-{JTERMS[x]}"] = f(z[f"contrib_{x}"], 3, sign=True)
                V[f"J-{tag}-cs-{JTERMS[x]}"] = pct(z[f"contrib_share_{x}"])
                V[f"J-{tag}-dl-{JTERMS[x]}"] = f(z[f"delta_{x}"])
    # v6: dU4 lag-bug disclosure (prod_v6_du4_fix.py)
    FX = D["FX"]
    for q in ["2026Q1", "2026Q2", "2026Q3"]:
        V[f"fix-old-{q}"] = f(FX[f"old_{q}"]); V[f"fix-new-{q}"] = f(FX[f"new_{q}"])
    for s_, tag in JTAG.items():
        V[f"fix-brk-old-{tag}"] = f(FX[f"brk_old_{s_}"]); V[f"fix-brk-new-{tag}"] = f(FX[f"brk_new_{s_}"])
    # v7: Newey-West calendar-pairing disclosure (prod_v7_hac_fix.py)
    HF = D["HF"]
    V["hfix-t7max"] = f(HF["t7_max_endpoint_change"]); V["hfix-t11max"] = f(HF["t11_max_endpoint_change"])
    for s_, tag in JTAG.items():
        for model, key in [("break_only_post", "base"), ("joint_post", "brk")]:
            h = HF[f"{s_}_{model}"]
            V[f"hfix-{tag}-{key}-se-old"] = f(h["se_old"], 3); V[f"hfix-{tag}-{key}-se-new"] = f(h["se_new"], 3)
            V[f"hfix-{tag}-{key}-clo-old"] = f(h["lo_old"]); V[f"hfix-{tag}-{key}-chi-old"] = f(h["hi_old"])
            V[f"hfix-{tag}-{key}-clo-new"] = f(h["lo_new"]); V[f"hfix-{tag}-{key}-chi-new"] = f(h["hi_new"])
    # ---- v8.6: extended break-date search (S2 primary by the pre-set rule, S1 = raw sup-Wald)
    assert D["XR"]["primary"] == "S2"
    V["ext-late-S1"] = pct(D["XR"]["rows"][0]["late_share_S1"])
    V["ext-late-S2"] = pct(D["XR"]["rows"][0]["late_share_S2"])
    for tag in ["LP", "FLP", "TFP", "UTFP"]:
        x = ext(D, tag)
        a, b = x["S2"], x["S1"]
        V[f"ext-{tag}-date"] = a.date; V[f"ext-{tag}"] = f(a.est); V[f"ext-{tag}-p"] = fp(a.p_family)
        V[f"ext-{tag}-lo"] = f(a.sim_lo90); V[f"ext-{tag}-hi"] = f(a.sim_hi90)
        V[f"ext-{tag}-pmin"] = fp(x["S2p"].min()); V[f"ext-{tag}-pmax"] = fp(x["S2p"].max())
        V[f"ext-{tag}-S1date"] = b.date; V[f"ext-{tag}-S1p"] = fp(b.p_family)
        V[f"ext-{tag}-25"] = f(x["q25"].est); V[f"ext-{tag}-25p"] = fp(x["q25"].p_pointwise)
        V[f"ext-{tag}-end"] = fp(x["end"].p_family); V[f"ext-{tag}-near"] = pct(x["near"])
        V[f"ext-{tag}-nset"] = str(x["nset"])
    V["ext-ncand"] = str(D["XP"].date.nunique())
    for size, key in [(1.5, "15"), (2.0, "20"), (3.0, "30")]:
        w = D["XW"]; w = w[(w.series == "bls_lp") & (w.stat == "S2") & (w.true_date == "2022Q4") & np.isclose(w["shift"], size)]
        V[f"ext-pow-{key}"] = pct(w.reject10.iloc[0])
        w = D["XW"]; w = w[(w.series == "bls_lp") & (w.stat == "S2") & (w.true_date == "2025Q1") & np.isclose(w["shift"], size)]
        V[f"ext-pow25-{key}"] = pct(w.reject10.iloc[0])
    return V


def ext(D, tag) -> dict:
    """One series of the v8.6 search: main-null rows, range over the five nulls, date uncertainty."""
    k = SER[tag]; S = D["XS"][D["XS"].series == k]; P = D["XP"][(D["XP"].series == k) & (D["XP"].null == "fill")]
    d = D["XD"][D["XD"].series == k]; sel = pd.Period(d.true_date.iloc[0], "Q")
    near = [abs((pd.Period(q, "Q") - sel).n) <= 2 for q in d.date]
    return {"S2": S[(S.stat == "S2") & (S.null == "fill")].iloc[0], "S1": S[(S.stat == "S1") & (S.null == "fill")].iloc[0],
            "S2p": S[S.stat == "S2"].p_family, "S1p": S[S.stat == "S1"].p_family,
            "q25": P[P.date == "2025Q1"].iloc[0],
            "end": D["XE"][(D["XE"].series == k) & (D["XE"].null == "fill")].iloc[0],
            "near": float(d.share[near].sum()), "nset": int(d.in_90_set.sum())}


# ------------------------------------------------------------------ tables
NAMES3 = {"LP": "Output per hour", "FLP": "Output per hour (Fernald)", "TFP": "TFP", "UTFP": "Util.-adj.\\ TFP"}


def tab_search(D):
    """Table 1: the date search (primary), then the fixed-date test and the shorter searches."""
    rows = []
    for tag, nm in NAMES3.items():
        x = ext(D, tag); a = x["S2"]; c = cal(D["C"], SER[tag], "shift")
        e = cal(D["C"], SER[tag], "max|t|_8dates"); w = cal(D["C"], SER[tag], "supW_2005")
        rows.append(f"{nm} & {a.date} & {f(a.est)} & [{f(a.sim_lo90)}, {f(a.sim_hi90)}] & {fp(a.p_family)} & "
                    f"{f(c.est)} & [{f(c.lo90)}, {f(c.hi90)}] & {fp(c.p_cal)} & {fp(e.p_cal)} & {fp(w.p_cal)} ({w.date}) \\\\")
    return "\n".join(rows)


def tab_extsearch(D):
    """Appendix: both statistics, the range over five nulls, 2025Q1, the 2026 test, date uncertainty."""
    rows = []
    for tag, nm in NAMES3.items():
        x = ext(D, tag); a, b = x["S2"], x["S1"]
        rg = lambda p: f"{fp(p.min())}--{fp(p.max())}"  # noqa: E731
        rows.append(f"{nm} & {a.date} & {fp(a.p_family)} & {rg(x['S2p'])} & {b.date} & {fp(b.p_family)} & {rg(x['S1p'])} & "
                    f"{f(x['q25'].est)} ({fp(x['q25'].p_pointwise)}) & {fp(x['end'].p_family)} & {pct(x['near'])} & {x['nset']} \\\\")
    return "\n".join(rows)
def tab_breaks(D):
    C = D["C"]; rows = []
    names = {"LP": "Output per hour", "TFP": "TFP", "UTFP": "Util.-adj.\\ TFP"}
    for tag, nm in names.items():
        s = SER[tag]; a = cal(C, s, "shift"); e = cal(C, s, "max|t|_8dates"); w = cal(C, s, "supW_2005")
        sw = D["SW"][(D["SW"].series == s) & (D["SW"]["sample"] == "2005-")].iloc[0]
        rows.append(f"{nm} & {f(a.est)} & [{f(a.est - 1.6448536 * a.se)}, {f(a.est + 1.6448536 * a.se)}] & {fp(a.p_asy)} & "
                    f"[{f(a.lo90)}, {f(a.hi90)}] & {fp(a.p_cal)} & {fp(e.p_cal)} & {f(sw.supW, 1)} ({sw.date}) & "
                    f"{fp(sw.p_sim)} & {fp(w.p_cal)} \\\\")
    return "\n".join(rows)


def tab_timing(D):
    C = D["C"]; rows = []
    lab = [("shift", "Baseline: 2005Q1--2022Q3 vs 2022Q4--"), ("shift_pre2019", "Benchmark 2005Q1--2019Q4"),
           ("shift_post2023", "Post window from 2023Q1"), ("shift_pre2019_post2023", "Both changes")]
    for stat, nm in lab:
        cells = []
        for tag in ["LP", "TFP", "UTFP"]:
            r = cal(C, SER[tag], stat)
            cells.append(f"{f(r.est, sign=True)} [{f(r.lo90)}, {f(r.hi90)}]")
        rows.append(nm + " & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)


def tab_slope(D):
    C, P = D["C"], D["P"]; rows = []
    names = {"LP": "Output per hour", "TFP": "TFP", "UTFP": "Util.-adj.\\ TFP"}
    for tag, nm in names.items():
        s = SER[tag]; r = cal(C, s, "slope"); n23 = cal(C, s, "slope_no2023")
        p = P[(P.series == s) & (P.stat == "slope") & (P.dgp == "fill")].iloc[0]
        L3 = D["L3"]; m = L3[(L3.series == s) & (L3.stat == "slope_no2023_no22q4") & (L3.dgp == "fill")].iloc[0]
        rows.append(f"{nm} & {f(r.est, sign=True)} & [{f(r.est - 1.6448536 * r.se)}, {f(r.est + 1.6448536 * r.se)}] & "
                    f"[{f(r.lo90)}, {f(r.hi90)}] & {fp(r.p_cal)} & {f(n23.est, sign=True)} [{f(n23.lo90)}, {f(n23.hi90)}] & "
                    f"{f(m.est, sign=True)} [{f(m.lo90)}, {f(m.hi90)}] & "
                    f"{f(r.cv90)} & {pct(p['power_cal_0.25'])} & {pct(p['power_cal_0.4'])} & {pct(p['power_cal_1.0'])} & "
                    f"{pct(p['power_cal_1.7'])} & {f(p.mde80_cal, 1)} \\\\")
    return "\n".join(rows)


def tab_regimes(D):
    W = D["W"]; rows = []
    regl = {"4773": "1947--73", "4704": "1947--2004", "7395": "1973--95", "9504": "1995--2004", "0522": "2005--22"}
    for rk, reg in REG.items():
        lp = W[(W.series == "bls_lp") & (W.regime == reg)].iloc[0]
        cells = [f(lp.regime_mean)]
        for tag in ["LP", "TFP", "UTFP", "CD"]:
            w = W[(W.series == SER[tag]) & (W.regime == reg)].iloc[0]
            cells.append(f"{f(w.est, sign=True)} [{f(w.lo90)}, {f(w.hi90)}] ({fp(w.p_cal)}; {fp(w.q_bh_cal)})")
        rows.append(regl[rk] + " & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)


def tab_dgp(D):
    C, P = D["C"], D["P"]; rows = []
    nm = {"fill": "AR, pandemic filled (v1)", "pre2019": "AR, 2005--19 only", "kalman": "AR, exact ML, pandemic missing",
          "boot": "AR 2005--19, resampled residuals"}
    for dgp, lab in nm.items():
        cells = []
        for tag in ["LP", "TFP", "UTFP"]:
            s = SER[tag]; a = cal(C, s, "shift", dgp); b = cal(C, s, "slope", dgp)
            p = P[(P.series == s) & (P.stat == "slope") & (P.dgp == dgp)].iloc[0]
            cells.append(f"{fp(a.p_cal)} & [{f(b.lo90)}, {f(b.hi90)}] & {f(p.mde80_cal, 1)}")
        ar = "/".join(str(int(cal(C, SER[t], 'shift', dgp).ar_order)) for t in ["LP", "TFP", "UTFP"])
        rows.append(f"{lab} ({ar}) & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)


def tab_bridge(D):
    br = D["BR"].set_index("part"); rows = []
    for nm, k in [("Information-processing equipment", "info_processing_equip"), ("Software", "software"),
                  ("R\\&D", "r_and_d"), ("Other equipment", "other_equip"), ("Structures", "struct"),
                  ("Other assets and aggregation residual", "other_assets_and_residual"),
                  ("Hours term, $-\\alpha\\,\\Delta\\ln H$", "hours_term")]:
        r = br.loc[k]
        rows.append(f"{nm} & {f(r.pre_mean)} & {f(r.post_mean)} & {f(r.est, sign=True)} & [{f(r.lo90)}, {f(r.hi90)}] \\\\")
    parts = br.drop(index="total_CD")
    rows.append(f"\\midrule Capital deepening, $\\alpha(\\Delta\\ln K-\\Delta\\ln H)$ & {f(parts.pre_mean.sum())} & "
                f"{f(parts.post_mean.sum())} & {f(br.loc['total_CD', 'est'], sign=True)} & \\\\")
    return "\n".join(rows)


def tab_ind(D):
    CR = D["CR"]; rows = []
    order = ["C1", "C1 + baseline only", "C1 + hours shock only", "C2", "post-period growth, no controls",
             "C2 as post-period growth", "C2 without Manufacturing", "C2 without Retail trade", "C2 without Wholesale trade"]
    lab = {"C1": "vs 2014--19 growth, no controls", "C1 + baseline only": "  + baseline growth only",
           "C1 + hours shock only": "  + hours shock only", "C2": "  + both controls",
           "post-period growth, no controls": "post-period growth, no controls",
           "C2 as post-period growth": "post-period growth + both controls",
           "C2 without Manufacturing": "both controls, without manufacturing",
           "C2 without Retail trade": "both controls, without retail",
           "C2 without Wholesale trade": "both controls, without wholesale"}
    for sp in order:
        cells = []
        for wt in (True, False):
            r = CR[(CR.spec == sp) & (CR.weighted == wt)].iloc[0]
            cells.append(f"{f(r.est, sign=True)} [{f(r.lo90)}, {f(r.hi90)}] & {r.n}")
        rows.append(lab[sp].replace("  ", "\\quad ") + " & " + " & ".join(cells) + " \\\\")
    WB = D["WB3"]
    for sp, nm in [("C1, sector-clustered", "vs 2014--19, sector-clustered"), ("C2, sector-clustered", "both controls, sector-clustered")]:
        cells = []
        for wt in (True, False):
            r = CR[(CR.spec == sp) & (CR.weighted == wt)].iloc[0]
            wb = WB[(WB.spec == sp) & (WB.weighted == wt)].iloc[0]
            extra = f", wild $p$={fp(wb.p_wild_enum)}"
            cells.append(f"{f(r.est, sign=True)} [{f(r.lo90)}, {f(r.hi90)}]{extra} & {r.n}")
        rows.append(nm + " & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)


def tab_explain(D):
    """Section 7 (v5, author specification): original break model vs the full model with all cyclical
    regressors together. Calibrated 90% intervals (fill null); full coefficients in tab_joint."""
    JC, JS = D["JC"], D["JS"]
    S = {s_: JS[(JS.series == s_) & (JS.dgp == "fill")].iloc[0] for s_ in JTAG}

    def brk(s_, model):
        r = JC[(JC.series == s_) & (JC.dgp == "fill") & (JC.term == "post") & (JC.model == model)].iloc[0]
        return f"{f(r.est)} [{f(r.lo90)}, {f(r.hi90)}]"
    rows = ["Break coefficient [calibrated 90\\%] & " + " & ".join(
        f"{brk(s_, 'break_only')} & {brk(s_, 'joint')}" for s_ in JTAG) + " \\\\"]
    rows.append("Adjusted $R^2$ & " + " & ".join(f"{f(S[s_].adjr2_base)} & {f(S[s_].adjr2_joint)}" for s_ in JTAG) + " \\\\")
    rows.append("\\quad outside the pandemic quarters & " + " & ".join(
        f"{f(S[s_].adjr2_np_base)} & {f(S[s_].adjr2_np_joint)}" for s_ in JTAG) + " \\\\")
    rows.append("Joint test of the regressors, calibrated $p$ & " + " & ".join(
        f"-- & {fp(S[s_].p_wald_cal)}" for s_ in JTAG) + " \\\\")
    return "\n".join(rows)


def tab_joint(D):
    """Appendix (v5, post-hoc): cyclical regressors entered together; asymptotic and calibrated 90%."""
    JC, JS = D["JC"], D["JS"]; rows = []
    lab = {"post": "Break dummy (post-2022Q4)", "dU4": "Change in unemployment (4 quarters)",
           "CD": "Capital deepening", "dutil": "Utilization"}

    def cell(s_, term, model="joint"):
        z = JC[(JC.series == s_) & (JC.dgp == "fill") & (JC.term == term) & (JC.model == model)]
        if not len(z):
            return "-- & & "
        r = z.iloc[0]
        return (f"{f(r.est)} & [{f(r.est - 1.6448536 * r.se)}, {f(r.est + 1.6448536 * r.se)}] & "
                f"[{f(r.lo90)}, {f(r.hi90)}]")
    rows.append("\\multicolumn{7}{l}{\\emph{Joint model}} \\\\")
    for t in ["post", "dU4", "CD", "dutil"]:
        rows.append(lab[t] + " & " + cell("bls_lp", t) + " & " + cell("dtfp", t) + " \\\\")
    rows.append("\\midrule")
    rows.append("Break dummy, break-only model & " + cell("bls_lp", "post", "break_only") + " & "
                + cell("dtfp", "post", "break_only") + " \\\\")
    S = {s_: JS[(JS.series == s_) & (JS.dgp == "fill")].iloc[0] for s_ in JTAG}

    def two(fn):
        return " & ".join(f"\\multicolumn{{3}}{{c}}{{{fn(S[s_])}}}" for s_ in JTAG)
    rows.append("Reduction of the break coefficient (share) & "
                + two(lambda z: f"{f(z.db, sign=True)} ({pct(z.db_share)}\\%)") + " \\\\")
    rows.append("Adjusted $R^2$, break-only $\\to$ joint & "
                + two(lambda z: f"{f(z.adjr2_base)} $\\to$ {f(z.adjr2_joint)}") + " \\\\")
    rows.append("\\quad outside the pandemic quarters & "
                + two(lambda z: f"{f(z.adjr2_np_base)} $\\to$ {f(z.adjr2_np_joint)}") + " \\\\")
    rows.append("Joint Wald test of the added regressors & "
                + two(lambda z: f"$W={f(z.wald, 1)}$ ($q={int(z.q)}$)") + " \\\\")
    rows.append("\\quad $p$, asymptotic / calibrated & "
                + two(lambda z: f"{fp(z.p_wald_asy)} / {fp(z.p_wald_cal)}") + " \\\\")
    return "\n".join(rows)


UR_FORM = {"growth": "g", "growth_obs": "go", "loglevel": "l"}


def tab_unit_roots(D):
    UR = D["UR"]; rows = []
    nm = {"bls_lp": "Output per hour", "dtfp": "TFP"}
    for r in UR.itertuples():
        form = {"growth": "growth, interp.", "growth_obs": "growth, observed", "loglevel": "log level"}[r.form]
        samp = "1947Q2--2026Q3" if r.sample == "1947" else "2005Q1--2026Q3"
        rows.append(f"{nm[r.series]} & {form} & {samp} & {f(r.adf_stat)} & {fp(r.adf_p)} & {r.adf_lags} & "
                    f"{f(r.kpss_stat, 3)} & {fpk(r.kpss_p)} \\\\")
    return "\n".join(rows)


def tab_survey_timing(D):
    T = D["ST3"]; rows = []
    for r in T.itertuples():
        rows.append(f"{r.quarter} & {f(r.implied_4q_gain)} & {f(r.bls_4q_growth)} \\\\")
    return "\n".join(rows)


TABLES = {"tab_search": tab_search, "tab_extsearch": tab_extsearch, "tab_breaks": tab_breaks, "tab_timing": tab_timing, "tab_slope": tab_slope, "tab_regimes": tab_regimes,
          "tab_dgp": tab_dgp, "tab_bridge": tab_bridge,
          "tab_ind": tab_ind, "tab_survey_timing": tab_survey_timing,
          "tab_unit_roots": tab_unit_roots, "tab_explain": tab_explain, "tab_joint": tab_joint}


def render(D) -> dict[str, str]:
    V = values(D)
    lines = ["% Generated by analysis/make_macros.py from analysis/output; do not edit by hand.",
             "\\makeatletter",
             "\\newcommand{\\V}[1]{\\ifcsname pv@#1\\endcsname\\csname pv@#1\\endcsname\\else"
             "\\PackageError{numbers}{Undefined number #1}{}\\fi}"]
    for k in sorted(V):
        lines.append(f"\\expandafter\\def\\csname pv@{k}\\endcsname{{{V[k]}}}")
    lines.append("\\makeatother")
    out = {"numbers.tex": "\n".join(lines) + "\n"}
    for nm, fn in TABLES.items():
        out[nm + ".tex"] = "% Generated by analysis/make_macros.py; do not edit by hand.\n" + fn(D) + "\n"
    return out


def main(target: Path = PAPER):
    files = render(load())
    for nm, txt in files.items():
        (target / nm).write_text(txt)
    print(f"wrote {len(files)} files to {target}")


if __name__ == "__main__":
    main()
