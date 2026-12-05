# METHODS: Paper 18 (P18), US productivity since ChatGPT (exploratory)

Plan: `docs/notes/productivity_paper_analysis_plan.md` (commit 521848d4; amendment 1, d5f1dd76).
Results: `docs/notes/productivity_paper_results.md`. Paper: `paper/paper.tex` (draft v1).
Run on spark-5856, core 0 (figures also cores 2–4, 10). Raw data are read from `data/raw/` (gitignored;
sha256 in `data/provenance.jsonl`).

| Method (paper section) | Code | Output |
|---|---|---|
| Data loading: BLS PRS85006093, Fernald quarterly TFP, unemployment (Section 2) | `analysis/prod_analysis.py`: `load_bls_lp`, `load_fernald`, `load_unemp_d4` | `output/series_quarterly.csv` |
| Break design, eq. (1), HAC(4) and ⌈1.3√T⌉ lags (Section 3) | `prod_analysis.py`: `design_X`, `fit`, `coef`, `slag` | used by all rows below |
| Growth-accounting identities and component shifts (Section 7) | `prod_analysis.py` main, block "A" | `output/A_growth_accounting.csv`, `output/meta.json` (identity residuals) |
| Which normal? regime comparisons, BH q (Section 5) | `prod_analysis.py` block "W", `bh` | `output/W_which_normal.csv` |
| Slope break B1, MDE (Section 6) | `prod_analysis.py` block "B1, B3" | `output/B1_slope_break.csv` |
| Slope at 8 dates, Bonferroni (Section 6) | same | `output/B3_slope_bonferroni.csv` |
| Two-year change in 4-quarter-average growth and percentiles (Section 6) | `prod_analysis.py` block "B2" | `output/B2_acceleration_stat.csv`, `output/B2_reference_distribution.csv` |
| Andrews sup-Wald, simulated Brownian-bridge p (Section 4) | `prod_analysis.py` block "sup-Wald" | `output/supWald.csv`, `output/supW_path_*.csv` |
| Full-sample exogenous regressors, no break interactions (Section 7) | `prod_analysis.py` block "E" | `output/E_exogenous_regressors.csv` |
| Power simulation (AR null, ramps and shifts) (Section 6) | `prod_analysis.py` block "power" | `output/power_simulation.csv` |
| Forecast values (Section 8) | `prod_analysis.py` block "F" | `output/F_forecasts.csv` |
| Capital contributions by asset (Section 7, App. A) | `prod_analysis.py` block "D1" | `output/D1_capital_by_asset.csv` |
| **Post-hoc** Monte Carlo p-values (Section 4, Table 1) | `analysis/prod_size_check.py` | `output/posthoc_mc_pvalues.csv` |
| Industry exposure (P3/P4 pipeline + AEI) and regressions, HC3, BH (Section 9) | `analysis/prod_industry.py` (uses `ailabor.analysis.p4_load.exposure_occ`, `oews_staffing`, `soc_to_occ2010`, `unit_of`) | `output/C_industry_regressions.csv`, `C_coverage.json`, `C_exposure_correlations.csv`, `C_industry_points.csv` |
| BTOS AI use (App. A) | `analysis/prod_context.py` | `output/D2_btos_ai_use.csv` |
| Figures (house style) | `analysis/figures.R` (run from a repo root with the renv library) | `analysis/figures/prod_f*.pdf/png` |
| Filters, unit roots, earlier break scripts (App. A; pre-plan, exploratory) | `tools/figures/us_productivity_*.py` (they `exec` `three.py` = `us_productivity_tfp_three_filters.py`; run from a copy where that name exists) | printed output; earlier PDFs in ~/ai-labor-papers/us_productivity_tfp_since_1985_v*.pdf |

Seeds: 20261205 (sup-Wald simulation, power), 20261205 + 1 (post-hoc Monte Carlo).
Licence notes: Webb scores are read from `data/raw/webb_patents` via P3's file and never written
out; only derived industry coefficients are committed. Tests: none yet for this paper (draft v1);
the identity checks in `meta.json` and the exact additivity of the component shifts are the
built-in checks. Paper numbers are transcribed from the output CSVs (no macro generation yet).

Reproduce:
```
PYTHONPATH=src taskset -c 0 .venv/bin/python papers/p18_productivity_since_chatgpt/analysis/prod_analysis.py
cd papers/p18_productivity_since_chatgpt/analysis && PYTHONPATH=../../../src:. taskset -c 0 ../../../.venv/bin/python prod_industry.py
PYTHONPATH=../../../src:. taskset -c 0 ../../../.venv/bin/python prod_context.py
PYTHONPATH=../../../src:. taskset -c 0 ../../../.venv/bin/python prod_size_check.py
Rscript papers/p18_productivity_since_chatgpt/analysis/figures.R papers/p18_productivity_since_chatgpt/analysis   # from repo root
cd papers/p18_productivity_since_chatgpt/paper && ~/.local/bin/tectonic -k paper.tex
```
