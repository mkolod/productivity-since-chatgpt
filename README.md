# US Productivity since ChatGPT: Back to the Postwar Pace

Data, code and paper sources for Marek Kolodziej, *US Productivity since ChatGPT: Back to the Postwar Pace*
(2026, version 8.6).

**Summary.** Output per hour in the US nonfarm business sector rose 2.75% a year from 2022Q4 to 2026Q3, 1.45 percentage
points a year faster than its 1.29% pace in 2005–2022. That is close to the fast postwar eras (2.76% a year in 1947–73,
2.87% in 1995–2004), so the recent pace is ordinary by postwar standards. A search over every quarter from 2008Q3 to
2025Q4 selects 2022Q4 as the break date for output per hour and 2023Q1 for TFP, but once the choice of date is accounted
for, neither shift is significant at the 10% level (p = 0.16 and 0.21). Even at a known date, the data can reliably reveal
only a shift of about 2.1 points a year, so they cannot yet separate an AI contribution of the size forecasters expect (a
few tenths of a point a year) from none. This is an exploratory analysis.

**Changes in version 8.6 (17 December 2026).** The break-date search is now the primary inference and reaches 2025Q4
(design note: `docs/notes/v86_extended_break_search_design.md`); versions through 8.5 reported a test at 2022Q4 as the
primary one. TFP uses Fernald's vintage of 11 December 2026. The paper compares its results with Legate-Yang et al.
(2026). The journal and plain-language versions in `submissions/ipm/` and `popsci/` still have the text of version 8.5 or
earlier; they read the shared numbers file, so build them from commit `03a34ad`.

- Paper (SSRN): https://ssrn.com/abstract=7802720 (DOI 10.2139/ssrn.7802720)
- Working-paper PDF: [`working-paper/us_productivity_since_chatgpt.pdf`](working-paper/us_productivity_since_chatgpt.pdf), a copy for convenience; the canonical version is on SSRN (abstract 7802720).
- Archive (Zenodo): https://doi.org/10.5281/zenodo.24992792 (all versions; resolves to the latest)
- Companion paper: *Does AI Use Explain the US Productivity Pickup?* (SSRN 7802820), code at https://github.com/mkolod/ai-use-and-productivity

## How to cite

```bibtex
@unpublished{kolodziej2026productivity,
  author = {Kolodziej, Marek},
  title  = {{US} Productivity since {ChatGPT}: Back to the Postwar Pace},
  year   = {2026},
  note   = {SSRN working paper 7802720. Code and data: https://doi.org/10.5281/zenodo.24992792},
  doi    = {10.2139/ssrn.7802720},
  url    = {https://ssrn.com/abstract=7802720}
}
```

`CITATION.cff` has the same information for GitHub's "Cite this repository" button.

## Repository map

| Folder | Contents |
|--|--|
| `productivity_since_chatgpt/paper/` | the paper (`paper.tex`), generated numbers (`numbers.tex`), generated tables (`tab_*.tex`), references |
| `productivity_since_chatgpt/submissions/` | the SSRN version and the journal versions (named and blind) |
| `productivity_since_chatgpt/popsci/` | two plain-language versions |
| `productivity_since_chatgpt/analysis/` | analysis scripts, `output/` (every estimate the paper uses), `figures/`, `figures.R`, `make_macros.py` |
| `productivity_since_chatgpt/METHODS.md` | each method in the paper mapped to its script and output |
| `src/productivity/` | shared loaders and helpers (Python package) |
| `tests/` | unit tests |
| `config/` | data sources with URLs and terms (`sources.yaml`), paths, settings for the exposure measures |
| `docs/notes/` | the analysis plan and the results notes, written as the work went |
| `R/`, `renv/` | figure style and the pinned R environment |
| `DECISIONS.md`, `WITHHELD.json` | the author's decisions for this paper; the files left out of the repository |

## Requirements and setup

- Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/). `uv sync --locked --extra dev` installs the exact versions in `uv.lock`.
- R 4.6 with `renv` (`Rscript -e 'renv::restore()'`), only to redraw the figures; the committed figures are used otherwise.
- [Tectonic](https://tectonic-typesetting.github.io/) to build the PDFs.
- The plain-language versions and the figures use the font Source Sans 3 (SIL Open Font License 1.1; Google Fonts
  or github.com/adobe-fonts/source-sans). Install it as a user font before building `popsci/*.tex`; they do not
  compile without it. The paper and its submission versions need no extra font.

## Reproduce

**Quick check (no raw data needed, under a minute):** regenerate the paper's numbers and tables from the
committed outputs and build the paper.

```bash
uv sync --locked --extra dev
.venv/bin/python -m pytest tests -q                     # ~5 s
cd productivity_since_chatgpt/analysis && PYTHONPATH=../../src:. ../../.venv/bin/python make_macros.py
git status --short ../paper                             # empty: numbers.tex and tables are byte-identical
cd ../paper && tectonic -X compile paper.tex            # ~1 min per PDF
```

**Full run from raw data.** Download the public sources listed below into `data/raw/<source>/<date>/` (the exact
paths are at the top of each script), then run, from the repository root (about 2–3 minutes in total; the slowest
scripts are marked):

```bash
PYTHONPATH=src .venv/bin/python productivity_since_chatgpt/analysis/prod_analysis.py
cd productivity_since_chatgpt/analysis && PYTHONPATH=../../src:. ../../.venv/bin/python prod_industry.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_context.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_size_check.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_calibrated.py   # ~30 s
PYTHONPATH=../../src:. ../../.venv/bin/python prod_v2_checks.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_industry_robust.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_rps.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_unit_roots.py
PYTHONPATH=../../src:. ../../.venv/bin/python prod_filters.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_v5_joint.py   # ~5 s
PYTHONPATH=../../src:. ../../.venv/bin/python prod_analysis.py E   # Table 7 only (v6)
PYTHONPATH=../../src:. ../../.venv/bin/python prod_v6_du4_fix.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_v7_hac_fix.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_v3_checks.py   # ~1 min
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_v86_search.py sim
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=../../src:. ../../.venv/bin/python prod_v86_search.py data   # ~30 s
../../.venv/bin/python make_macros.py
cd ../..
Rscript productivity_since_chatgpt/analysis/figures.R productivity_since_chatgpt/analysis   # from repo root
cd productivity_since_chatgpt/paper && tectonic -X compile paper.tex
```

Download scripts are not included, with one exception: each source is a single public file or page, listed with its URL in
`config/sources.yaml`. Since version 8.5, output per hour (BLS PRS85006093) comes from the BLS Public Data API:
`productivity_since_chatgpt/analysis/fetch_bls_api.py` pulls it (v2 with a free BLS registration key in `BLS_API_KEY`,
otherwise v1) into `data/raw/bls_productivity/<date>/` and writes the file the analysis reads. The version 8.5 pull
(9 December 2026, after the 8 December release) matches the earlier bulk file in every quarter except the revised 2026Q3.

## Data

Raw data are not redistributed; derived estimates are in `productivity_since_chatgpt/analysis/output/`.

| Source | Used for | Terms |
|--|--|--|
| BLS productivity and costs (Public Data API, `api.bls.gov`, series PRS85006093; release of 8 December 2026) | output per hour, nonfarm business | US government work, public domain; cite BLS |
| BLS detailed industry productivity (`download.bls.gov/pub/time.series/ip/`) | industry regressions | public domain; cite BLS |
| San Francisco Fed quarterly TFP (Fernald; vintage produced 11 December 2026) | TFP, utilization-adjusted TFP | reproduction allowed with credit, not for private gain (SF Fed site policies) |
| FRED (St. Louis Fed): employment, labor force, interest rates and other cyclical series | cyclical regressors | underlying public-domain series; FRED asks users to cite the source |
| Census Business Trends and Outlook Survey, AI use | AI adoption context | public domain; cite the Census Bureau |
| Anthropic Economic Index | AI use by task, context | as stated by the publisher |
| Occupation exposure (Eloundou et al. 2024; Webb 2020) | industry exposure measures | pre-built file, see below; cite the original authors |
| Real-Time Population Survey (Bick, Blandin and Deming; St. Louis Fed) | survey cross-check | withheld, see below |

**Exposure input.** The industry regressions read a pre-built occupation exposure file
(`data/interim/derived/exposure_occ2010.parquet`, sha256 pinned in `config/exposure.yaml`), built in an earlier study
from the published Eloundou et al. and Webb measures. Its build code is not part of this repository; the
regression estimates are in `analysis/output/`.

**Withheld files.** Nine files with wave- and occupation-level tabulations of the Real-Time Population Survey are
left out of every commit until redistribution is agreed. `WITHHELD.json` lists them with their sha256. To rebuild
them, download the St. Louis Fed's GenAI tracker workbook (Real-Time Population Survey) and the FRED series
`RPSGENAITSALL` and `RPSGENAIASSISTWRKHRSALL`, then run `prod_rps.py`. Without them, `prod_rps.py` cannot run and
the occupation example and one standard-error ratio cannot be recomputed; `make_macros.py` and `prod_v3_checks.py`
then keep the stored values, and the aggregates the paper quotes remain in `analysis/output/rps_summary.json`. The national wave-level values in `analysis/output/v3_survey_timing.csv` and `v3_checks.json` are the
published FRED series `RPSGENAITSALL`.

## Licence

One `LICENSE` file: MIT for the code; CC BY 4.0 for the paper text, figures, tables, derived estimates and
documentation. Third-party data keep their own terms (table above).

## AI assistance

AI disclosure: the author used an AI assistant (Claude, Anthropic) for coding and drafting and reviewed all content, for which the author is responsible. Commits written with it carry a `Co-Authored-By: Claude` line. The second plain-language version also
draws on an external draft written with ChatGPT, as that version and its commit messages state.
