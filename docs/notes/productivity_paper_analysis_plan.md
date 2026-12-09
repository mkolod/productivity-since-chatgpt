# Analysis plan: "US productivity since ChatGPT: a return to normal, not (yet) an AI boom?"

Written 2026-12-05, before any result below sections A–D was computed. Committed before the one
approved download (BLS ip) and before any new estimate. **Everything in this paper is exploratory.**
The headline break findings (section 0) were seen before this plan was written, so nothing here is
a confirmatory test; the plan only fixes the *next* computations so that they are not chosen after
seeing their own results. Deviations from this plan will be logged in
`docs/notes/productivity_paper_results.md` (section "Deviations") and labeled where they are reported.

## 0. What was already seen (not re-decided here)

Data: BLS PRS85006093 (nonfarm business output per hour, `data/raw/bls_productivity/2026-11-29/pr.data.1.AllData`)
and Fernald's quarterly TFP file (vintage produced 2026-11-06, through 2026Q3;
`data/raw/sffed_tfp/2026-11-12/quarterly_tfp.xlsx`). Growth g<sub>t</sub> = 400·Δln(level), % per year (annual rate).

Break design ("the design" below): OLS of g<sub>t</sub> on a constant, post<sub>t</sub> = 1{t ≥ 2022Q4}, and
one dummy per quarter 2020Q2–2021Q4 (pandemic); sample 2005Q1 to the last quarter; Newey–West HAC
with 4 lags. Seen results: output per hour +1.37 pp/yr [90%: 0.70, 2.04]; TFP +1.17 [0.50, 1.83];
Bonferroni over 8 break dates 2022Q4–2024Q3, p = 0.006 and 0.015; against 1947–2004 the shift is
small and imprecise, and post-2022Q4 growth is below the 1995–2004 rates; growth rates are I(0)
(ADF/KPSS), log levels I(1). Scripts: earlier exploratory scripts (not shipped) (exploratory, brought into
this branch unchanged).

Reporting rules: changes in pp/yr with the base level stated; estimates with
90% intervals and continuous p-values (raw, and adjusted where a family is named); no
"significant/insignificant" verdicts. Pre-set margins of economic interest (Δ, marked on figures):
**Δ<sub>agg</sub> = 0.5 pp/yr** for aggregate growth shifts (about one third of 2005–2019 output-per-hour
growth of roughly 1.5%/yr, a change that would matter for any 2030 projection) and
**Δ<sub>ind</sub> = 0.5 pp/yr per one industry-level SD of exposure** for section C.

HAC check (all time-series regressions): besides 4 lags (primary, kept for comparability with what
was seen), Newey–West with S = ⌈1.3√T⌉ lags (Lazarus–Lewis–Stock–Watson 2018 bandwidth, normal
critical values) is reported in a robustness column. No other variants.

## A. Growth accounting of the shift

Source: Fernald quarterly sheet, columns dY, dhours, dLP, dk, dLQ, alpha, dtfp, dutil, dtfp_util
(all 400·Δln). Fernald's output is business-sector output (average of product and income sides),
so dLP differs from BLS PRS85006093; both are reported, and the decomposition uses Fernald's dLP.

Components, each quarter:
- capital deepening CD<sub>t</sub> = alpha<sub>t</sub>·(dk<sub>t</sub> − dhours<sub>t</sub>)
- labor composition LC<sub>t</sub> = (1 − alpha<sub>t</sub>)·dLQ<sub>t</sub>
- TFP dtfp<sub>t</sub>; split further as dtfp<sub>t</sub> = dutil<sub>t</sub> + dtfp_util<sub>t</sub>

Identity checks (run and reported before any regression; tolerance 0.01 pp/yr per quarter, max
absolute residual reported): (i) dLP = dY − dhours; (ii) dLP = CD + LC + dtfp;
(iii) dtfp = dutil + dtfp_util. If (ii) or (iii) fails beyond tolerance, the residual is reported
as its own component ("residual") and the failure is logged; nothing is rescaled.

Estimation: each component, and dLP, through the design (same sample, dummies, HAC). OLS is linear,
so the component shifts sum to the dLP shift exactly (shown in the table as a check). Report for
each: pre mean (2005Q1–2022Q3, ex-pandemic dummies), shift, 90% interval, p; the share of the dLP
shift each component accounts for (point estimate only). Also BLS PRS85006093 through the design
for comparison. Same table repeated with 1995Q1–2004Q4 and 1947Q2–2004Q4 component means
(descriptive, no test), so the reader sees whether the post-2022Q4 mix resembles 1995–2004.

## B. Acceleration (H0: no change in the slope of growth)

Series: BLS output per hour (PRS85006093), Fernald dtfp and dtfp_util.

**B1. Joint mean + slope break at 2022Q4.** g<sub>t</sub> = a + b·post<sub>t</sub> + c·post<sub>t</sub>·(τ<sub>t</sub>/4) + pandemic dummies + e<sub>t</sub>,
τ<sub>t</sub> = quarters since 2022Q4 (0 in 2022Q4), so c is the change in growth per year of
post-period time (pp/yr per year). Sample 2005Q1–last; HAC 4 lags (and the S-lag check). Report b, c,
90% intervals, p for c (the test of H0), and the fitted growth at 2022Q4 and at the last quarter.

**B2. Change in four-quarter-average growth.** a<sub>t</sub> = mean(g<sub>t−3</sub>, …, g<sub>t</sub>);
S<sub>t</sub> = a<sub>t</sub> − a<sub>t−8</sub> (8-quarter change in 4-quarter-average growth).
- Current value: S<sub>T</sub> at the last quarter T.
- 1995 episode at the matching point: S at 1995Q1 + k, where k = number of quarters from 2022Q4 to T
  (k = 15 if T = 2026Q3, i.e. 1998Q4). Also S averaged over 1995Q1–2004Q4 and its min–max.
- Reference distribution: S<sub>t</sub> for every t from 1950Q1 to T, excluding any t whose two
  averaging windows (t−11 … t) contain a quarter in 2020Q2–2021Q4. Report the percentile of S<sub>T</sub>
  in that distribution and the percentile of the 1995 matching value. Descriptive (overlapping
  windows; no p-value claimed).

**B3. Bonferroni over break dates.** B1 re-estimated with the break at each of the 8 dates
2022Q4–2024Q3 (same family as before); report c, raw p, and Bonferroni p = min(1, 8·min p).

**Power.** For B1, the minimum detectable slope at 80% power for a two-sided 10% test,
MDE = (1.645 + 0.842)·SE(ĉ), using the estimated HAC SE (a design-based approximation, not
"observed power"); translated into the extra growth it implies at T. State plainly that with
~12–16 post quarters, a slope of the size that a gradual AI diffusion would plausibly produce in
the first years is below the MDE unless the MDE turns out small.

## C. Industry test

**Data.** BLS labor productivity for detailed industries (ip time-series database,
download.bls.gov/pub/time.series/ip/, the one approved download; contact-email User-Agent;
sha256 + provenance). Measure: the annual output-per-hour index for each industry (all-workers
basis; the "employees" basis only if all-workers is not published for that industry, flagged).
Growth = 100·Δln(index) per year.

**Windows** (annual data). Post: average annual growth from 2022 to E, where E is the latest
year with output per hour published for at least 80% of matched industries (else E − 1); 2022 is a
base year, so post years are 2023…E. Baselines: 2014→2019 ("2015–2019") and 2004→2019 ("2005–2019").
Outcome Y1<sub>i</sub> = post − 2015–19 baseline; Y2<sub>i</sub> = post − 2005–19 baseline.
Placebo outcome P<sub>i</sub> = (2014→2019) − (2004→2014).

**Exposure** (occupation level, from data already in the repo; earlier exposure pipeline):
- E1 (primary): Eloundou et al. human-rated β (`eloundou_human_beta`, the earlier study's OCC2010 file).
- E2: Anthropic Economic Index observed exposure (`data/raw/aei/.../labor_market_impacts_job_exposure.csv`,
  SOC 2018 detailed → OCC2010 with the earlier study's `soc_to_occ2010`, unweighted mean over SOC codes).
- E3: Felten–Raj–Seamans AIOE (`aioe`). E4: Webb AI patent exposure (`webb_pct_ai`; licence: cite
  Webb 2019, never upload raw scores; only derived industry coefficients are committed).
- E5: Eloundou GPT-4-rated β (`eloundou_gpt4_beta`).
Each standardized across occupations with OEWS May 2021 weights (the earlier study's `exposure_occ`).

**Industry mapping.** OEWS May 2019 national 4-digit industry staffing
(`data/raw/oews_2019_ind/.../oesm19in4.zip`, already in the repo) with the earlier study's `oews_staffing`
(bridged 2017/2022 NAICS units, broad-group fallback for hybrid SOC codes): E<sub>u</sub> =
Σ<sub>o</sub> s<sub>uo</sub> e<sub>o</sub>. An ip industry is matched when its NAICS code is a 4-digit code (or a
list of 4-digit codes) that falls in a an earlier study unit; an ip industry spanning several units takes their
employment-weighted mean; several ip industries in one unit each take the unit's exposure. 3-, 5- and
6-digit ip industries are not used (no double counting). Coverage (industries, 2019 employment
share) is reported.

**Specification** (fixed): WLS of Y1 on standardized E (scaled per one industry-level SD,
employment-weighted across the matched industries), weights = industry hours (or employment if
hours unpublished) in 2019 from the ip file; HC3 standard errors (cross-section, n < 250).
- C1: Y1 on E (no controls). C2: Y1 on E + baseline growth (2014→2019) + pandemic shock
  (Δln hours 2019→2020). C3: Y2 on E + controls of C2 with the 2004→2019 baseline.
- Unweighted versions of C1–C3 (robustness column).
- Placebo P: P on E, weights and SEs as C1.
- Every exposure measure E1–E5 in every specification; BH q-values over the five measures within
  each specification (exploratory family). Reported: β (pp/yr per industry-SD of exposure), 90%
  interval, p, q, n.
- Power: MDE = 2.487·SE(β̂) for C1 with E1, compared with Δ<sub>ind</sub>.
- Interpretation limits stated in advance: industries with output-per-hour data are a subset
  (heavy on manufacturing and trade, light on professional services, where exposure is highest);
  exposure is a shift-share built from 2019 staffing, not randomly assigned; this is a descriptive
  association, not a causal effect.

If the ip file turns out not to be matchable to OEWS units for at least 40 industries, C is reported
as not run and the reason logged.

## D. Explanatory context (descriptive only; no causal claims)

From data already in the repo:
- D1. Capital input growth by asset type (Fernald "Capital-input-details": information-processing
  equipment, software, R&D, other equipment, structures), pre (2005Q1–2022Q3) vs post means with the
  design (intervals shown, labeled descriptive), and income-share-weighted contributions.
- D2. Business AI use rate (Census BTOS AI Core Questions, `data/raw/btos_ai/2026-11-05/`), plotted
  over its whole span; no regression.
- D3. Labor composition (dLQ) is already in A.
Not in the repo, so listed and **not fetched**: Census Business Formation Statistics (business
applications), Business Dynamics Statistics (reallocation rates), BLS JOLTS quit/hire rates, BEA
fixed assets by type (detailed). They are named in the results note as possible additions only.

## Figures (presentation only)

House style where available (R ggplot via `ail_save`); otherwise a logged deviation.
F1 growth-accounting shifts with 90% intervals and the Δ<sub>agg</sub> margin; F2 B2 distribution with
current and 1995 matching values; F3 industry scatter (E1) with WLS fit and 90% band, and a
coefficient plot over E1–E5 × C1–C3 + placebo with Δ<sub>ind</sub>; F4 D1/D2 context.

## Disclosure (to appear in the paper)

The 2022Q4 mean-shift design and a Kalman trend ramp were set before results; the Bonferroni family,
the 1947–2004 and 1995–2004 comparisons, and this whole plan (A–D) were written after the headline
shift was seen. All results of this plan are reported, including null and adverse ones. No
specification search.

## Amendment 1 (2026-12-05, before any new result was computed)

Logged after the plan commit and before any estimate of sections A–E. Sources: an author note on
break interactions, and the prior-art notes an internal review note (not shipped)
(sections 1–3). Still exploratory throughout.

**1a. Data deviation (C).** The approved scripted pull of the BLS ip database returned HTTP 403
(index and `ip.txt`, project User-Agent with a contact email, 2026-12-05). Per the rule, no other
route was tried. The repo already holds the same BLS data as the author's manual browser download
`data/raw/manual/labor-productivity-detailed-industries.xlsx` (BLS "Annual labor productivity
and costs: detailed industries", released 2026-09-24; provenance line `bls_productivity_detailed`,
sha256 9c121392…). Section C uses its MachineReadable sheet (Basis "All workers", Measure "Labor
productivity" index, and "Hours worked" for weights and the pandemic shock). Nothing else changes in C.

**1b. Primary contribution: "which normal?" test (new section W).** For each of: BLS output per
hour; Fernald dLP, dtfp, dtfp_util, dutil; and the components CD and LC of section A: the
post-2022Q4 mean against each regime: 1947–73 (1947Q2–1972Q4), 1947–2004 (1947Q2–2004Q4),
1973–95 (1973Q1–1994Q4), 1995–2004 (1995Q1–2004Q4), 2005–22 (2005Q1–2022Q3, with the pandemic
dummies). Regression on the pooled regime + post sample: constant + post dummy (+ pandemic dummies
for the 2005–22 regime only); HAC 4 lags (S-lag check). Report regime mean, post mean, difference,
90% interval, p, and BH q over the five regimes within each series. Reading aid (no verdict): whether
the 90% interval lies inside ±Δ<sub>agg</sub>.

**1c. Andrews sup-Wald (new, beside B3's Bonferroni).** Mean shift at an unknown date, 15% trimming,
sample 2005Q1–T, pandemic dummies, HAC 4; for BLS output per hour, dtfp, dtfp_util. Report sup-W,
its date, the Wald at 2022Q4, and the asymptotic p-value from a simulation of
sup<sub>r∈[0.15,0.85]</sub> B(r)²/(r(1−r)) (Brownian bridge, 20,000 draws, 2,000-step grid, seed 20261205);
Andrews (1993) critical values quoted beside it. Secondary: the same on 1947Q2–T.

**1d. Against published forecasts (new section F).** Table and figure placing the 90% intervals of
the TFP and util-adjusted TFP shifts (vs 2005–22, and vs 1947–2004) beside TFP-growth forecasts:
Acemoglu (2025) ≤ 0.7% cumulative over 10 years (≈ 0.07 pp/yr); Aghion & Bunel (2024) median
0.68 pp/yr; Filippucci, Gal & Schief (OECD 2024) 0.25–0.6 pp/yr; and the output-per-hour shift
beside Briggs & Kodnani (Goldman Sachs 2023) +1.5 pp/yr over 10 years. Figures as in the notes; to
be checked against the sources before the paper. Stated limit: these are 10-year averages, not
2023–26 paths (GS assumed no boost before 2027), so the comparison is descriptive.

**1e. A and C become replication/context.** The decomposition replicates Fernald (Nov 2026 slides;
utilization explains the measured-TFP pickup); the industry test sits beside Çakır Melek & Miller
(KC Fed 2026), Hobijn et al. (Chicago Fed 2025), Leukhina & Bass (St. Louis Fed 2025) and Dao &
Platzer (IMF 2024). Both are run as planned and cited; neither is a headline.

**1f. Vintages.** The repo holds one vintage of each series: Fernald produced 2026-11-06 (two pulls,
identical sha256), BLS pr pulled 2026-11-29, BLS detailed industries released 2026-09-24. No
vintage sensitivity is possible without new downloads (ALFRED OPHNFB vintages; older Fernald
files); listed, not fetched. The paper states this as a limit (the Cleveland Fed regime result
flipped with the Nov-2024 revision).

**1g. Explanatory variables: full-sample exogenous regressors, no break interactions (author
note).** Primary explanatory specification (new section E): the design plus X<sub>t</sub> entered over the
WHOLE sample (2005Q1–T), no X × post terms; the question is whether X absorbs the 2022Q4 shift,
read from b with and without X (both reported, with intervals). Dependent series: BLS output per
hour and dtfp. X candidates from the repo: (i) Fernald's utilization dutil<sub>t</sub>; (ii) the
four-quarter change in the unemployment rate (Fernald & Li 2022), unemployment rate = 1 − CE16OV/CLF16OV
from `fred_us` (quarterly means of monthly values; if not through T, `alfred_unrate`, latest
vintage); (iii) capital deepening CD<sub>t</sub> (for output per hour only). Each alone, then (i)+(ii) jointly.
No other X. D stays descriptive.

**1h. B1 kept, labeled low-power.** The slope-break test is reported with the effective post-break
n (number of post-2022Q4 quarters) and explicitly labeled low-power/few post-break points. Fixed
power calculation (replaces the MDE-only line): (i) analytic MDE = 2.487·SE(ĉ); (ii) simulation:
AR(p), p ≤ 4 by AIC, fitted to 2005Q1–2022Q3 growth with pandemic quarters removed (the AR is
fitted on the series with pandemic quarters set to the pre-period mean); 2,000 series of length
equal to the actual sample, with a post-2022Q4 ramp of slope c* ∈ {0, 0.25, 0.5, 1.0, 1.5}
pp/yr per year added; rejection rate of the B1 test at the 10% level (two-sided); seed 20261205.
Same simulation gives the power of the mean-shift test for shifts of {0.25, 0.5, 1.0, 1.5} pp/yr.
