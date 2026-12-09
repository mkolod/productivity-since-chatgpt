"""Sample and cell definitions (earlier preregistered study, sections 1.4, 3.2, 4).

Pure functions on DataFrames that carry the public files' column names (QWI: geography, industry,
agegrp, year, quarter, indicator and status-flag columns; ACS PUMS: AGEP, ESR, WKHP, WKW / WKWN,
WAGP, ADJINC, SCH, COW, OCCP, RELP / RELSHIPP, PWGTP). No file is read here: the loaders that call
these come after the layout check (section 0.1 step 2), which confirms the code lists marked
[layout] below. Tested on synthetic frames in tests/unit/test_p4_*.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---- QWI ------------------------------------------------------------------------------------
# LEHD age groups (schema V4.14.0): A03 22-24, A04 25-34, A05 35-44, A06 45-54, A07 55-64.
QWI_BAND = {"A03": "junior", "A04": "rung", "A05": "senior", "A06": "senior", "A07": "placebo55"}
# Status-flag values treated as missing (suppressed or not available). [layout: confirm the
# meaning of each flag value against the schema's label file before the freeze.]
QWI_MISSING_FLAGS = (-1, 0, 5)


def qwi_cells(df: pd.DataFrame, value: str = "HirN", flag: str | None = "sHirN",
              missing_flags=QWI_MISSING_FLAGS, keys=("geography", "industry", "year", "quarter"),
              bands=("junior", "senior")) -> pd.DataFrame:
    """One row per cell x band with the indicator summed over the band's age groups (seniors are
    A05 + A06). A band value is missing if any of its age groups is missing or flagged (no
    partial sums). Columns: keys, band, value."""
    d = df[list(keys) + ["agegrp", value] + ([flag] if flag else [])].copy()
    d["band"] = d.agegrp.map(QWI_BAND)
    d = d[d.band.isin(bands)]
    bad = d[value].isna()
    if flag:
        bad |= d[flag].isin(missing_flags)
    d["_v"] = d[value].where(~bad)
    g = d.groupby(list(keys) + ["band"], observed=True)
    out = g["_v"].sum(min_count=1).to_frame(value)
    out["_n_missing"] = g["_v"].apply(lambda s: int(s.isna().sum()))
    out.loc[out._n_missing > 0, value] = np.nan
    return out.drop(columns="_n_missing").reset_index()


def naics_bridge(cells: pd.DataFrame, bridge: dict[str, str], value: str = "HirN",
                 industry: str = "industry") -> pd.DataFrame:
    """Aggregate industries changed between NAICS vintages to the finest consistent set
    (earlier-study code (not shipped) Q12): `bridge` maps a code to its bridged code (e.g. '5112' and '5132' to
    '5112_5132'); codes not in the map keep their own code. A bridged cell is missing if any
    component is missing."""
    d = cells.copy()
    d[industry] = d[industry].astype(str).map(lambda c: bridge.get(c, c))
    keys = [c for c in d.columns if c != value]
    g = d.groupby(keys, observed=True)[value]
    out = g.sum(min_count=1).to_frame(value)
    out["_nan"] = g.apply(lambda s: s.isna().any())
    out.loc[out._nan, value] = np.nan
    return out.drop(columns="_nan").reset_index()


def never_suppressed(cells: pd.DataFrame, unit_keys: list[str], value: str = "HirN") -> pd.Series:
    """Robustness 2: True for rows of units (e.g. state x industry x band) never missing in the
    window."""
    ok = cells.groupby(unit_keys, observed=True)[value].transform(lambda s: s.notna().all())
    return ok.astype(bool)


# ---- ACS ------------------------------------------------------------------------------------
EMPLOYED_ESR = (1, 2, 4, 5)        # section 3.2
MILITARY_OCCP = range(9800, 9831)  # armed-forces occupations, excluded by occupation [layout]
WAGE_SALARY_COW = (1, 2, 3, 4, 5)  # employees of private, non-profit and government employers
ENROLLED_SCH = (2, 3)


def acs_group_quarters(df: pd.DataFrame, year: int) -> pd.Series:
    """Group-quarters persons: RELP 16-17 before 2019, RELSHIPP 37-38 from 2019 [layout]."""
    if year < 2019:
        return df["RELP"].isin([16, 17])
    return df["RELSHIPP"].isin([37, 38])


def acs_band(age: pd.Series) -> pd.Series:
    """Section 1.4: 22-25 junior, 26-34 next rung, 35-54 senior; others outside."""
    return pd.cut(age, [21, 25, 34, 54], labels=["junior", "rung", "senior"]).astype(object)


def acs_h2_sample(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """H2: employed civilians aged 22-54 not in group quarters (ESR 1, 2, 4, 5; armed-forces
    occupations dropped), with band. Counts are sums of PWGTP by OCC2010 x band x year."""
    keep = (df.AGEP.between(22, 54) & df.ESR.isin(EMPLOYED_ESR)
            & ~acs_group_quarters(df, year) & ~df.OCCP.isin(list(MILITARY_OCCP)))
    out = df[keep].copy()
    out["band"] = acs_band(out.AGEP)
    out["year"] = year
    return out


def acs_full_year(df: pd.DataFrame, year: int) -> pd.Series:
    """Worked 50-52 weeks: WKW = 1 before 2019, WKWN >= 50 from 2019 (section 3.2)."""
    if year < 2019:
        return df["WKW"] == 1
    return df["WKWN"] >= 50


def acs_h3_sample(df: pd.DataFrame, year: int, cpi_year: float, cpi_2021: float) -> pd.DataFrame:
    """H3: the H2 sample restricted to full-time (WKHP >= 35), full-year wage and salary workers
    with WAGP > 0, not enrolled (SCH not 2, 3); real annual wage in 2021 dollars =
    WAGP x ADJINC / 1e6 x CPI_2021 / CPI_year; lnw its log."""
    d = acs_h2_sample(df, year)
    keep = ((d.WKHP >= 35) & acs_full_year(d, year) & (d.WAGP > 0)
            & d.COW.isin(WAGE_SALARY_COW) & ~d.SCH.isin(ENROLLED_SCH))
    d = d[keep].copy()
    d["wage21"] = d.WAGP * d.ADJINC / 1e6 * cpi_2021 / cpi_year
    d["lnw"] = np.log(d.wage21)
    return d


def potential_experience(age: pd.Series, years_school: pd.Series) -> pd.Series:
    """Robustness 6: age - years of schooling - 6."""
    return age - years_school - 6


def map_occ2010(df: pd.DataFrame, xwalk: pd.DataFrame, weight: str = "PWGTP") -> pd.DataFrame:
    """OCCP -> OCC2010 with an earlier study's crosswalks (section 3.2). `xwalk` has columns OCCP, occ2010
    and share (shares of a split code sum to 1, from 2019 employment). Split codes duplicate the
    person with weight x share; unmapped codes are dropped and counted in attrs['unmapped']."""
    x = xwalk[["OCCP", "occ2010", "share"]]
    m = df.merge(x, on="OCCP", how="inner")
    m[weight] = m[weight] * m["share"]
    m.attrs["unmapped"] = int((~df.OCCP.isin(x.OCCP)).sum())
    return m.drop(columns="share")


def cell_counts(persons: pd.DataFrame, weight: str = "PWGTP",
                keys=("occ2010", "band", "year")) -> pd.DataFrame:
    """H2 outcome N_{o,a,y} = sum of person weights, plus the sample count."""
    g = persons.groupby(list(keys), observed=True)[weight]
    return pd.DataFrame({"N": g.sum(), "n": g.size()}).reset_index()
