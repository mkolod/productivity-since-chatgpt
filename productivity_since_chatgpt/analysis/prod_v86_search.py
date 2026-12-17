"""Version 8.6: extended break-date search (docs/notes/v86_extended_break_search_design.md,
committed before any run). Exploratory: the v8.5 searches had been seen.

Stages, in this order:
  sim   simulated no-break data only: does the raw sup-Wald (S1) drift to the last ten candidates?
        Writes output/v86_sim_rule.json with the primary statistic (S1 or S2). No observed statistic
        is computed.
  data  refuses to run until v86_sim_rule.json exists and is committed. Writes v86_search.csv,
        v86_path.csv, v86_dates.csv, v86_power.csv, v86_endtest.csv.

Run from this directory:
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. \
    ../../.venv/bin/python prod_v86_search.py sim|data
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import prod_analysis as pa
import prod_calibrated as pc

R = 20000
SEED = 20261217
Q = lambda s: pd.Period(s, "Q")  # noqa: E731
FIRST, LAST = Q("2008Q3"), Q("2025Q4")
LATE = Q("2023Q3")            # first of the ten late candidates
LATE_LIMIT = 0.286            # twice their 14.3% share of the 70 dates (design note, section 3)
EQUIV = (Q("2020Q2"), Q("2022Q1"))  # identical fits: one candidate, labeled 2020Q2
NULLS = ("fill", "pre2019", "kalman", "boot", "full")
SERIES = ("bls_lp", "dtfp", "dtfp_util", "fernald_dLP")
RULE = pa.OUT / "v86_sim_rule.json"


# ------------------------------------------------------------------ search
def candidates(first=FIRST, last=LAST) -> list[pd.Period]:
    """Distinct candidate dates; 2020Q3-2022Q1 repeat the fit at 2020Q2 and are left out."""
    return [c for c in pd.period_range(first, last, freq="Q") if not EQUIV[0] < c <= EQUIV[1]]


def path_t(Y: np.ndarray, idx: pd.PeriodIndex, cands) -> tuple[np.ndarray, np.ndarray]:
    """Estimates and Newey-West(4) SEs of post(c), draws x candidates."""
    B, S = [], []
    for c in cands:
        D = pa.design_X(idx, brk=c)
        b, s = pc.hac_t(Y, D.values, list(D.columns).index("post"))
        B.append(b); S.append(s)
    return np.column_stack(B), np.column_stack(S)


class NullDist:
    """Null distribution of |t(c)| by candidate, and of the two family statistics."""

    def __init__(self, T: np.ndarray):
        self.A = np.sort(np.abs(T), axis=0)
        self.n = len(T)
        self.s1 = np.sort((T ** 2).max(axis=1))
        self.s2 = np.sort(self.pvals(T).min(axis=1))

    def pvals(self, T: np.ndarray) -> np.ndarray:
        """Share of null |t(c)| at or above |T|, candidate by candidate."""
        a = np.abs(np.atleast_2d(T))
        return np.column_stack([(self.n - np.searchsorted(self.A[:, j], a[:, j], side="left")) / self.n
                                for j in range(a.shape[1])])

    def select(self, T: np.ndarray, stat: str) -> np.ndarray:
        """Index of the selected candidate. S2 ties (p at the simulation floor) go to the largest
        |t| relative to that candidate's own 99% null quantile."""
        a = np.abs(np.atleast_2d(T))
        if stat == "S1":
            return a.argmax(axis=1)
        p = self.pvals(T)
        rel = a / self.A[int(0.99 * self.n)]
        return np.where(p <= p.min(axis=1, keepdims=True), rel, -np.inf).argmax(axis=1)

    def family_p(self, T: np.ndarray, stat: str) -> np.ndarray:
        T = np.atleast_2d(T)
        if stat == "S1":
            m = (T ** 2).max(axis=1)
            return (self.n - np.searchsorted(self.s1, m, side="left")) / self.n
        return np.searchsorted(self.s2, self.pvals(T).min(axis=1), side="right") / self.n

    def cv(self, stat: str, level: float) -> np.ndarray:
        """Critical |t| by candidate for an interval simultaneous over all candidates."""
        if stat == "S1":
            return np.full(self.A.shape[1], np.sqrt(np.quantile(self.s1, level)))
        a = np.quantile(self.s2, 1 - level)
        k = min(max(int(np.ceil((1 - a) * self.n)), 0), self.n - 1)
        return self.A[k]


# ------------------------------------------------------------------ data-generating processes
def null_dgp(g: pd.Series, name: str) -> dict:
    if name != "full":
        return pc.fit_dgps(g)[name]
    x = g.loc[pa.START:].copy()
    pand = x.index.isin(pa.PAND)
    x[pand] = x[~pand].mean()
    phi, s, _ = pc.ar_aic(x.values)
    return dict(phi=phi, sigma=s, resid=None)


def load() -> dict[str, pd.Series]:
    f = pa.load_fernald(); lp = pa.load_bls_lp()
    al = {"bls_lp": lp, "dtfp": f.dtfp, "dtfp_util": f.dtfp_util, "fernald_dLP": f.dLP}
    return {k: al[k].dropna().astype(float) for k in SERIES}


def seed_of(k: str, null: str, extra: int = 0) -> int:
    return SEED + 1000 * SERIES.index(k) + NULLS.index(null) + extra


# ------------------------------------------------------------------ end-of-sample test (2026)
def end_stats(Y: np.ndarray, idx: pd.PeriodIndex, brk: pd.Period, ms=(1, 2, 3)) -> np.ndarray:
    """|mean of the last m out-of-sample residuals| / SD of the pre-tail residuals; the model with a
    break at brk is fitted through the quarter before the longest tail."""
    h = max(ms); n0 = len(idx) - h
    X = pa.design_X(idx, brk=brk)
    X0 = X.iloc[:n0].values
    B = Y[:, :n0] @ np.linalg.pinv(X0).T
    E0 = Y[:, :n0] - B @ X0.T
    free = ~idx[:n0].isin(pa.PAND)
    sd = np.sqrt((E0[:, free] ** 2).sum(axis=1) / (n0 - np.linalg.matrix_rank(X0)))
    tail = Y[:, n0:] - B @ X.iloc[n0:].values.T
    return np.column_stack([np.abs(tail[:, h - m:].mean(axis=1)) / sd for m in ms])


# ------------------------------------------------------------------ stages
def sim_job(args):
    k, idx_str, dpar, seed, reps = args
    idx = pd.PeriodIndex(idx_str, freq="Q"); cands = candidates()
    b, s = path_t(pc.simulate(dpar, len(idx), np.random.default_rng(seed), reps), idx, cands)
    T = b / s; nd = NullDist(T); late = np.array([c >= LATE for c in cands])
    return {"series": k, "late_share_S1": float(late[nd.select(T, "S1")].mean()),
            "late_share_S2": float(late[nd.select(T, "S2")].mean()),
            "last_candidate_share_S1": float((nd.select(T, "S1") == len(cands) - 1).mean()),
            "last_candidate_share_S2": float((nd.select(T, "S2") == len(cands) - 1).mean())}


def stage_sim() -> None:
    jobs = []
    for k, g in load().items():
        idx = g.loc[pa.START:].index
        jobs.append((k, idx.astype(str).tolist(), null_dgp(g, "fill"), seed_of(k, "fill"), R))
    with ProcessPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(sim_job, jobs))
    lead = next(r for r in rows if r["series"] == "bls_lp")
    out = {"limit": LATE_LIMIT, "late_candidates": "2023Q3-2025Q4", "reps": R, "rows": rows,
           "any_series_over_limit": any(r["late_share_S1"] > LATE_LIMIT for r in rows),
           "primary": "S2" if lead["late_share_S1"] > LATE_LIMIT else "S1"}
    RULE.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def data_job(args):
    k, null, y, idx_str, dpar, primary = args
    idx = pd.PeriodIndex(idx_str, freq="Q"); cands = candidates(); names = [str(c) for c in cands]
    Y = pc.simulate(dpar, len(idx), np.random.default_rng(seed_of(k, null)), R)
    b, s = path_t(Y, idx, cands); nd = NullDist(b / s)
    bo, so = path_t(y[None, :], idx, cands); to = bo / so; po = nd.pvals(to)[0]
    lab = {"series": k, "null": null, "ar_order": len(dpar["phi"]), "sigma": dpar["sigma"], "primary": primary}
    rows, path, dates, power, ends = [], [], [], [], []
    for st in ("S1", "S2"):
        j = int(nd.select(to, st)[0]); cvs = {lv: nd.cv(st, lv)[j] for lv in (0.5, 0.9, 0.95)}
        pw = {lv: float(np.quantile(nd.A[:, j], lv)) for lv in (0.5, 0.9, 0.95)}
        row = {**lab, "stat": st, "date": names[j], "p_family": float(nd.family_p(to, st)[0]),
               "est": bo[0, j], "se": so[0, j], "t": to[0, j], "p_pointwise": po[j]}
        for lv in cvs:
            n = int(lv * 100)
            row |= {f"sim_lo{n}": bo[0, j] - cvs[lv] * so[0, j], f"sim_hi{n}": bo[0, j] + cvs[lv] * so[0, j],
                    f"pt_lo{n}": bo[0, j] - pw[lv] * so[0, j], f"pt_hi{n}": bo[0, j] + pw[lv] * so[0, j]}
        rows.append(row)
    for j, c in enumerate(names):
        path.append({**lab, "date": c, "est": bo[0, j], "se": so[0, j], "W": to[0, j] ** 2, "p_pointwise": po[j],
                     "null_cv90": float(np.quantile(nd.A[:, j], 0.9))})
    jsel = int(nd.select(to, primary)[0]); sel = cands[jsel]
    # 2026 end-of-sample test, break fixed at the selected date
    if len(idx) - 3 - idx.get_loc(sel) >= 1:
        E0 = end_stats(Y, idx, sel); eo = end_stats(y[None, :], idx, sel)
        srt = np.sort(E0, axis=0)
        pm = lambda A: np.column_stack([(R - np.searchsorted(srt[:, i], A[:, i], side="left")) / R for i in range(3)])  # noqa: E731
        p0 = pm(E0).min(axis=1); p1 = pm(eo)[0]
        ends.append({**lab, "break": str(sel), **{f"stat_m{m}": eo[0, m - 1] for m in (1, 2, 3)},
                     **{f"p_m{m}": p1[m - 1] for m in (1, 2, 3)}, "p_family": float((p0 <= p1.min()).mean())})
    if null == "fill":
        rng = np.random.default_rng(seed_of(k, null, 500))
        Z = pc.simulate(dpar, len(idx), rng, R)
        b1, s1 = path_t(Z + bo[0, jsel] * np.asarray(idx >= sel, float), idx, cands)
        cnt = np.bincount(nd.select(b1 / s1, primary), minlength=len(cands)) / R
        order = np.argsort(-cnt, kind="stable"); keep = order[: int(np.searchsorted(np.cumsum(cnt[order]), 0.9)) + 1]
        dates += [{**lab, "true_date": str(sel), "date": names[j], "share": cnt[j], "in_90_set": j in keep}
                  for j in range(len(cands))]
        for d0 in ("2022Q4", "2025Q1"):
            for size in (1.5, 2.0, 3.0):
                b1, s1 = path_t(Z + size * np.asarray(idx >= Q(d0), float), idx, cands); T1 = b1 / s1
                for st in ("S1", "S2"):
                    pick = nd.select(T1, st); near = np.array([abs((c - Q(d0)).n) <= 2 for c in cands])
                    rej = nd.family_p(T1, st) <= 0.10
                    power.append({**lab, "stat": st, "true_date": d0, "shift": size, "reject10": rej.mean(),
                                  "within2q": near[pick].mean(), "reject_and_within2q": (rej & near[pick]).mean()})
    return rows, path, dates, power, ends


def stage_data() -> None:
    if not RULE.exists():
        raise SystemExit("run the sim stage first")
    rel = subprocess.run(["git", "status", "--porcelain", "--", str(RULE)], capture_output=True, text=True, check=True)
    if rel.stdout.strip():
        raise SystemExit("commit v86_sim_rule.json before the data stage")
    primary = json.loads(RULE.read_text())["primary"]
    jobs = []
    for k, g in load().items():
        gs = g.loc[pa.START:]
        assert len(gs) == 87 and str(gs.index[-1]) == "2026Q3", (k, len(gs), gs.index[-1])
        for null in NULLS:
            jobs.append((k, null, gs.values, gs.index.astype(str).tolist(), null_dgp(g, null), primary))
    parts = [[], [], [], [], []]
    with ProcessPoolExecutor(max_workers=5) as ex:
        for res in ex.map(data_job, jobs):
            for p, r in zip(parts, res):
                p += r
    for nm, p in zip(("search", "path", "dates", "power", "endtest"), parts):
        pd.DataFrame(p).to_csv(pa.OUT / f"v86_{nm}.csv", index=False)
    S = pd.DataFrame(parts[0])
    print(S[["series", "null", "stat", "date", "p_family", "est", "sim_lo90", "sim_hi90", "pt_lo90", "pt_hi90"]].round(3).to_string())
    print(pd.DataFrame(parts[4]).round(3).to_string())


if __name__ == "__main__":
    {"sim": stage_sim, "data": stage_data}[sys.argv[1]]()
