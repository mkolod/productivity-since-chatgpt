# Version 8.6: extended break-date search, design note

This note was committed before the search was run, in the author's working repository; this public copy was added with
version 8.6. Review and planning notes it relies on are not shipped.

Written 2026-12-17, before any extended search was run on the data. Author decisions of 2026-12-17:
the break date is chosen by the data; one search over 2008Q3-2025Q4 selects it; a separate
end-of-sample test covers 2026 and cannot select a date; the date selected for output per hour is used
for every growth-accounting component and regime comparison, with TFP at its own selected date beside it.

## 1. What had been seen when this was written
This is not a blind design. Known: the v8.5 searches (sup-Wald over 2008Q3-2023Q2 selects 2022Q4 for
output per hour, calibrated p 0.073, and 2023Q2 for TFP, 0.12; eight dates 2022Q4-2024Q3, 0.066 and
0.094; utilization-adjusted TFP selects 2008Q3, 0.37), the fixed-date tests at 2022Q4, the growth series
to 2026Q3, and the report of Legate-Yang et al. (15 Dec 2026), which dates a cross-industry break to
2025Q1. Not seen: any sup-Wald statistic for 2023Q3-2025Q4, any statistic for 2024Q4-2025Q4, any
end-of-sample test, and any result on the new Fernald vintage. The extension is exploratory.

## 2. Data
Output per hour: BLS PRS85006093, pull of 9 Dec 2026 (unchanged). TFP and components: Fernald, the
vintage posted 11 Dec 2026. Every v8.5 TFP statistic is also recomputed on the new vintage with v8.5
code, so the vintage effect is separate from the design effect.

## 3. Primary search
- Model: equation (1) of the paper, growth on a constant, post(c) = 1{t >= c} and the seven pandemic
  dummies, 2005Q1-2026Q3 (87 quarters), Newey-West with 4 lags.
- Candidates c: 2008Q3 (the v8.5 start, 15% trimming) to 2025Q4, 70 quarters. The last candidate leaves
  4 post-break quarters.
- Candidates 2020Q2-2022Q1 give the same fit, because the dummies absorb the quarters between them. They
  count as one candidate; if it is selected, the paper reports the whole interval.
- Statistic: W(c), the squared Newey-West t of post(c).

**Rule for late candidates.** With few post-break quarters the Newey-West variance is biased down and
W(c) has a heavier null distribution, so its maximum can drift to the end of the sample by chance.
The primary statistic is fixed by this rule, applied to simulated no-break data only:
- S1: max over c of W(c).
- S2: min over c of p(c), where p(c) is the share of simulated |t(c)| at or above the observed |t(c)|
  for that same candidate, so every date has equal size.
- Under the main null, compute how often S1 selects one of the ten candidates 2023Q3-2025Q4. They are
  14.3% of the 70 dates. If S1 selects them in more than 28.6% of draws (twice their share), S2 is
  primary; otherwise S1 is. The rule is judged on
  the output-per-hour null, the headline series, and the same statistic is then used for every series
  (shares for the other series are reported). Both are reported on the data either way.

The primary statistic's selected date is the paper's break date. Its family-wise calibrated p is the
paper's primary p.

## 4. Calibration
- 20,000 draws per null, simulated as in v8.5. Main null: the v8.5 "fill" autoregression. Sensitivity:
  the three other v8.5 nulls, and a new "full" null fitted to 2005Q1-2026Q3 with the pandemic quarters
  filled, because the v8.5 nulls are fitted through 2022Q3 and so lean on that date.
- Under S2 the p(c) of simulated draws use ranks within the same draws.
- Seed: 20261217 + 1000*series + null index.

## 5. What is reported, whatever it shows
For output per hour, TFP, utilization-adjusted TFP and Fernald's output per hour:
1. the selected date and family-wise p under S1 and S2, for all five nulls;
2. the whole path of W(c) and p(c);
3. the shift at the selected date with an interval that is simultaneous over all candidates (primary)
   and the pointwise calibrated interval (secondary);
4. date uncertainty: 20,000 draws of the main null plus the estimated shift at the selected date,
   re-searched; the smallest set of dates holding 90% of the selections;
5. the fixed-date test at 2022Q4, the v8.5 sup-Wald window and the eight dates, as secondary rows;
6. the statistic at 2025Q1, the report's date, labeled as prompted by the report;
7. power: how often the search rejects at 10% and lands within two quarters of the truth for shifts of
   1.5, 2.0 and 3.0 points at 2022Q4 and at 2025Q1 (simulated data).

## 6. End-of-sample test (2026 only; cannot select a date)
Fit the model with the selected break through 2025Q4. For the last m quarters, m = 1, 2, 3, take the
absolute mean of the out-of-sample residuals over the pre-tail residual standard deviation. Calibrate
each by simulation from the same nulls with the break re-estimated at the fixed selected date, and
correct for the three values of m by min-p. This follows the idea of end-of-sample instability tests; the candidate citation,
Andrews (2003), is NOT VERIFIED (the publisher's page returned 403 on 2026-12-17) and is not cited
until the author supplies it. The statistic here is our own simulated version, not his S statistic.

## 7. Decision rules
- The selected date governs. If output per hour selects a date other than 2022Q4, every table, figure
  and sentence moves to that date, and the author sees the result before any text is sent out.
- If the family-wise p is above 0.10, the paper says the search does not establish a shift at the 10%
  level, and still reports the estimate at the selected date.
- If S1 and S2 select different dates, the primary one governs and the paper states the disagreement.
- No change to candidates, statistics, nulls or lags after the data run. A coding error is fixed,
  logged in DECISIONS.md and reported with both results.

## 8. Order of work
Commit this note; write code and unit tests on simulated data; run the simulation stage and commit the
S1/S2 choice; only then run the data stage.

## Addendum, 2026-12-17, after the run
- Section 3's sentence on which series decides the S1/S2 rule was added shortly after the first commit, before any
  simulation was run.
- Ties in S2 (a p at the simulation floor) go to the largest |t| relative to that candidate's 99% null quantile. This was
  in the code but not in this note; it affects simulated draws only, not the observed selections.
- Andrews (2003) has been verified from the author's copy: Econometrica 71(6), 1661-1694. It is cited for the problem, not
  for our statistic.
