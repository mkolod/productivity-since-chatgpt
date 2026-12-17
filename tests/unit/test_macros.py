"""The numbers in the paper are generated from the analysis outputs (make_macros.py)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
ANA = ROOT / "productivity_since_chatgpt/analysis"
PAPER = ROOT / "productivity_since_chatgpt/paper"
sys.path.insert(0, str(ANA))
mm = pytest.importorskip("make_macros")


@pytest.fixture(scope="module")
def files():
    return mm.render(mm.load())


def macros(txt: str) -> dict[str, str]:
    return dict(re.findall(r"\\csname pv@([^\\]+)\\endcsname\{([^}]*)\}", txt))


def test_committed_files_match_outputs(files):
    for name, txt in files.items():
        assert (PAPER / name).read_text() == txt, f"{name} is stale: rerun make_macros.py"


def test_every_number_used_in_paper_is_defined(files):
    V = macros(files["numbers.tex"])
    used = set(re.findall(r"\\V\{([^}]+)\}", (PAPER / "paper.tex").read_text()))
    assert used, "paper uses no generated numbers"
    assert not used - set(V), f"undefined: {sorted(used - set(V))}"
    assert not any(v == "n/a" for k, v in V.items() if k in used)


def test_spot_values_against_outputs(files):
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    C = pd.read_csv(ANA / "output/cal_break_slope.csv")
    r = C[(C.series == "bls_lp") & (C.stat == "shift") & (C.dgp == "fill")].iloc[0]
    assert num(V["shift-LP"]) == pytest.approx(r.est, abs=0.005)
    assert num(V["shift-LP-lo"]) == pytest.approx(r.lo90, abs=0.005)
    r = C[(C.series == "dtfp_util") & (C.stat == "slope") & (C.dgp == "fill")].iloc[0]
    assert num(V["slope-UTFP-hi"]) == pytest.approx(r.hi90, abs=0.005)
    P = pd.read_csv(ANA / "output/cal_power_summary.csv")
    p = P[(P.series == "bls_lp") & (P.stat == "slope") & (P.dgp == "fill")].iloc[0]
    assert num(V["pow-LP-04"]) == pytest.approx(100 * p["power_cal_0.4"], abs=0.5)
    assert num(V["mde-LP"]) == pytest.approx(p.mde80_cal, abs=0.05)
    W = pd.read_csv(ANA / "output/cal_which_normal.csv")
    w = W[(W.series == "bls_lp") & (W.regime == "1947-2004")].iloc[0]
    assert num(V["wn-LP-4704-hi"]) == pytest.approx(w.hi90, abs=0.005)
    K = json.loads((ANA / "output/v2_checks.json").read_text())
    assert num(V["rank-pct"]) == pytest.approx(K["rank_pct_to_2004"], abs=0.5)
    assert num(V["utilshare-tfp"]) == pytest.approx(100 * K["util_share_of_tfp_shift"], abs=0.5)
    R = json.loads((ANA / "output/rps_summary.json").read_text())
    assert num(V["rps-s0526"]) == pytest.approx(R["saved_0526"], abs=0.005)
    assert num(V["rps-cm-ad"]) == pytest.approx(R["occ_computer_adoption"], abs=0.05)


def test_v3_values_against_outputs(files):
    """Draft v3 numbers (post-hoc, second-round reviews) come from prod_v3_checks.py outputs."""
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    L = pd.read_csv(ANA / "output/v3_leverage.csv")
    r = L[(L.series == "dtfp") & (L.stat == "slope_no2023_no22q4") & (L.dgp == "fill")].iloc[0]
    assert num(V["slopeno2223-TFP"]) == pytest.approx(r.est, abs=0.005)
    assert num(V["slopeno2223-TFP-lo"]) == pytest.approx(r.lo90, abs=0.005)
    assert num(V["slopeno2223-TFP-pc"]) == pytest.approx(r.p_cal, abs=0.005)
    # the v2 row is reproduced exactly from the same draws
    C = pd.read_csv(ANA / "output/cal_break_slope.csv")
    for s in ["bls_lp", "dtfp", "dtfp_util"]:
        a = L[(L.series == s) & (L.stat == "slope_no2023") & (L.dgp == "fill")].iloc[0]
        b = C[(C.series == s) & (C.stat == "slope_no2023") & (C.dgp == "fill")].iloc[0]
        assert a.hi90 == pytest.approx(b.hi90, abs=1e-9) and a.p_cal == pytest.approx(b.p_cal, abs=1e-12)
    K3 = json.loads((ANA / "output/v3_checks.json").read_text())
    assert num(V["rps-ratio-0522"]) == pytest.approx(100 * K3["ratio_0826_shift"], abs=0.5)
    assert num(V["rps-ratio-4704"]) == pytest.approx(100 * K3["ratio_0826_gap47"], abs=0.5)
    assert num(V["shiftpow-040"]) == pytest.approx(100 * K3["shiftpow_040"], abs=0.5)
    assert num(V["rps-yrobs26"]) == pytest.approx(K3["obs_1124_0826"], abs=0.005)
    W = pd.read_csv(ANA / "output/cal_which_normal.csv")
    w = W[(W.series == "bls_lp") & (W.regime == "1973-95")].iloc[0]
    assert num(V["wnp-LP-7395"]) == pytest.approx(w.p_cal, abs=0.0005)
    WB = pd.read_csv(ANA / "output/v3_wild_weighted.csv")
    z = WB[(WB.spec == "C2, sector-clustered") & WB.weighted].iloc[0]
    assert num(V["wild3-c2-w"]) == pytest.approx(z.p_wild_enum, abs=0.0005)


def test_ordinals():
    assert [mm.ordinal(x) for x in ["66", "72", "71", "73", "11", "12", "13", "101"]] == \
        ["66th", "72nd", "71st", "73rd", "11th", "12th", "13th", "101st"]
    txt = (PAPER / "paper.tex").read_text()
    assert not re.search(r"\\V\{[^}]+\}(th|st|nd|rd)\b", txt), "hardcoded ordinal suffix after a macro"


def test_no_occupation_table_reproduced():
    """Author decision 2026-12-05: one worked example only, no per-occupation table or figure."""
    txt = (PAPER / "paper.tex").read_text()
    assert "tab_rps_occ" not in txt and "prod_f8_rps_occupations" not in txt


def test_illustrative_example_uses_one_wave(files):
    """v6 (author decision D3): the tracker's own computer & math savings and adoption, same wave; no
    cross-wave product and no conversion to output."""
    txt = (PAPER / "paper.tex").read_text()
    assert "rps-cm-ill" not in txt and "bbd-peruser" not in txt
    assert "most affected" not in txt
    if not (ANA / "output/rps_occupation.csv").exists():
        pytest.skip("RPS tracker file withheld (WITHHELD.json)")
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    RO = pd.read_csv(ANA / "output/rps_occupation.csv").set_index("occupation")
    r = RO.loc["Computer & Math"]
    assert num(V["rps-cm-s2"]) == pytest.approx(r.saved, abs=0.005)
    assert num(V["rps-cm-se"]) == pytest.approx(r.saved_se, abs=0.005)
    assert V["rps-cm-wave"] == r.wave == "08/26"


def test_v6_filter_same_quarter_averages(files):
    """v6 (review A of v5, author decision D4): boosted-HP averages over the break model's quarters."""
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    Q = pd.read_csv(ANA / "output/filters_quarterly.csv")
    q = Q[Q.series == "bls_lp"].set_index("quarter")
    per = pd.PeriodIndex(q.index, freq="Q")
    pre = q.bhp[(per >= pd.Period("2005Q1", "Q")) & (per <= pd.Period("2022Q3", "Q")) & ~q.pandemic.values]
    post = q.bhp[per >= pd.Period("2022Q4", "Q")]
    assert num(V["flt-LP-bdiff"]) == pytest.approx(post.mean() - pre.mean(), abs=0.005)
    txt = (PAPER / "paper.tex").read_text()
    assert "shows the same shift" not in txt and "also shows a rise" in txt


def test_v6_section7_wording():
    """v6 (review A of v5, M2): no historical rank used as a bound on a component; no 'normal pace'."""
    txt = (PAPER / "paper.tex").read_text()
    assert "upper range" not in txt and "normal pace" not in txt and "chips are imported" not in txt


def test_unit_roots_and_no_tracker_series_table(files):
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    U = pd.read_csv(ANA / "output/unit_roots.csv", dtype={"sample": str})
    r = U[(U.series == "bls_lp") & (U["sample"] == "2005") & (U.form == "growth")].iloc[0]
    assert num(V["ur-LP-2005-g-adf"]) == pytest.approx(r.adf_stat, abs=0.005)
    assert V["ur-LP-2005-g-lags"] == str(r.adf_lags)
    txt = (PAPER / "paper.tex").read_text()
    assert "tab_rps_agg" not in txt and "tab_rps_agg.tex" not in files


def test_v4_filters_and_explain_table(files):
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    FS = json.loads((ANA / "output/filters_summary.json").read_text())
    assert num(V["flt-LP-hp"]) == pytest.approx(FS["bls_lp"]["hp_last"], abs=0.005)
    assert num(V["flt-LP-post"]) == pytest.approx(FS["bls_lp"]["mean_post"], abs=0.005)
    txt = (PAPER / "paper.tex").read_text()
    assert "prod_f9a_filters_lp" in txt and "prod_f9b_filters_tfp" in txt and "tab_explain.tex" in txt


def test_v5_two_model_cyclical_tables(files):
    """Author specification (2026-12-05, DECISIONS.md): exactly two models, the break model and the
    full model with all cyclical regressors; no one-at-a-time rows, no dropped regressors."""
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    JC = pd.read_csv(ANA / "output/v5_joint_coefs.csv"); JS = pd.read_csv(ANA / "output/v5_joint_summary.csv")
    assert set(JC.model) == {"break_only", "joint"}
    assert set(JC[(JC.series == "bls_lp") & (JC.model == "joint")].term) == {"post", "dU4", "CD", "dutil"}
    assert set(JC[(JC.series == "dtfp") & (JC.model == "joint")].term) == {"post", "dU4", "dutil"}
    for s, tag in [("bls_lp", "LP"), ("dtfp", "TFP")]:
        r = JC[(JC.series == s) & (JC.model == "joint") & (JC.term == "post") & (JC.dgp == "fill")].iloc[0]
        assert num(V[f"J-{tag}-brk"]) == pytest.approx(r.est, abs=0.005)
        assert num(V[f"J-{tag}-brk-clo"]) == pytest.approx(r.lo90, abs=0.005)
        z = JS[(JS.series == s) & (JS.dgp == "fill")].iloc[0]
        assert num(V[f"J-{tag}-wpc"]) == pytest.approx(z.p_wald_cal, abs=0.0005)
        assert num(V[f"J-{tag}-r2j"]) == pytest.approx(z.adjr2_joint, abs=0.005)
        # the reduction of the break coefficient equals the sum of the regressor contributions
        parts = sum(z[c] for c in z.index if c.startswith("contrib_") and not c.startswith("contrib_share")
                    and not pd.isna(z[c]))
        assert parts == pytest.approx(z.db, abs=1e-9)
        # break-only row reproduces Table 7's original model (prod_analysis block E)
        E = pd.read_csv(ANA / "output/E_exogenous_regressors.csv")
        e = E[(E.series == s) & (E.spec == "base") & (E.hac == "hac4")].iloc[0]
        b = JC[(JC.series == s) & (JC.model == "break_only") & (JC.dgp == "fill")].iloc[0]
        assert b.est == pytest.approx(e.b_est, abs=1e-10) and b.se == pytest.approx(e.b_se, abs=1e-10)
    txt = (PAPER / "paper.tex").read_text()
    assert "tab_joint.tex" in txt and "tab_explain.tex" in txt
    assert "E-LP-du" not in txt and "J1-" not in txt  # no one-at-a-time numbers
    assert "+ change in unemployment" not in files["tab_explain.tex"]


def test_v86_search_values_against_outputs(files):
    """v8.6: the extended break-date search (prod_v86_search.py); S2 is primary by the pre-set rule."""
    V = macros(files["numbers.tex"])
    num = lambda s: float(s.replace("−", "-").lstrip("+"))
    assert json.loads((ANA / "output/v86_sim_rule.json").read_text())["primary"] == "S2"
    S = pd.read_csv(ANA / "output/v86_search.csv")
    for tag, k in [("LP", "bls_lp"), ("TFP", "dtfp"), ("UTFP", "dtfp_util")]:
        a = S[(S.series == k) & (S.stat == "S2") & (S.null == "fill")].iloc[0]
        assert V[f"ext-{tag}-date"] == a.date
        assert num(V[f"ext-{tag}-p"]) == pytest.approx(a.p_family, abs=0.005)
        assert num(V[f"ext-{tag}-lo"]) == pytest.approx(a.sim_lo90, abs=0.005)
    # the search and the fixed-date design give the same shift for output per hour
    C = pd.read_csv(ANA / "output/cal_break_slope.csv")
    c = C[(C.series == "bls_lp") & (C.stat == "shift") & (C.dgp == "fill")].iloc[0]
    a = S[(S.series == "bls_lp") & (S.stat == "S2") & (S.null == "fill")].iloc[0]
    assert a.est == pytest.approx(c.est, abs=1e-10) and a.se == pytest.approx(c.se, abs=1e-10)


def test_v86_no_event_set_date():
    """The break date is never described as set by an event or as pre-set (author, 2026-12-17)."""
    for f in (PAPER / "paper.tex", PAPER.parent / "submissions/ssrn/paper_ssrn.tex"):
        txt = " ".join(f.read_text().split())
        for bad in ("set by ChatGPT", "pre-set date", "launch quarter", "after a date set in advance"):
            assert bad not in txt, f"{f.name}: {bad}"
