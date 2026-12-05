# Results: US productivity since ChatGPT (exploratory)

Run 2026-12-05 on spark-5856 (core 0; figures also cores 2–4, 10) following
`docs/notes/productivity_paper_analysis_plan.md` (plan commit 521848d4, amendment 1 commit d5f1dd76,
both before any result below). **Everything here is exploratory**: the headline 2022Q4 shift was seen
before the plan. Every planned result is reported; post-hoc additions are labeled.

Code: `papers/p18_productivity_since_chatgpt/analysis/prod_analysis.py` (W, A, B, sup-Wald, E, F, power, D1),
`prod_industry.py` (C), `prod_context.py` (D2), `prod_size_check.py` (post-hoc, D2 below),
`figures.R` (house style). Tidy outputs: `.../analysis/output/*.csv`; figures `.../analysis/figures/`.

Data: Fernald quarterly TFP, produced 2026-11-06, to 2026Q3; BLS PRS85006093 (pulled 2026-11-29),
to 2026Q3; 16 post-2022Q4 quarters. Units: pp per year (annualized 400·Δln). Intervals 90%.

## Deviations and post-hoc additions

| # | What | Why | Label |
|---|---|---|---|
| D1 | Industry data from the repo's manual BLS file (detailed industries, released 2026-09-24), not the ip database | Scripted ip pull returned 403 (index and ip.txt; contact-email UA). Stopped, no other route. Logged in amendment 1a before computing | planned (amendment) |
| D2 | Monte Carlo p-values for the shift, slope, Bonferroni family and sup-Wald | The planned power simulation showed the HAC(4) tests over-reject under the null (size 0.18–0.21 for the shift, 0.33–0.35 for the slope at nominal 10%) | **post-hoc** |
| D3 | 9 of 160 industries without 2025 data dropped from C (E = 2025: 94% coverage) | Plan fixed E but not the treatment of industries missing E | clarification |
| D4 | AEI exposure: occupations without an AEI score enter at the standardized mean (0), P4's convention for alternative measures; industry coverage of AEI-scored employment ≥ 74% | Inherited from P4's `oews_staffing` | disclosed |
| D5 | Section E sample 2005Q1–2026Q3 minus 2025Q4 (n = 86): no October 2025 CPS, so the quarterly unemployment mean is missing | Data gap (shutdown) | disclosed |

## Identity checks (A)

Max absolute residual over 1947Q2–2026Q3: dLP = dY − dhours 6e−15; dLP = CD + LC + dtfp 1e−14;
dtfp = dutil + dtfp_util 4e−15. Component shifts sum to the dLP shift exactly (1.435).

## W. Which normal? (primary contribution; post-2022Q4 mean minus regime mean, HAC 4)

| Series (post mean) | vs 1947–73 | vs 1947–2004 | vs 1973–95 | vs 1995–2004 | vs 2005–22 |
|---|---|---|---|---|---|
| Output per hour, BLS (2.67) | −0.09 [−0.78, 0.61] p=0.83 | +0.38 [−0.17, 0.92] p=0.25 | +1.19 [0.50, 1.88] p=0.004 | −0.21 [−0.86, 0.45] p=0.60 | +1.37 [0.70, 2.04] p=0.0007 |
| TFP (1.43) | −0.65 [−1.46, 0.16] p=0.18 | +0.01 [−0.58, 0.61] p=0.97 | +0.88 [0.07, 1.70] p=0.08 | −0.19 [−0.82, 0.44] p=0.62 | +1.17 [0.50, 1.83] p=0.004 |
| Util-adj. TFP (1.14) | −0.96 [−2.03, 0.10] p=0.14 | −0.34 [−1.33, 0.65] p=0.57 | +0.62 [−0.42, 1.67] p=0.33 | −0.84 [−1.85, 0.16] p=0.17 | +0.80 [−0.29, 1.90] p=0.23 |
| Capital deepening (1.11) | +0.21 [−0.09, 0.49] | +0.23 [0.03, 0.44] p=0.06 | +0.41 [0.09, 0.74] p=0.03 | −0.09 [−0.43, 0.25] | +0.37 [−0.03, 0.77] p=0.13 |
| Labor composition (0.18) | −0.02 | −0.07 | −0.10 | −0.12 | −0.10 [−0.30, 0.10] |

Regime means, output per hour: 1947–73 2.76, 1947–2004 2.29, 1973–95 1.48, 1995–2004 2.87,
2005–22 1.29 (%/yr). BH q within series in `W_which_normal.csv`; the S-lag HAC narrows most intervals
(e.g. BLS vs 1947–2004 +0.38 [−0.04, 0.80], p=0.14). No interval is inside ±Δ = 0.5 for the three
main series; post growth is close to the 1947–2004 and 1995–2004 means but the data cannot rule out
gaps of about ±0.5–0.9 pp/yr.

## A. Growth accounting of the shift vs 2005–22 (replication of Fernald, Nov 2026)

| Component | Pre mean | Post mean | Shift [90%] | p | Share of dLP shift |
|---|---|---|---|---|---|
| Output per hour, Fernald | 1.28 | 2.71 | +1.43 [0.77, 2.10] | 0.0004 | 100% |
| Capital deepening | 0.74 | 1.11 | +0.37 [−0.03, 0.77] | 0.13 | 26% |
| Labor composition | 0.28 | 0.18 | −0.10 [−0.30, 0.10] | 0.41 | −7% |
| TFP | 0.26 | 1.43 | +1.17 [0.50, 1.83] | 0.004 | 81% |
| – utilization | −0.08 | 0.29 | +0.36 [−0.65, 1.38] | 0.56 | 25% |
| – util-adjusted TFP | 0.34 | 1.14 | +0.80 [−0.29, 1.90] | 0.23 | 56% |
| Output per hour, BLS | 1.29 | 2.67 | +1.37 [0.70, 2.04] | 0.0007 | — |

Over the full post window, utilization explains a quarter of the TFP shift, not all of it; the
utilization-adjusted shift is imprecise. B1 shows why: util-adjusted TFP was high early and has
since fallen (four-quarter average −0.2% at 2026Q3), consistent with Fernald's recent reading.

## B. Acceleration (low power; 16 post-break quarters)

B1 (mean + slope at 2022Q4, HAC 4): slope c, pp/yr per year: output per hour −0.13 [−0.40, 0.13]
p=0.41; TFP +0.12 [−0.27, 0.51] p=0.61; util-adjusted TFP −0.72 [−1.14, −0.31] p=0.004
(deceleration). MDE at 80% power: 0.40, 0.59, 0.63 pp/yr per year (implies 1.5–2.3 pp/yr of extra
growth by 2026Q3).

B2 (S = four-quarter-average growth minus the same eight quarters earlier, at 2026Q3):
output per hour −1.02 (34th percentile of 289 windows since 1950; 4q avg 2.04 vs 3.06),
TFP −0.44 (43rd), util-adjusted TFP −2.17 (20th). At the matching point of the 1995 episode
(1998Q4): +1.48 (75th), −0.31 (47th), +0.96 (65th). 1995–2004 mean of S: 0.57, 0.49, 0.64.

B3 (slope at each of 8 dates): Bonferroni p = 0.12 (output per hour), 0.10 (TFP), 1e−5
(util-adjusted TFP, negative slopes). Output-per-hour slopes are negative at 6 of 8 dates; the two
positive ones (2024Q1 +0.09, 2024Q3 +0.02) have p > 0.6.

Power (simulation, AR null fitted to 2005–22, 2,000 draws, 10% test): rejection at slope
0/0.25/0.5/1.0/1.5: 0.35/0.39/0.50/0.77/0.95 (output per hour); at mean shift 0/0.25/0.5/1.0/1.5:
0.21/0.23/0.28/0.50/0.75. **The zero column is the size: the asymptotic HAC(4) tests over-reject.**

## Break tests (asymptotic vs post-hoc Monte Carlo, D2)

| Series | Shift t at 2022Q4 | p asympt. | p MC | Bonferroni (8 dates) | p MC family | sup-W 2005– (date) | p asympt. | p MC |
|---|---|---|---|---|---|---|---|---|
| Output per hour | 3.38 | 0.0007 | 0.019 | 0.006 | 0.091 | 11.4 (2022Q4) | 0.013 | 0.10 |
| TFP | 2.88 | 0.004 | 0.024 | 0.015 | 0.084 | 9.7 (2023Q2) | 0.031 | 0.11 |
| Util-adj. TFP | 1.21 | 0.23 | 0.32 | 1.0 | 0.62 | 5.1 (2008Q3) | 0.24 | 0.38 |

sup-W on 1947Q2–T: maxima at 1973Q2 for all three (p 0.14, 0.05, 0.008); the recent shift is not the
largest break in the postwar record. **Reading:** the evidence for a shift vs 2005–22 at the
pre-set date survives the finite-sample correction (p ≈ 0.02), but once the date is treated as
searched over (Bonferroni or sup-W), the finite-sample p-values are about 0.08–0.11.

## E. Full-sample exogenous regressors (no break interactions; primary explanatory spec)

Shift b at 2022Q4 with and without X (n = 86):

| | base | + utilization | + Δ4 unemployment | + capital deepening | + util + Δ4U |
|---|---|---|---|---|---|
| Output per hour | 1.47 [0.81, 2.13] | 1.50 [0.87, 2.13] | 1.10 [0.52, 1.67] | 1.26 [0.60, 1.92] | 1.10 [0.55, 1.65] |
| TFP | 1.20 [0.52, 1.89] | 1.07 [0.35, 1.79] | 1.07 [0.24, 1.90] | — | 0.87 [0.09, 1.65] |

Δ4 unemployment (coefficient +1.10 [0.75, 1.46] on output per hour) absorbs about a quarter of the
output-per-hour shift; utilization absorbs ~10% of the TFP shift alone, ~27% jointly with Δ4U.
No X absorbs the shift fully.

## F. Against published forecasts (descriptive; 10-year averages, not 2023–26 paths)

TFP shift vs 2005–22 +1.17 [0.50, 1.83] lies above Acemoglu (≈0.07), the OECD range (0.25–0.6)
and around/above Aghion–Bunel (0.68); vs 1947–2004 it is +0.01 [−0.58, 0.61]. Util-adjusted TFP:
+0.80 [−0.29, 1.90] vs 2005–22, −0.34 [−1.33, 0.65] vs 1947–2004: every forecast is inside both
intervals. Output per hour +1.37 [0.70, 2.04] vs 2005–22 includes Goldman Sachs' +1.5; vs
1947–2004 +0.38 [−0.17, 0.92] excludes it. Forecast figures still to be checked against sources.

## C. Industries (BLS detailed industries, 151 4-digit, 2022→2025; context, cf. KC Fed 2026)

Sample: 80 manufacturing, 27 retail, 19 wholesale, 25 other; 98 bn hours in 2019. Hours-weighted
mean post growth −0.39%/yr vs +0.74%/yr in 2015–19: these industries did **not** share the
aggregate pickup, so the sample is unrepresentative of where aggregate growth came from.

β, pp/yr per industry-SD of exposure (WLS, HC3), E1 Eloundou human (primary):
C1 +0.62 [−0.49, 1.73] p=0.36; C2 (+ baseline growth, pandemic hours shock) +1.16 [0.44, 1.87]
p=0.008; C3 (vs 2005–19) +0.95 [0.14, 1.76] p=0.055; placebo +0.36 [−0.56, 1.27] p=0.52.
AEI observed: C1 +0.75 [−0.36, 1.87]; C2 +1.42 [0.71, 2.12] p=0.001 (q=0.005); placebo +0.37
[−0.69, 1.44]. Felten and Eloundou GPT-4 similar. Webb AI patents: C1 +1.09 [0.28, 1.90], C2
+0.48 [−0.43, 1.38], placebo −1.12 [−1.45, −0.79] (pre-trend confounded). Unweighted: C1 near
zero for the four LLM/usage measures (0.09–0.31), C2 0.94–1.39, placebo 0.39–0.73 (E1 placebo
+0.64 [0.11, 1.17], p=0.046). MDE for C1/E1: 1.68 pp/yr per SD (above Δ = 0.5). Exposure
measures correlate 0.89–0.95 across industries except Webb (−0.33 to −0.05).
Reading: a positive association appears only after controlling for baseline growth (largely mean
reversion: industries with fast 2015–19 growth slowed), and the unweighted placebo is not clean;
this is weak, confounded evidence and not causal.

## D. Context (descriptive)

D1 capital contributions (alpha × weight × growth), post minus 2005–22: software +0.13 [0.09, 0.16],
R&D +0.13 [0.11, 0.15], structures +0.06, information-processing equipment −0.05 [−0.14, 0.03],
other equipment −0.06. Capital deepening's rise is intellectual property, not computers.
D2 BTOS: businesses using AI in production 3.7% (Sep 2023) → 10.0% (Sep 2025); expecting to in
6 months 6.3% → 14.0%. Low adoption through most of the post window.
Not in repo, not fetched: Census BFS, BDS reallocation rates, JOLTS, BEA detailed fixed assets,
ALFRED vintages of OPHNFB and older Fernald vintages (vintage sensitivity not possible).

## Draft v2 additions (2026-12-05, all post-hoc, after reviews A and B; every result reported)

Code: `prod_calibrated.py`, `prod_v2_checks.py`, `prod_industry_robust.py`, `prod_rps.py` (Paper 18
directory). Paper numbers come from `make_macros.py`; the full tables are in `output/cal_*.csv`,
`v2_*.{csv,json}`, `C_robust_*.csv`, `rps_*.{csv,json}`.

**Calibrated inference** (main null = v1's AR with the pandemic filled; 20,000 draws; three other nulls
agree within a few hundredths):

| | Output per hour | TFP | Util-adj. TFP |
|---|---|---|---|
| Shift vs 2005–22, 90% asy. → cal. | 1.37 [0.70, 2.04] → [0.48, 2.26], p_cal 0.018 | 1.17 → [0.32, 2.01], 0.028 | 0.80 → [−0.58, 2.18], 0.32 |
| Size of nominal-10% tests (shift / slope) | 20% / 36% | 18% / 32% | 19% / 33% |
| Eight-date family, sup-Wald (p_cal) | 0.084, 0.10 | 0.094, 0.12 | 0.62, 0.37 |
| Slope, cal. 90% | −0.13 [−0.66, 0.40], p 0.63 | +0.12 [−0.59, 0.84], 0.74 | −0.72 [−1.49, 0.04], 0.12 |
| Slope without 2023 | +0.07 [−0.30, 0.44] | +0.86 [0.05, 1.66], p 0.087 | +0.06 [−0.45, 0.57] |
| Power at slope 0.25 / 0.4 / 1.0 / 1.7 | 12 / 16 / 43 / 79% | 13 / 17 / 49 / 86% | 12 / 16 / 46 / 83% |
| 80% power at (range over 4 nulls) | 1.7 (1.5–1.7) | 1.6 (1.5–1.6) | 1.6 (1.6–1.7) |
| Shift, 2005–19 benchmark | 1.13 [0.25, 2.01] | 0.93 [0.04, 1.83] | 0.65 [−0.75, 2.06] |
| Shift, post from 2023Q1 | 1.40 [0.46, 2.33] | 1.39 [0.44, 2.35] | 0.88 [−0.66, 2.42] |

v1's power claim (80% at 0.4 for output per hour, 0.6 for TFP; asymptotic 2.487·SE) was wrong; A's
replication (16% at 0.40; 80% at ≈1.71) is reproduced. The "clearly negative" util-adj. TFP slope
has calibrated p 0.12 and comes from 2023.

**Which normal, seam-free, calibrated** (output per hour; BH q over 5 regimes): vs 1947–73 −0.09
[−0.95, 0.78]; vs 1947–2004 +0.38 [−0.37, 1.13] (q 0.63); vs 1973–95 +1.19 [0.27, 2.11] (q 0.11);
vs 1995–2004 −0.21 [−1.08, 0.67]; vs 2005–22 +1.37 [0.45, 2.30] (q 0.11). TFP vs 1947–2004 +0.01
[−0.73, 0.76]. With the regime's own AR for both segments the interval ends move by at most 0.13 for output per hour,
0.20 for TFP (vs 1973–95), 0.36 for util-adj. TFP (vs 1995–2004) and 0.27 for capital deepening (vs 1947–73)
(`alt_*` columns of `cal_which_normal.csv`). Window rank: 66th percentile of 216 four-year windows ending 1951Q1–2004Q4
(72nd of 277 non-pandemic windows to 2022Q3). Windows ending 2020Q3 and 2021Q2: 3.07%, 2.95%; last
non-pandemic window at least as fast ended 2005Q4.

**Accounting**: utilization = 31% of the TFP shift, 25% of Fernald's output-per-hour shift. Bridge:
five assets +0.20, other assets −0.03, hours term −αΔlnH +0.20; total +0.37. Section 7 regressions:
n = 86 (2025Q4 missing; BLS output per hour grew 1.2% that quarter), baselines 1.47 and 1.20.

**Industry robustness** (primary measure, weighted / unweighted): C1 +0.62 / +0.09; C2 +1.16 / +0.98
(identical to post-period growth on exposure + controls); baseline only +1.33 / +0.99; hours shock only
+0.39 / +0.07; C2 without manufacturing +0.99 [−0.12, 2.09] / +0.37; without retail +1.06 / +0.99;
without wholesale +1.31 / +1.11; CR1 by 12 sectors C2 [0.66, 1.66] / [0.47, 1.48], wild cluster p
(unweighted) 0.15 (C1: 0.64). 78% of exposure variance is between sectors. Dropped: 6 industries
ending 2024, 3 ending 2023.

**RPS** (tracker; conversion 1.1/1.4 = 0.786 from BBD): hours saved, all workers, 1.41% (Nov 2024),
2.17% (May 2026), 2.08% (Aug 2026, SE 0.28); implied level gain 1.6–1.7%, 0.44–0.49 pp/yr since
2022Q4, 0.40 pp/yr over Nov 2024–May 2026 (32–36% of the 1.37 shift). Occupations, Aug 2026: adoption
13.5–68.8%, corr. with savings 0.79; adoption carries 48% of the cross-occupation variance in log
savings (74% in May 2026). Survey savings rose while measured four-quarter growth fell about a point.
