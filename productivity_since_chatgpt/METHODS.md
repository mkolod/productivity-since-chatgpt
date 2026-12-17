# METHODS: US productivity since ChatGPT (exploratory)

Plan: `docs/notes/productivity_paper_analysis_plan.md` (commit 36d724f2; amendment 1, 6eb126ac).
Results: `docs/notes/productivity_paper_results.md`. Paper: `paper/paper.tex` (draft v5, 2026-12-05;
PDFs are build outputs, not committed). Responses to the reviews (v1, v2) are internal notes,
not shipped. Section numbers below are those of draft v3 (unchanged from v2).
Run single-threaded on one core. Raw data are read from `data/raw/` (gitignored;
sha256 in `data/provenance.jsonl`).

| Method (paper section) | Code | Output |
|---|---|---|
| Data loading: BLS PRS85006093, Fernald quarterly TFP, unemployment (Section 2) | `analysis/prod_analysis.py`: `load_bls_lp`, `load_fernald`, `load_unemp_d4` (v6: four-quarter change on calendar dates via `calendar_d4`, 2025Q4 missing; test `tests/unit/test_unemp_d4.py`) | `output/series_quarterly.csv` |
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
| Industry exposure (earlier exposure pipeline + AEI) and regressions, HC3, BH (Section 9) | `analysis/prod_industry.py` (uses `productivity.analysis.exposure_load.exposure_occ`, `oews_staffing`, `soc_to_occ2010`, `unit_of`) | `output/C_industry_regressions.csv`, `C_coverage.json`, `C_exposure_correlations.csv`, `C_industry_points.csv` |
| BTOS AI use (App. A) | `analysis/prod_context.py` | `output/D2_btos_ai_use.csv` |
| **Post-hoc (v2)** Calibrated inference: four null DGPs (fill, 2005–19, exact ML with pandemic missing, residual bootstrap), 20,000 draws; calibrated critical values, intervals and p for the shift, slope, slope without 2023, 2005–19 benchmark, 2023Q1 start, eight-date family and sup-Wald; power and 80% MDE of the slope test; seam-free which-normal comparisons with BH q (Sections 3–7, 9, App. Table 8) | `analysis/prod_calibrated.py` (`hac_t`, `mean_hac`, `designs`, `fit_dgps`, `simulate`, `run_series_dgp`, `which_normal`) | `output/cal_break_slope.csv`, `cal_power.csv`, `cal_power_summary.csv`, `cal_which_normal.csv` |
| **Post-hoc (v2)** Window rank, 2005–19 and 2023Q1 means, intro windows, utilization shares, capital-deepening bridge, Section 7 common sample, forecast estimands (Sections 1, 4, 5, 7, 9) | `analysis/prod_v2_checks.py` | `output/v2_checks.json`, `v2_capital_bridge.csv`, `F_forecasts_v2.csv` |
| **Post-hoc (v2)** Industry robustness: C2 as post-period growth, controls one at a time, leave-sector-out, weighted/unweighted, CR1 by sector and wild cluster bootstrap, sector shares, dropped industries (Section 10, App. Table 9) | `analysis/prod_industry_robust.py` (uses `prod_industry`) | `output/C_robust_regressions.csv`, `C_robust_sectors.csv`, `C_robust_dropped.csv` |
| **Post-hoc, author-requested (v2)** RPS bottom-up cross-check: aggregate waves, occupation table (Aug 2026; May 2026 kept), BBD conversion 1.1/1.4, implied level gain and pp/yr, cross-occupation decomposition (Section 8; v3 quotes only the computer-and-mathematical example and the all-worker aggregates, no occupation table or figure) | `analysis/prod_rps.py` | `output/rps_aggregate.csv`, `rps_occupation.csv`, `rps_occupation_0526.csv`, `rps_summary.json` |
| **Post-hoc (v3)** Slope without 2023 with 2022Q4 also dummied (trend on 2024Q1–2026Q3), all four nulls, same seeds and draws as v2 (the v2 row is reproduced exactly); hours-weighted and unweighted wild cluster bootstrap by full enumeration of the 2^12 Rademacher sign vectors (WLS via √w); survey matched-unit timing table, both observed-window endpoints, sampling interval, ratios under three baselines, last-week-user ratio, mean-shift power at survey sizes (Sections 6, 8, 10, App. Table 9) | `analysis/prod_v3_checks.py` (`leverage_designs`, `run_one`, `wcr_enum`, `wild_weighted`, `survey`) | `output/v3_leverage.csv`, `v3_leverage_power.csv`, `v3_wild_weighted.csv`, `v3_survey_timing.csv`, `v3_checks.json` |
| **v3, author request** Stationarity pretests: ADF (constant / constant+trend, AIC lags) and KPSS on growth (pandemic growth rates interpolated; v6 also observed, uninterpolated) and log levels, output per hour and TFP, 1947– and 2005– (Section 3, Table 1) | `analysis/prod_unit_roots.py` | `output/unit_roots.csv` |
| **v4, author request** Trend filters beside the break model: two-sided HP (λ = 1600), boosted HP (Phillips–Shi BIC stop), Hamilton (h = 8, p = 4) on log levels from 1947; regime means as steps (Section 4, Figures 1–2, boosted HP only; HP and Hamilton in the appendix). v6: boosted-HP averages over the break model's quarters, 2022 trough, end-point check with the iteration count fixed and the sample truncated at 2022Q4 | `analysis/prod_filters.py` (filter code from `tools/figures/us_productivity_tfp_three_filters.py`) | `output/filters_quarterly.csv`, `filters_summary.json` |
| **Post-hoc, author specification (v5)** Break model vs the full model with all cyclical regressors together (output per hour: dU4, capital deepening, utilization; TFP: dU4, utilization); no dropped regressors, no one-at-a-time rows (DECISIONS.md 2026-12-05). All coefficients with asymptotic and calibrated 90% intervals (same four nulls, seeds and draws as v2), joint HAC Wald test (calibrated p), adjusted R² (all quarters and outside the pandemic), reduction of the break coefficient split by the omitted-variable identity (Section 7 Table 7, App. table). Calibration holds X fixed, simulates growth from the unconditional AR null on the full path and drops 2025Q4 afterwards (calendar lags); v6 reran it with the corrected dU4. Bug-size disclosure: `analysis/prod_v6_du4_fix.py` → `output/v6_du4_fix.json`. v7: Newey–West lag products on calendar distances (scores at calendar positions, zero in 2025Q4) in the observed and simulated statistics and in Table 7 (`prod_calibrated.calendar_scores`/`nw_sum`, `hac_t(..., t=)`, `prod_v5_joint.hac_cov(..., t=)`, `prod_analysis.fit` → `calendar_hac_cov` when the sample has a gap; gap-free fits bit-identical); full model written out in the appendix, eqs. (2)–(5); test `tests/unit/test_calendar_hac.py`; size disclosure `analysis/prod_v7_hac_fix.py` → `output/v7_hac_fix.json` | `analysis/prod_v5_joint.py` (`hac_cov`, `wald`, `run_one`, `deterministic`) | `output/v5_joint_coefs.csv`, `v5_joint_summary.csv` |
| **v8.6** Extended break-date search, 2008Q3-2025Q4 (primary inference): raw sup-Wald and smallest candidate-specific p, five nulls, simultaneous intervals, date uncertainty, power, 2026 end-of-sample test (Section 4, Table 1, App.). Design note `docs/notes/v86_extended_break_search_design.md`; tests `tests/unit/test_v86_search.py` | `analysis/prod_v86_search.py sim`, then `data` | `output/v86_sim_rule.json`, `v86_search.csv`, `v86_path.csv`, `v86_dates.csv`, `v86_power.csv`, `v86_endtest.csv` |
| Paper numbers and tables generated from the outputs | `analysis/make_macros.py` | `paper/numbers.tex` (`\V{key}`), `paper/tab_*.tex` |
| Figures (house style; v2 added calibrated intervals in F1, F2, F5; v3 drops F8, the occupation scatter, and reads the survey range in F5 from `v3_checks.json`) | `analysis/figures.R` (run from a repo root with the renv library) | `analysis/figures/prod_f*.pdf/png` |
| Filters, unit roots, earlier break scripts (App. A; pre-plan, exploratory) | earlier exploratory scripts (not shipped) (they `exec` `three.py` = `us_productivity_tfp_three_filters.py`; run from a copy where that name exists) | printed output; earlier PDFs in us_productivity_tfp_since_1985_v*.pdf (build output) |

Seeds: 20261205 (sup-Wald simulation, power; wild cluster bootstrap), 20261205 + 1 (v1 post-hoc Monte Carlo),
20261205 + 2 + 1000·series + DGP index (v2 calibration and the v3 leverage check), 20261205 + 50002 + … (which-normal calibration).
Licence notes: Webb scores are read from `data/raw/webb_patents` via the earlier study's file and never written
out; only derived industry coefficients are committed. Tests: `tests/unit/test_calibrated.py` (the batch Newey–West routine equals statsmodels; AR simulation;
location-shift identity behind the power calculation) and `tests/unit/test_macros.py` (the committed
`numbers.tex` and `tab_*.tex` equal a fresh generation from the outputs; every `\V{}` used in the paper is
defined; spot values against the CSVs; v3 values, ordinal suffixes, and no occupation table) and
`tests/unit/test_v3_checks.py` (the wild bootstrap's estimate and CR1 SE equal statsmodels, weighted and
unweighted; it reproduces the v2 pyfixest p; the leverage design gives 2022Q4 its own dummy). The identity checks in `meta.json` and the exact additivity of the
component shifts remain built-in checks.

Reproduce:
```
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
../../.venv/bin/python make_macros.py
Rscript productivity_since_chatgpt/analysis/figures.R productivity_since_chatgpt/analysis   # from repo root
cd productivity_since_chatgpt/paper && tectonic -k paper.tex
```
