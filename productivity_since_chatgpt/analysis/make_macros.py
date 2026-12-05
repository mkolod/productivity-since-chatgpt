"""Paper 18 numbers: every number quoted in paper/paper.tex comes from analysis/output via this file.

Writes
  paper/numbers.tex   \\V{key} values (an undefined key stops the LaTeX build)
  paper/tab_*.tex     tables built from the same outputs
Run (no compute): cd papers/p18_productivity_since_chatgpt/analysis && python make_macros.py
Test: tests/unit/test_p18_macros.py regenerates both and checks them against the outputs.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
PAPER = HERE.parent / "paper"
MINUS = "−"
SER = {"LP": "bls_lp", "TFP": "dtfp", "UTFP": "dtfp_util", "FLP": "fernald_dLP", "CD": "CD", "LC": "LC",
       "UTIL": "dutil"}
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


def pct(x, d=0):
    return f"{100 * x:.{d}f}"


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
        RA=pd.read_csv(OUT / "rps_aggregate.csv"), RO=pd.read_csv(OUT / "rps_occupation.csv"),
        RS=json.load(open(OUT / "rps_summary.json")), FC=pd.read_csv(OUT / "F_forecasts_v2.csv"),
        BT=pd.read_csv(OUT / "D2_btos_ai_use.csv"), META=json.load(open(OUT / "meta.json")),
        B1=pd.read_csv(OUT / "B1_slope_break.csv"), PW1=pd.read_csv(OUT / "power_simulation.csv"))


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
        V[f"br-{k}-hi"] = f(br.loc[nm, "hi90"])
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
    RO = D["RO"].set_index("occupation")
    for k, nm in [("cm", "Computer & Math"), ("mgmt", "Management"), ("office", "Office & Admin"),
                  ("prod", "Production"), ("food", "Food Prep & Serving"), ("bg", "Building & Grounds")]:
        V[f"rps-{k}-ad"] = f(RO.loc[nm, "adoption"], 1); V[f"rps-{k}-s"] = f(RO.loc[nm, "saved"], 1)
        V[f"rps-{k}-pu"] = f(RO.loc[nm, "saved_per_user"], 1)
    V["rps-ad-min"] = f(RO.adoption.min(), 0); V["rps-ad-max"] = f(RO.adoption.max(), 0)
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
    return V


# ------------------------------------------------------------------ tables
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
        rows.append(f"{nm} & {f(r.est, sign=True)} & [{f(r.est - 1.6448536 * r.se)}, {f(r.est + 1.6448536 * r.se)}] & "
                    f"[{f(r.lo90)}, {f(r.hi90)}] & {fp(r.p_cal)} & {f(n23.est, sign=True)} [{f(n23.lo90)}, {f(n23.hi90)}] & "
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
            cells.append(f"{f(w.est, sign=True)} [{f(w.lo90)}, {f(w.hi90)}] ({fp(w.q_bh_cal)})")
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
    rows.append(f"\\midrule Capital deepening, $\\alpha(\\Delta\\ln K-\\Delta\\ln H)$ & & & {f(br.loc['total_CD', 'est'], sign=True)} & \\\\")
    return "\n".join(rows)


def tab_rps_agg(D):
    RA = D["RA"].set_index("wave"); rows = []
    for w in ["08/24", "11/24", "05/25", "11/25", "05/26", "08/26"]:
        r = RA.loc[w]
        sv = "--" if pd.isna(r.saved) else f"{f(r.saved)} ({f(r.saved_se)})"
        hs = "--" if pd.isna(r.hours_share) else f(r.hours_share, 1)
        lv = "--" if pd.isna(r.implied_level_gain) else f(r.implied_level_gain, 1)
        rows.append(f"{r.date} & {f(r.work_lastweek, 1)} & {f(r.work_any, 1)} & {hs} & {sv} & {lv} \\\\")
    return "\n".join(rows)


def tab_rps_occ(D):
    RO = D["RO"]; R = D["RS"]; rows = []
    for _, r in RO.iterrows():
        rows.append(f"{r.occupation.replace('&', chr(92) + '&')} & {f(r.adoption, 1)} & {f(r.saved_per_user, 1)} & "
                    f"{f(r.saved)} ({f(r.saved_se)}) \\\\")
    rows.append(f"\\midrule All workers & {f(R['all_adoption'], 1)} & {f(R['all_per_user'], 1)} & "
                f"{f(R['all_saved'])} ({f(R['saved_0826_se'])}) \\\\")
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
    for sp, nm in [("C1, sector-clustered", "vs 2014--19, sector-clustered"), ("C2, sector-clustered", "both controls, sector-clustered")]:
        cells = []
        for wt in (True, False):
            r = CR[(CR.spec == sp) & (CR.weighted == wt)].iloc[0]
            extra = "" if wt else f", wild $p$={fp(r.p_wild_cluster)}"
            cells.append(f"{f(r.est, sign=True)} [{f(r.lo90)}, {f(r.hi90)}]{extra} & {r.n}")
        rows.append(nm + " & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)


TABLES = {"tab_breaks": tab_breaks, "tab_timing": tab_timing, "tab_slope": tab_slope, "tab_regimes": tab_regimes,
          "tab_dgp": tab_dgp, "tab_bridge": tab_bridge, "tab_rps_agg": tab_rps_agg, "tab_rps_occ": tab_rps_occ,
          "tab_ind": tab_ind}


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
