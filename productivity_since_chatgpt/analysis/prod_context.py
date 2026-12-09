"""Section D2 of the plan: Census BTOS share of businesses using AI to produce goods or services
(AI Core Questions, original wording; biweekly 2023-09 to the last period in the repo's pull).
Descriptive only."""
from __future__ import annotations

import pandas as pd

from productivity.utils import io

import prod_analysis as pa

X = io.ROOT / "data/raw/btos_ai/2026-11-05/AI_Core_Questions.xlsx"


def main():
    n = pd.read_excel(X, "National Estimates", dtype=str)
    se = pd.read_excel(X, "National SE", dtype=str)
    dates = pd.read_excel(X, "Collection and Reference Dates", dtype=str).dropna(subset=["Col End"])
    dates = dates[dates.Smpdt.str.fullmatch(r"\d{6}")].set_index("Smpdt")
    rows = []
    for q, lab in [("7", "uses_ai_now"), ("24", "expects_ai_6m")]:
        r = n[(n["Question ID"] == q) & (n["Answer"] == "Yes")].iloc[0]
        s = se[(se["Question ID"] == q) & (se["Answer"] == "Yes")]
        s = s.iloc[0] if len(s) else None
        for p in [c for c in n.columns if c.isdigit()]:
            v = float(str(r[p]).rstrip("%"))
            sev = float(str(s[p]).rstrip("%")) if s is not None and str(s[p]) not in ("nan", "") else float("nan")
            rows.append({"series": lab, "period": p, "ref_end": pd.to_datetime(dates.loc[p, "Ref End"]),
                         "pct": v, "se": sev})
    d = pd.DataFrame(rows).sort_values(["series", "ref_end"])
    d.to_csv(pa.OUT / "D2_btos_ai_use.csv", index=False)
    print(d.groupby("series").agg(first=("pct", "first"), last=("pct", "last"),
                                  start=("ref_end", "min"), end=("ref_end", "max")))


if __name__ == "__main__":
    main()
