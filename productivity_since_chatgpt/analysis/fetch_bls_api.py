"""Nonfarm business output per hour (BLS PRS85006093) from the official BLS Public Data API.

Pulls the quarterly series through the BLS Public Data API (v2 when BLS_API_KEY is set in the
environment or in the repository's .env, otherwise v1 within its limits), saves every response
unmodified as JSON, and converts it to the tab-separated layout of the BLS bulk file
pr.data.1.AllData (series_id, year, period, value, footnote_codes), which prod_analysis.py reads.
Each file is logged with URL (no key), time and SHA-256 in data/provenance.jsonl.

Run: python fetch_bls_api.py --raw <data/raw> --date YYYY-MM-DD [--compare <old AllData file>]
The key is never printed or saved; the User-Agent names the program and a contact address.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import time
from pathlib import Path

import requests

SERIES = ["PRS85006093"]                       # every BLS productivity series the paper reads
SOURCE = "bls_productivity"
Y0, Y1 = 1947, 2026
V1 = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
V2 = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
UA = "ailabor-research/0.1 (+https://github.com/mkolod/productivity-since-chatgpt; contact mkolod@gmail.com)"
ROOT = Path(__file__).resolve().parents[2]
CONVERTED = "pr.data.PRS85006093.api.tsv"


def api_key() -> str:
    k = os.environ.get("BLS_API_KEY", "").strip()
    env = ROOT / ".env"
    if not k and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("BLS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k


def windows(y0: int, y1: int, span: int) -> list[tuple[int, int]]:
    return [(s, min(s + span - 1, y1)) for s in range(y0, y1 + 1, span)]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _rel(p: Path) -> str:
    parts = p.resolve().parts
    return "/".join(parts[parts.index("data"):]) if "data" in parts else str(p)


def log(ledger: Path, url: str, path: Path, **extra) -> None:
    rec = {"source": SOURCE, "url": url, "file": _rel(path), "pulled":
           dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "bytes": path.stat().st_size,
           "sha256": sha256(path), **extra}
    with ledger.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def pull(dest: Path, ledger: Path) -> list[Path]:
    key = api_key()
    url, span = (V2, 20) if key else (V1, 10)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    out = []
    for a, b in windows(Y0, Y1, span):
        p = dest / f"PRS85006093_{a}-{b}.json"
        if p.exists():
            out.append(p)
            continue
        body = {"seriesid": SERIES, "startyear": str(a), "endyear": str(b)}
        r = s.post(url, json={**body, **({"registrationkey": key} if key else {})}, timeout=60)
        r.raise_for_status()
        j = r.json()
        if j.get("status") != "REQUEST_SUCCEEDED" or not j["Results"]["series"][0]["data"]:
            raise SystemExit(f"BLS refused {a}-{b}: {j.get('status')} {j.get('message')}")
        p.write_bytes(r.content)
        log(ledger, f"{url} POST {json.dumps(body)}", p, api="v2 (registered key)" if key else "v1",
            bls_status=j["status"], bls_message=j.get("message"))
        out.append(p)
        time.sleep(1.0)
    return out


def convert(files: list[Path], dest: Path) -> Path:
    rows = {}
    for p in files:
        for ser in json.loads(p.read_text())["Results"]["series"]:
            for d in ser["data"]:
                if d["period"] in ("Q01", "Q02", "Q03", "Q04"):
                    fn = ",".join(f["code"] for f in d.get("footnotes", []) if f.get("code"))
                    rows[(ser["seriesID"], d["year"], d["period"])] = (d["value"], fn)
    out = dest / CONVERTED
    with out.open("w") as f:
        f.write("series_id\tyear\tperiod\tvalue\tfootnote_codes\n")
        for (sid, y, per), (v, fn) in sorted(rows.items()):
            f.write(f"{sid}\t{y}\t{per}\t{v}\t{fn}\n")
    return out


def compare(new: Path, old: Path) -> list[tuple[str, str, str]]:
    """Quarters whose value string differs between the old bulk file and the new API pull."""
    def read(p):
        d = {}
        for line in p.read_text().splitlines()[1:]:
            c = [x.strip() for x in line.split("\t")]
            if c[0] == "PRS85006093" and c[2] in ("Q01", "Q02", "Q03", "Q04"):
                d[c[1] + c[2]] = c[3]
        return d
    n, o = read(new), read(old)
    diff = [(k, o.get(k, "-"), n[k]) for k in sorted(n) if o.get(k) != n[k]]
    missing = sorted(set(o) - set(n))
    print(f"{len(o)} old quarters, {len(n)} new; {len(diff)} differ or are new; missing in new: {missing}")
    for k, a, b in diff:
        print(f"  {k}: {a} -> {b}")
    return diff


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    ap.add_argument("--ledger", type=Path, default=ROOT / "data" / "provenance.jsonl")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--compare", type=Path)
    a = ap.parse_args()
    dest = a.raw / SOURCE / a.date
    dest.mkdir(parents=True, exist_ok=True)
    files = pull(dest, a.ledger)
    out = convert(files, dest)
    if not any(r.get("file") == _rel(out) for r in map(json.loads, a.ledger.read_text().splitlines()[-20:])):
        log(a.ledger, "converted from the JSON responses by fetch_bls_api.py", out)
    print(f"{out} sha256 {sha256(out)}")
    if a.compare:
        compare(out, a.compare)
