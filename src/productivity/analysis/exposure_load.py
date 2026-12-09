"""Exposure loaders, from an earlier preregistered study (sections 3-5), written
before the freeze (section 0.1).

Two kinds of reads:
- STRUCTURE (allowed before the tag, used by the layout check and the dry run on the real
  layout): exposure and staffing (treatment), cell keys, codes, status flags, sample-person counts.
  Value columns of the QWI and J2J files are never read in this mode (pyarrow include_columns).
- OUTCOMES (`real=True`): hires, employment, earnings and employment status. Refused unless the
  tag exposure-config-v1 exists (`require_frozen`). Before the tag, `synthetic=True` returns the same
  frames with every outcome column replaced by draws from `synthetic_*` (the shape check, section
  13 check 7), so the pipeline runs on the real shapes, codes and missingness without any real
  outcome.

Derived caches go to data/interim/exposure/ (gitignored); the raw files are never edited.
"""
from __future__ import annotations

import subprocess
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from productivity.utils import io

CONFIG = "config/exposure.yaml"
TAG = "exposure-config-v1"
INTERIM = io.ROOT / "data" / "interim" / "exposure"
DERIVED = io.ROOT / "data" / "interim" / "derived"

QWI_KEYS = ["geography", "industry", "sex", "agegrp", "year", "quarter"]
QWI_VALUES = ["HirN", "HirA", "HirNS", "Emp", "EmpS"]
J2J_VALUES = ["J2JHire"]
ACS_OUTCOMES = ["ESR", "WAGP", "WKHP", "WKW", "WKWN"]      # replaced in synthetic mode
ACS_COLS = ["SERIALNO", "ST", "ADJINC", "PWGTP", "AGEP", "COW", "RELP", "RELSHIPP", "SCH", "SCHL",
            "SEX", "WAGP", "WKHP", "WKW", "WKWN", "ESR", "HISP", "RAC1P", "NATIVITY", "OCCP", "INDP",
            "NAICSP"]
ACS_RENAMED = {"STATE": "ST"}          # name in later files -> name used here (layout check)
CPS_OUTCOMES = ["EMPSTAT", "LABFORCE"]
REGION = {  # Census regions by state postal code (S4)
    "northeast": ["ct", "me", "ma", "nh", "ri", "vt", "nj", "ny", "pa"],
    "midwest": ["il", "in", "mi", "oh", "wi", "ia", "ks", "mn", "mo", "ne", "nd", "sd"],
    "south": ["de", "dc", "fl", "ga", "md", "nc", "sc", "va", "wv", "al", "ky", "ms", "tn", "ar",
              "la", "ok", "tx"],
    "west": ["az", "co", "id", "mt", "nv", "nm", "ut", "wy", "ak", "ca", "hi", "or", "wa"]}
FIPS = {"ak": 2, "al": 1, "ar": 5, "az": 4, "ca": 6, "co": 8, "ct": 9, "dc": 11, "de": 10,
        "fl": 12, "ga": 13, "hi": 15, "ia": 19, "id": 16, "il": 17, "in": 18, "ks": 20, "ky": 21,
        "la": 22, "ma": 25, "md": 24, "me": 23, "mi": 26, "mn": 27, "mo": 29, "ms": 28, "mt": 30,
        "nc": 37, "nd": 38, "ne": 31, "nh": 33, "nj": 34, "nm": 35, "nv": 32, "ny": 36, "oh": 39,
        "ok": 40, "or": 41, "pa": 42, "ri": 44, "sc": 45, "sd": 46, "tn": 47, "tx": 48, "ut": 49,
        "va": 51, "vt": 50, "wa": 53, "wi": 55, "wv": 54, "wy": 56}


# ============================================================================ config, freeze


def cfg() -> dict:
    return yaml.safe_load((io.ROOT / CONFIG).read_text())


def frozen() -> bool:
    r = subprocess.run(["git", "tag", "--list", TAG], cwd=io.ROOT, capture_output=True,
                       text=True, check=True)
    return TAG in r.stdout.split()


def require_frozen(what: str) -> None:
    if not frozen():
        raise PermissionError(f"{what}: real outcomes are read only after the {TAG} tag "
                              "(preregistration section 0.1)")


def qparse(s: str) -> int:
    """'2015Q1' -> 4 * 2015 + 0 (earlier-study code (not shipped) convention)."""
    return 4 * int(s[:4]) + int(s[-1]) - 1


def qrange(a: str, b: str) -> list[int]:
    return list(range(qparse(a), qparse(b) + 1))


def raw(source: str) -> Path:
    return io.latest_pull(source)


# ============================================================================ exposure (treatment)


def _std(v: pd.Series, w: pd.Series) -> pd.Series:
    ok = v.notna() & w.notna() & (w > 0)
    mu = np.average(v[ok], weights=w[ok])
    sd = np.sqrt(np.average((v[ok] - mu) ** 2, weights=w[ok]))
    return (v - mu) / sd


@lru_cache(maxsize=1)
def _soc_maps() -> tuple[pd.DataFrame, pd.DataFrame]:
    m2018 = pd.read_parquet(DERIVED / "census2018_soc_patterns.parquet").merge(
        pd.read_parquet(DERIVED / "census2018_to_occ2010.parquet"), left_on="census",
        right_on="census2018")
    m2010 = pd.read_parquet(DERIVED / "census2010_soc_patterns.parquet").merge(
        pd.read_parquet(DERIVED / "census2010_to_occ2010.parquet"), left_on="census",
        right_on="census2010")
    return m2018[["census", "soc", "occ2010"]], m2010[["census", "soc", "occ2010"]]


def soc_to_occ2010(socs) -> pd.DataFrame:
    """Detailed SOC code -> OCC2010 through an earlier study's Census 2018 patterns, then the 2010 patterns
    (the OEWS May 2019 hybrid SOC mixes both). Codes matching neither come back with route
    'none' (handled by the broad-group fallback in `oews_staffing`)."""
    from productivity.build.crosswalks import match_soc
    m2018, m2010 = _soc_maps()
    socs = pd.Series(pd.unique(pd.Series(list(socs)).dropna()))
    m18 = match_soc(socs, m2018[["census", "soc"]]).merge(m2018[["census", "occ2010"]]
                                                        .drop_duplicates(), on="census")
    m18["route"] = "census2018"
    rest = socs[~socs.isin(m18.soc)]
    m10 = match_soc(rest, m2010[["census", "soc"]]).merge(m2010[["census", "occ2010"]]
                                                       .drop_duplicates("census"), on="census")
    m10["route"] = "census2010"
    out = pd.concat([m18, m10])[["soc", "occ2010", "route"]]
    none = socs[~socs.isin(out.soc)]
    return pd.concat([out, pd.DataFrame({"soc": none, "occ2010": np.nan, "route": "none"})],
                     ignore_index=True)


@lru_cache(maxsize=1)
def occ_major() -> pd.Series:
    """OCC2010 -> SOC major group (first two digits of its Census 2018 SOC patterns; the 2010
    patterns where 2018 has none); 22 groups (section 6.1, AKM shocks; M1 reporting)."""
    m2018, m2010 = _soc_maps()
    a = pd.concat([m2018, m2010])
    a = a[a.soc.str.match(r"^\d\d-")]
    return a.assign(major=a.soc.str[:2]).groupby("occ2010").major.agg(
        lambda s: s.value_counts().index[0])


def exposure_occ(c: dict) -> pd.DataFrame:
    """Section 1.3 and 5: one row per OCC2010 with the primary exposure e (Eloundou human beta,
    standardised to mean 0, sd 1 with OEWS May 2021 weights), every alternative and placebo measure
    standardised the same way, the weight w, the major group and Dingel-Neiman teleworkability
    (robustness 10, standardised the same way)."""
    ex = pd.read_parquet(DERIVED / "exposure_occ2010.parquet")
    x = c["exposure"]
    w = ex[x["weight"]]
    out = pd.DataFrame({"occ2010": ex.occ2010, "w": w, "e": _std(ex[x["primary"]], w)})
    for k, col in {**x["alternatives"], **x["placebos"]}.items():
        out[f"e_{k}"] = _std(ex[col], w)
    out = out[out.e.notna()].reset_index(drop=True)
    out["major"] = out.occ2010.map(occ_major())
    out["telework"] = teleworkability_occ().reindex(out.occ2010).to_numpy()
    out["telework"] = _std(out.telework, out.w)
    return out


def teleworkability_occ() -> pd.Series:
    """Dingel-Neiman teleworkable share by O*NET-SOC (pinned commit) -> SOC (first 7 characters,
    mean over O*NET codes) -> OCC2010 (mean over the SOC codes mapped to it)."""
    d = pd.read_csv(raw("dingel_neiman") / "occupations_workathome.csv")
    d["soc"] = d.onetsoccode.str[:7]
    s = d.groupby("soc").teleworkable.mean()
    m = soc_to_occ2010(s.index)
    m = m[m.occ2010.notna()]
    return s.reindex(m.soc).set_axis(m.occ2010.astype(int)).groupby(level=0).mean()


# ============================================================================ NAICS bridge, staffing


def _naics_pairs() -> pd.DataFrame:
    x = pd.read_excel(raw("naics_concordance") / "2017_to_2022_NAICS.xlsx", header=None, dtype=str)
    x = x.iloc[:, [0, 2]].set_axis(["n17", "n22"], axis=1).dropna()
    x = x[x.n17.str.fullmatch(r"\d{6}") & x.n22.str.fullmatch(r"\d{6}")]
    return pd.DataFrame({"a": "17:" + x.n17.str[:4], "b": "22:" + x.n22.str[:4]}).drop_duplicates()


@lru_cache(maxsize=1)
def naics_units() -> dict[str, str]:
    """[D4] Connected components of the 2017<->2022 4-digit graph (6-digit concordance projected
    to 4 digits). Returns {'17:xxxx' or '22:xxxx': unit label}; the label joins the component's
    2022 codes with '_' (a code unchanged between vintages is its own unit)."""
    pairs = _naics_pairs()
    parent: dict[str, str] = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in pairs.itertuples(index=False):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    comp: dict[str, list[str]] = {}
    for n in list(parent):
        comp.setdefault(find(n), []).append(n)
    out = {}
    for members in comp.values():
        lab = "_".join(sorted(m[3:] for m in members if m.startswith("22:")))
        for m in members:
            out[m] = lab
    return out


def unit_of(code4: str, vintage: str) -> str | None:
    return naics_units().get(f"{vintage}:{code4}")


def oews_staffing(c: dict, ex: pd.DataFrame) -> dict:
    """Section 3.2 [Q6]: May 2019 OEWS staffing shares s_io over OCC2010 by bridged industry unit
    and E_i = sum_o s_io e_o (same units as e; not re-standardised). Detailed SOC rows with a
    published employment count; hybrid codes without a Census match take the OEWS-2021-weighted
    mean e of their SOC broad group [D5] (`route` 'broad'). Industries enter their bridged unit
    with weight = their total employment (00-0000). Returns units (sorted labels), shares (units x
    occupations of `ex`), E, unit employment and a coverage table (structure only)."""
    z = zipfile.ZipFile(raw("oews_2019_ind") / "oesm19in4.zip")
    o = pd.read_excel(z.open("oesm19in4/nat4d_M2019_dl.xlsx"), dtype=str)
    o["emp"] = pd.to_numeric(o.tot_emp, errors="coerce")
    tot = o[o.o_group == "total"].groupby("naics").emp.sum()
    d = o[o.o_group == "detailed"].copy()
    m = soc_to_occ2010(d.occ_code)
    d = d.merge(m, left_on="occ_code", right_on="soc", how="left")
    occ_ix = pd.Series(np.arange(len(ex)), index=ex.occ2010.to_numpy())
    # broad-group fallback for hybrid codes: the OCC2010 targets of the 2018 Census codes of the
    # broad group (first 6 characters), weights OEWS May 2021
    m2018, _ = _soc_maps()
    m2018 = unused.assign(broad=m2018.soc.str[:6])
    d["broad"] = d.occ_code.str[:6]
    none = d.route.isin(["none"]) | d.route.isna()
    d.loc[none & d.broad.isin(m2018.broad), "route"] = "broad"
    titles = o[o.o_group == "total"].set_index("naics").naics_title
    members = oews_members(titles)
    units = sorted({u for ms in members.values() for u in (unit_of(m, "17") for m in ms)
                    if u is not None})
    u_ix = pd.Series(np.arange(len(units)), index=units)
    S = np.zeros((len(units), len(ex)))
    emp_u = np.zeros(len(units))
    cov = []
    e_by_broad = {}
    for b, g in unused.groupby("broad"):
        occs = [o_ for o_ in g.occ2010.unique() if o_ in occ_ix.index]
        if occs:
            e_by_broad[b] = occs
    wocc = ex.set_index("occ2010").w
    for naics, g in d.groupby("naics"):
        ms = members.get(naics, [])
        us = [unit_of(m, "17") for m in ms]
        T = tot.get(naics, np.nan)
        ok = g.emp.notna()
        mapped = ok & g.occ2010.isin(occ_ix.index)
        brd = ok & (g.route == "broad") & ~mapped
        cov.append({"naics": naics, "members": ",".join(ms), "units": ",".join(sorted(
            {u for u in us if u})), "total": T, "detailed_published": g.emp[ok].sum(),
            "mapped": g.emp[mapped].sum(), "broad": g.emp[brd].sum(), "n_detailed": len(g),
            "n_suppressed": int((~ok).sum())})
        if not ms or not np.isfinite(T) or not any(us):
            continue
        row = np.zeros(len(ex))
        for r in g[mapped].itertuples():
            row[occ_ix[r.occ2010]] += r.emp
        for r in g[brd].itertuples():
            occs = e_by_broad[r.broad]
            ww = wocc.reindex(occs).fillna(0).to_numpy()
            ww = ww / ww.sum() if ww.sum() > 0 else np.full(len(occs), 1 / len(occs))
            row[occ_ix.reindex(occs).to_numpy()] += r.emp * ww
        if row.sum() <= 0:
            continue
        for u in us:            # the aggregate's employment split equally over its members
            if u is None:
                continue
            S[u_ix[u]] += T / len(ms) * row / row.sum()
            emp_u[u_ix[u]] += T / len(ms)
    keep = emp_u > 0
    S = S[keep] / emp_u[keep, None]
    units = [u for u, k in zip(units, keep, strict=True) if k]
    E = S @ ex.e.to_numpy()
    alt = {k: S @ ex[k].fillna(0).to_numpy() for k in ex.columns if k.startswith("e_")}
    tel = S @ ex.telework.fillna(0).to_numpy()
    return {"units": units, "shares": S, "E": E, "emp": emp_u[keep], "alt": alt,
            "telework": tel, "coverage": pd.DataFrame(cov)}


# ============================================================================ QWI and J2J


def oews_members(titles: pd.Series) -> dict[str, list[str]]:
    """OEWS May 2019 4-digit industry codes -> NAICS 2017 4-digit members: 'xxxx00' is xxxx;
    an 'A' code lists its members in its title ('(3251, 3252, 3253, and 3259 only)'); 'xxx000' is
    every 2017 4-digit code of 3-digit xxx that no other OEWS row covers."""
    import re
    n17 = sorted({k[3:] for k in naics_units() if k.startswith("17:")})
    out: dict[str, list[str]] = {}
    for code, title in titles.items():
        if "A" in code:
            out[code] = re.findall(r"\b(\d{4})\b", str(title).split("(")[-1])
        elif code.endswith("00") and not code.endswith("000"):
            out[code] = [code[:4]]
    covered = {m for ms in out.values() for m in ms}
    for code in titles.index:
        if code.endswith("000"):
            out[code] = [m for m in n17 if m.startswith(code[:3]) and m not in covered]
    return out


def _read_lehd(path: Path, cols: list[str], c: dict) -> pd.DataFrame:
    import pyarrow as pa
    import pyarrow.csv as pc
    types = {k: pa.string() for k in ("geography", "industry", "ind_level", "ownercode",
                                      "agegrp")}
    t = pc.read_csv(path, convert_options=pc.ConvertOptions(include_columns=cols,
                                                            column_types=types))
    return t.to_pandas()


def qwi_frame(c: dict, kind: str = "f", values: list[str] | None = None, real: bool = False,
              synthetic: bool = False, sexes=(0,), ages=None, year_from: int = 2005,
              cache: bool = True) -> pd.DataFrame:
    """QWI rows (state x NAICS 4-digit x sex x age group x quarter, the pinned release; kind 'f',
    'fa' firm age, 'fs' firm size), status flags of `values` always; the values themselves only
    with real=True (after the tag) or synthetic=True (draws, shape check). Structure-only frames
    are cached in data/interim/exposure/."""
    values = values or QWI_VALUES
    if real:
        require_frozen("qwi_frame")
    ages = ages or sorted({a for v in c["bands"]["qwi"].values() for a in v})
    src = "qwi" if kind == "f" else "qwi_firm"
    extra = {"f": [], "fa": ["firmage"], "fs": ["firmsize"]}[kind]
    tag = f"qwi_{kind}_{'-'.join(map(str, sexes))}_{year_from}"
    cp = INTERIM / f"{tag}_struct.parquet"
    flags = ["s" + v for v in values]
    if cache and cp.exists() and not real:
        d = pd.read_parquet(cp)
    else:
        parts = []
        for st in c["states"]:
            f = raw(src) / f"qwi_{st}_sa_{kind}_gs_n4_op_u.csv.gz"
            cols = QWI_KEYS + ["ind_level", "ownercode"] + extra + flags + (values if real else [])
            x = _read_lehd(f, cols, c)
            x = x[(x.ind_level == c["qwi"]["ind_level"]) & (x.ownercode == c["qwi"]["ownercode"])
                  & x.sex.isin(sexes) & x.agegrp.isin(ages) & (x.year >= year_from)]
            if extra:
                x = x[x[extra[0]].astype(str) != "0"]
            x["state"] = st
            parts.append(x.drop(columns=["ind_level", "ownercode"]))
        d = pd.concat(parts, ignore_index=True)
        if cache and not real:
            INTERIM.mkdir(parents=True, exist_ok=True)
            d.to_parquet(cp)
    if synthetic:
        d = synthetic_counts(d, values)
    return d


def j2j_frame(c: dict, real: bool = False, synthetic: bool = False,
              year_from: int = 2005) -> pd.DataFrame:
    """J2J state x NAICS sector x age group x quarter (S2), J2JHire flags; values as qwi_frame."""
    if real:
        require_frozen("j2j_frame")
    v = c["j2j"]["outcome"]
    ages = sorted({a for b in c["bands"]["j2j"].values() for a in b})
    parts = []
    for st in c["states"]:
        f = raw("j2j") / f"j2j_{st}_sa_f_gs_ns_oslp_u.csv.gz"
        cols = QWI_KEYS + ["ind_level", "ownercode", "s" + v] + ([v] if real else [])
        x = _read_lehd(f, cols, c)
        x = x[(x.ind_level == c["j2j"]["ind_level"]) & (x.sex == 0) & x.agegrp.isin(ages)
              & (x.year >= year_from)]
        x["state"] = st
        parts.append(x.drop(columns=["ind_level"]))
    d = pd.concat(parts, ignore_index=True)
    if synthetic:
        d = synthetic_counts(d, [v])
    return d


def synthetic_counts(d: pd.DataFrame, values: list[str], seed: int = 7) -> pd.DataFrame:
    """Shape check only: every value column replaced by NB draws around a lognormal cell size
    (no real value is read); the published flag pattern is kept, so suppressed cells stay missing."""
    rng = np.random.default_rng(seed)
    d = d.copy()
    cell = pd.factorize(d.state.astype(str) + d.industry.astype(str))[0]
    size = np.exp(rng.normal(3.0, 1.3, cell.max() + 1))[cell]
    for v in values:
        d[v] = rng.poisson(size * np.exp(rng.normal(0, 0.2, len(d)))).astype(float)
    return d


def sector_exposure(c: dict, st: dict) -> pd.Series:
    """J2J sector exposure: the OEWS-employment-weighted mean E_i of the 4-digit units whose
    2-digit prefix is in the sector (QWI sector codes: 31-33, 44-45, 48-49 combined)."""
    sec_of = {"31": "31-33", "32": "31-33", "33": "31-33", "44": "44-45", "45": "44-45",
              "48": "48-49", "49": "48-49"}
    lab = [sec_of.get(u[:2], u[:2]) for u in st["units"]]
    s = pd.DataFrame({"sector": lab, "E": st["E"], "w": st["emp"]})
    return s.groupby("sector").apply(lambda g: np.average(g.E, weights=g.w), include_groups=False)


def panel_cells(c: dict, frame: pd.DataFrame, value: str, unit_of_code, E_unit: pd.Series,
                bands: dict, junior: str, senior: str, quarters: list[int],
                post_from: str = "2023Q1", flag: bool = True) -> pd.DataFrame:
    """State x unit x {junior, senior} x quarter cells for a PPML triple difference (sections 6.1,
    S2): the band value is the sum of its age groups (missing if any is missing or flagged,
    samples.qwi_cells); industries of one bridged unit are summed (missing if any component is
    missing). Columns as earlier-study code (not shipped): state, unit, age (1 junior, 0 senior), t, q,
    year, post, E, x, jpost, fe_siaq, fe_sat, fe_sit, y. `value` may be absent (structure only;
    y is then NaN where the flag says missing and 1.0 elsewhere)."""
    from productivity.build import samples as ps
    d = frame.copy()
    d["t"] = 4 * d.year + d.quarter - 1
    d = d[d.t.isin(quarters)]
    band = {a: k for k, v in bands.items() if k in (junior, senior) for a in v}
    d = d[d.agegrp.isin(band)]
    d["band"] = d.agegrp.map(band)
    d["unit"] = d.industry.map(unit_of_code)
    d = d[d.unit.notna() & d.unit.isin(E_unit.index)]
    if value not in d.columns:
        d[value] = 1.0
    bad = d[value].isna()
    if flag and ("s" + value) in d.columns:
        bad |= d["s" + value].isin(c["qwi"]["missing_flags"])
    d["_v"] = d[value].where(~bad)
    d["_nan"] = d._v.isna()
    nages = pd.Series({k: len(v) for k, v in bands.items()})
    # band sum over age groups of one industry: missing if any age group is missing or absent
    g = d.groupby(["state", "unit", "band", "t", "industry"], observed=True)
    ind = pd.DataFrame({"v": g._v.sum(min_count=1), "nan": g._nan.sum(), "n": g.size()})
    ind = ind.reset_index()
    ind.loc[(ind.nan > 0) | (ind.n < ind.band.map(nages)), "v"] = np.nan
    ind["nan"] = ind.v.isna()
    # unit sum over industries of one bridged unit: missing if any industry is missing
    gu = ind.groupby(["state", "unit", "band", "t"], observed=True)
    out = pd.DataFrame({"y": gu.v.sum(min_count=1), "nan": gu.nan.sum()}).reset_index()
    out.loc[out.nan > 0, "y"] = np.nan
    out = out.drop(columns="nan")
    # balanced key grid: every state x unit x band x quarter (absent rows are missing cells)
    states = sorted(out.state.unique())
    units = sorted(out.unit.unique())
    full = pd.MultiIndex.from_product([states, units, [junior, senior], quarters],
                                      names=["state", "unit", "band", "t"])
    out = out.set_index(["state", "unit", "band", "t"]).reindex(full).reset_index()
    s_ix = {s: i for i, s in enumerate(states)}
    u_ix = {u: i for i, u in enumerate(units)}
    T = np.array(quarters)
    s = out.state.map(s_ix).to_numpy()
    u = out.unit.map(u_ix).to_numpy()
    a = (out.band == junior).astype(int).to_numpy()
    tix = np.searchsorted(T, out.t.to_numpy())
    nt, n_u = len(T), len(units)
    cells = pd.DataFrame({"state": s, "unit": u, "age": a, "t": out.t.to_numpy(),
                          "q": out.t.to_numpy() % 4, "year": out.t.to_numpy() // 4,
                          "post": (out.t.to_numpy() >= qparse(post_from)).astype(np.int8)})
    cells["E"] = E_unit.reindex(units).to_numpy()[u]
    cells["x"] = cells.E * cells.post * cells.age
    cells["jpost"] = (cells.post * cells.age).astype(float)
    cells["fe_siaq"] = ((s * n_u + u) * 2 + a) * 4 + cells.q.to_numpy()
    cells["fe_sat"] = (s * 2 + a) * nt + tix
    cells["fe_sit"] = (s * n_u + u) * nt + tix
    cells["y"] = out.y.to_numpy()
    cells.attrs.update({"states": states, "units": units, "quarters": list(quarters)})
    return cells


# ============================================================================ ACS


def _acs_member(z: zipfile.ZipFile) -> list[str]:
    return sorted(n for n in z.namelist() if n.lower().endswith(".csv"))


def acs_extract(c: dict, year: int, force: bool = False) -> Path:
    """Persons aged 22-64 (all bands and placebos of section 1.4) from the year's PUMS person
    file, with the columns of ACS_COLS and the 80 replicate weights (float32), cached as
    data/interim/exposure/acs/persons_<year>.parquet. Nothing is tabulated here."""
    import pyarrow as pa
    import pyarrow.csv as pc
    import pyarrow.compute as pcp
    import pyarrow.parquet as pq
    out = INTERIM / "acs" / f"persons_{year}.parquet"
    if out.exists() and not force:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(raw("acs_pums") / f"csv_pus_{year}.zip")
    tabs = []
    for name in _acs_member(z):
        with z.open(name) as fh:
            head = fh.readline().decode().strip().split(",")
        upper = {h.upper(): h for h in head}
        for new, old in ACS_RENAMED.items():      # 2023 on: the state code is STATE, not ST
            if new in upper and old not in upper:
                upper[old] = upper[new]
        want = [upper[k] for k in ACS_COLS if k in upper]
        reps = [upper[f"PWGTP{r}"] for r in range(1, c["acs"]["replicates"] + 1)]
        types = {upper[k]: pa.string() for k in ("SERIALNO", "OCCP", "INDP", "NAICSP")
                 if k in upper}
        with z.open(name) as fh:
            t = pc.read_csv(fh, convert_options=pc.ConvertOptions(include_columns=want + reps,
                                                                  column_types=types),
                            read_options=pc.ReadOptions(block_size=1 << 26))
        t = t.rename_columns([ACS_RENAMED.get(n.upper(), n.upper()) for n in t.column_names])
        age = t["AGEP"]
        t = t.filter(pcp.and_(pcp.greater_equal(age, 22), pcp.less_equal(age, 64)))
        cols = {}
        for n in t.column_names:
            col = t[n]
            if n.startswith("PWGTP") and n != "PWGTP":
                col = col.cast(pa.float32())
            cols[n] = col
        tabs.append(pa.table(cols))
    tab = pa.concat_tables(tabs, promote_options="default")
    pq.write_table(tab, out)
    return out


def _occ_vintage(year: int) -> str:
    return "census2018" if year >= 2018 else ("census2012" if year >= 2012 else "census2010")


@lru_cache(maxsize=1)
def _occ_maps() -> dict:
    x10 = pd.read_parquet(DERIVED / "census2010_to_occ2010.parquet")
    x18 = pd.read_parquet(DERIVED / "census2018_to_occ2010.parquet")
    m10 = dict(zip(x10.census2010, x10.occ2010, strict=True))
    m12 = {**m10, **{k: v for k, v in zip(x10.census2012, x10.occ2010, strict=True)
                     if k is not None}}
    m18 = dict(zip(x18.census2018, x18.occ2010, strict=True))
    return {"census2010": m10, "census2012": m12, "census2018": m18}


def occp_code(s: pd.Series) -> pd.Series:
    """PUMS OCCP as a 4-character code ('0010'); blanks (not in universe) stay missing."""
    s = s.astype("string").str.strip()
    s = s.where(s.str.len() > 0)
    return s.str.zfill(4)


def map_occ2010(occp: pd.Series, year: int) -> pd.Series:
    return occp_code(occp).map(_occ_maps()[_occ_vintage(year)]).astype("Int64")


def acs_persons(c: dict, year: int, real: bool = False, synthetic: bool = False,
                replicates: bool = False, seed: int = 11) -> pd.DataFrame:
    """Persons aged 22-64 not in group quarters with OCC2010 mapped (section 3.2), band labels and
    the covariates of section 6.3 and S5. Outcome columns (ESR, WAGP, WKHP, WKW / WKWN) are
    returned only with real=True (after the tag); synthetic=True replaces them with draws; with
    neither they are dropped (structure: sample persons per occupation, allowed by 0.1 step 2)."""
    if real:
        require_frozen("acs_persons")
    import pyarrow.parquet as pq
    p = acs_extract(c, year)
    names = pq.read_schema(p).names
    base = [k for k in ACS_COLS if k in names]
    cols = base + ([f"PWGTP{r}" for r in range(1, c["acs"]["replicates"] + 1)] if replicates
                   else [])
    if not real:
        cols = [k for k in cols if k not in ACS_OUTCOMES]
    d = numeric_outcomes(pq.read_table(p, columns=cols).to_pandas())
    gq = c["acs"]["group_quarters"]
    if year < 2019:
        d = d[~d.RELP.isin(gq["relp_before_2019"])]
    else:
        d = d[~d.RELSHIPP.isin(gq["relshipp_from_2019"])]
    d["year"] = year
    d["occp"] = occp_code(d.OCCP)
    d["occ2010"] = map_occ2010(d.OCCP, year)
    d["band"] = acs_band(d.AGEP, c)
    if synthetic:
        d = synthetic_acs(d, year, seed + year)
    return d.reset_index(drop=True)


def numeric_outcomes(d: pd.DataFrame) -> pd.DataFrame:
    """Post-freeze deviation 2026-11-09 (originating study's decision log, not shipped): the 2014 extract stores WAGP and WKHP
    as text, with a single blank where the other years hold a null. Text columns among the
    outcomes are converted to numbers, blank -> missing, as in the other years; any other
    non-numeric text raises."""
    for k in ACS_OUTCOMES:
        if k in d and not pd.api.types.is_numeric_dtype(d[k]):
            v = d[k].astype("string").str.strip()
            v = v.where(v.notna() & (v != ""))
            d[k] = pd.to_numeric(v.astype(object).where(v.notna(), np.nan), errors="raise")
    return d


def acs_band(age: pd.Series, c: dict) -> pd.Series:
    b = c["bands"]["acs"]
    out = pd.Series(pd.NA, index=age.index, dtype="object")
    for k in ("junior", "rung", "senior", "placebo55"):
        lo, hi = b[k]
        out[age.between(lo, hi)] = k
    return out


def synthetic_acs(d: pd.DataFrame, year: int, seed: int) -> pd.DataFrame:
    """Shape check only: ESR, WAGP, WKHP and WKW / WKWN drawn independently of everything real."""
    rng = np.random.default_rng(seed)
    n = len(d)
    d = d.copy()
    d["ESR"] = np.where(rng.random(n) < 0.75, 1, 6)
    d["WKHP"] = np.where(rng.random(n) < 0.7, 40, 20)
    d["WAGP"] = np.round(np.exp(rng.normal(10.5, 0.7, n)) * (d.ESR == 1))
    if year < 2019:
        d["WKW"] = np.where(rng.random(n) < 0.7, 1, 3)
    else:
        d["WKWN"] = np.where(rng.random(n) < 0.7, 52, 30)
    return d


def cpi_annual() -> pd.Series:
    f = raw("fred_cpi") / "CPIAUCNS.csv"
    d = pd.read_csv(f)
    d.columns = ["date", "cpi"]
    d["year"] = pd.to_datetime(d.date).dt.year
    return d.groupby("year").cpi.mean()


def yield_quarterly() -> pd.Series:
    """DGS2 quarterly mean of the daily series, t = 4 year + q - 1 (section 6.5)."""
    d = pd.read_csv(raw("fred_dgs2") / "DGS2.csv")
    d.columns = ["date", "v"]
    d["v"] = pd.to_numeric(d.v, errors="coerce")
    dt = pd.to_datetime(d.date)
    d["t"] = 4 * dt.dt.year + (dt.dt.month - 1) // 3
    return d.groupby("t").v.mean()


def schl_group(schl: pd.Series, c: dict) -> pd.Series:
    out = pd.Series(np.nan, index=schl.index)
    for k, (lo, hi) in enumerate(c["acs"]["educ_groups"].values()):
        out[schl.between(lo, hi)] = k
    return out


def years_school(schl: pd.Series, c: dict) -> pd.Series:
    return schl.map({int(k): v for k, v in c["acs"]["years_school"].items()})


# ============================================================================ CPS monthly (S3)


def cps_monthly(c: dict, real: bool = False, synthetic: bool = False,
                ages=(22, 54)) -> pd.DataFrame:
    """IPUMS CPS basic monthly (an earlier IPUMS extract): persons aged 22-54 with OCC2010, weights and
    CPSIDP; EMPSTAT and LABFORCE only after the tag (real) or as draws (synthetic). Cached
    structure in data/interim/exposure/cps_struct.parquet."""
    if real:
        require_frozen("cps_monthly")
    cp = INTERIM / "cps_struct.parquet"
    keep = ["YEAR", "MONTH", "CPSIDP", "MISH", "WTFINL", "AGE", "SEX", "EDUC", "OCC2010"]
    if cp.exists() and not real:
        d = pd.read_parquet(cp)
    else:
        from ipumspy import readers
        dd = raw("ipums_cps_monthly")
        ddi = readers.read_ipums_ddi(next(dd.glob("*.xml")))
        cols = keep + (CPS_OUTCOMES if real else [])
        parts = []
        for chunk in readers.read_microdata_chunked(ddi, next(dd.glob("*.dat.gz")),
                                                    chunksize=2_000_000, subset=cols):
            chunk = chunk[chunk.AGE.between(*ages)]
            parts.append(chunk)
        d = pd.concat(parts, ignore_index=True)
        if not real:
            INTERIM.mkdir(parents=True, exist_ok=True)
            d.to_parquet(cp)
    if synthetic:
        rng = np.random.default_rng(13)
        d = d.copy()
        d["EMPSTAT"] = np.where(rng.random(len(d)) < 0.75, 10, 21)
        d["LABFORCE"] = np.where(d.EMPSTAT < 20, 2, np.where(rng.random(len(d)) < 0.5, 2, 1))
    return d
