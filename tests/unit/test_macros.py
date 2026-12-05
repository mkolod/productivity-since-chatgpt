"""Paper 18: the numbers in the paper are generated from the analysis outputs (make_macros.py)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
ANA = ROOT / "papers/p18_productivity_since_chatgpt/analysis"
PAPER = ROOT / "papers/p18_productivity_since_chatgpt/paper"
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
