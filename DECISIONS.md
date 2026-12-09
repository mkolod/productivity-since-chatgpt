# Decisions (excerpt)

The entries of the author's decision log that concern this paper, copied verbatim apart from the
renamed paths. Entries for other studies are not included; review notes they cite are not shipped.

## 2026-12-05: The paper (US productivity since ChatGPT), draft v2 after reviews A and B

- The productivity short paper is the paper; directory `productivity_since_chatgpt`; PDFs
  `productivity_vN.pdf` from v2 (v1 keeps its old name).
- Author decisions D1–D4, D6 (triage note an internal review note (not shipped)): keep the
  "which normal?" frame with a narrowed message; full calibrated-inference package; industry section
  as context only; revision check deferred and stated as a limitation; RPS cross-check added.
- Deviations from the analysis plan, all post-hoc and labeled in the paper: calibrated inference under
  four null models, separate-variance regime comparisons, 2005–19 benchmark, 2023Q1 start, slope
  without 2023, window rank, capital bridge, industry robustness, RPS cross-check. All results are in
  the results note whatever their direction.
- Paper numbers are generated from output files (`make_macros.py`, test `tests/unit/test_macros.py`).

## 2026-12-05: The paper draft v5, cyclical regressors (author specification)

- Section 7 reports exactly two models: (1) the original break model (constant, post-2022Q4 dummy,
  pandemic dummies) and (2) the full model with all cyclical regressors together (output per hour:
  four-quarter unemployment change, capital deepening, utilization; TFP: unemployment change and
  utilization). Same sample (2005Q1–2026Q3 without 2025Q4) and Newey–West(4).
- No dropping of insignificant regressors, no refits, no one-at-a-time rows (stepwise selection would
  be data torture). The one-at-a-time Table 7 of v4/v4.1 is replaced by a compact two-model table
  (break coefficient, adjusted R², joint calibrated p); the full coefficient table (asymptotic and
  calibrated 90% intervals, adjusted R², joint Wald test) goes in the appendix. Calibration reuses
  `prod_calibrated.py` (same four null models, seeds and draws). Post-hoc.
- Timing disclosure: the full model was the first specification the author asked for (one joint model
  per series, no selection); its estimates were computed (`prod_v5_joint.py`) a few minutes before
  this entry was logged, while the author was confirming the reporting format. The confirmed
  specification is the one computed; nothing was changed after seeing the results.

## 2026-12-05: The paper draft v6, dU4 lag bug and third-round fixes (author decisions D1–D6)

- **Bug (D1).** `prod_analysis.load_unemp_d4()` dropped 2025Q4 (only two monthly observations) and then
  shifted by position, so 2026Q1–Q3 held five-quarter unemployment changes (0.19, 0.15, −0.06 instead of
  0.22, 0.08, −0.21). Found while checking reviewer A's lag-distance question (triage M1). Fix:
  `calendar_d4()` reindexes to the full quarterly range before the four-quarter shift; 2025Q4 stays
  missing. Unit test `tests/unit/test_unemp_d4.py` fails on the old construction. Reran Table 7
  (block E, now `block_e()`), `prod_v5_joint.py` (Table 11, decomposition, calibrated joint test).
  Corrected: output-per-hour break in the full model 1.32 → 1.34 [0.52, 2.16]; TFP 0.87 → 0.88
  [−0.16, 1.92]; joint calibrated p 0.006 / 0.030 (unchanged at that precision); adjusted R² outside the
  pandemic 0.05 → 0.30 and 0.02 → 0.17 (unchanged); decomposition +0.51 − 0.30 − 0.07 = +0.13 (was
  +0.53 − 0.31 − 0.07 = +0.15). Reported in the paper (§12) and the response, whichever way it came out.
  Old values documented by `prod_v6_du4_fix.py` (`output/v6_du4_fix.json`). A bug fix, not a re-specification.
- **D2.** The break-coefficient change between the two models is described as a change in point
  estimates only; no d′Vd interval.
- **D3.** Illustrative example: the tracker's directly measured computer & math hours saved (3.64%,
  SE 0.29) and the same-wave adoption share (68.8%), August 2026; no conversion, no table.
- **D4.** Boosted HP remains the only filter in the figures; same-quarter averages (+0.61 LP, +0.73 TFP vs
  +1.37 / +1.17 for the break model), the 2022 local trough and the end-point check (0.76% vs 1.28%)
  are reported; wording "also shows a rise, spread across several years".
- **D6.** RPS terms checked read-only; FRED copies "Copyrighted: Citation Required" (use with
  attribution allowed); workbook/tracker state no licence. Email drafted for the author
  (an internal review note (not shipped)); permissions ledger updated.
- **Two-model design stands**: no regressor dropped, even where B stresses the capital-deepening sign.
- Post-hoc additions in v6 (labeled): ADF/KPSS on observed (uninterpolated) growth; the filter averages.
  The observed-growth full-sample KPSS no longer rejects for output per hour (p ≥ 0.10; TFP p = 0.068);
  reported in §3.

