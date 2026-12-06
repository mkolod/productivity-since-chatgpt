# Figures for the productivity short paper (presentation only; house style, docs/figure_style.md).
# Usage (from a repo root with the renv library): Rscript <this file> <analysis dir>
source("R/figures/theme_ailabor.R")
suppressPackageStartupMessages({ library(ggdist) })
args <- commandArgs(trailingOnly = TRUE)
base <- if (length(args)) args[1] else "papers/p18_productivity_since_chatgpt/analysis"
inp <- file.path(base, "output"); out <- file.path(base, "figures")
LEVELS <- c(0.5, 0.9, 0.95)
blue <- AIL_OKABE_ITO[["blue"]]; verm <- AIL_OKABE_ITO[["vermillion"]]
add_int <- function(d, est = "est", se = "se") {
  for (l in LEVELS) { z <- qnorm(1 - (1 - l) / 2)
    d[[paste0("lower_", l)]] <- d[[est]] - z * d[[se]]; d[[paste0("upper_", l)]] <- d[[est]] + z * d[[se]] }
  d
}
add_cal <- function(d) {  # calibrated (Monte Carlo) intervals written by prod_calibrated.py
  for (l in LEVELS) { k <- as.character(100 * l)
    d[[paste0("lower_", l)]] <- d[[paste0("lo", k)]]; d[[paste0("upper_", l)]] <- d[[paste0("hi", k)]] }
  d
}
CAL <- read.csv(file.path(inp, "cal_break_slope.csv"))
WC <- read.csv(file.path(inp, "cal_which_normal.csv"))
DELTA <- 0.5
LAB <- c(bls_lp = "Output per hour (BLS)", fernald_dLP = "Output per hour (Fernald)",
         CD = "  Capital deepening", LC = "  Labor composition", dtfp = "  TFP",
         dutil = "    Utilization", dtfp_util = "    Utilization-adjusted TFP")
muted <- function(mode) ail_mix(ail_mode(mode)$ink, ail_mode(mode)$paper, 0.7)

# F1. Growth accounting of the 2022Q4 shift (vs 2005Q1-2022Q3)
A <- CAL[CAL$dgp == "fill" & CAL$stat == "shift" & CAL$series %in% names(LAB), ]
A <- add_cal(A); A$x <- factor(LAB[A$series], levels = rev(LAB))
f1 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(A, blue, mode, horizontal = TRUE, estimate = "est") +
    labs(title = "Where the 2022Q4 shift in productivity growth comes from",
         x = "Shift in growth from 2022Q4 vs 2005Q1–2022Q3, pp per year", y = NULL,
         caption = paste0("Mean-shift regression, HAC(4), pandemic dummies 2020Q2–2021Q4; data to 2026Q3. Grey: ±Δ = 0.5 pp/yr,\n",
                          "fixed in the plan. Intervals 50/90/95%, Monte Carlo calibrated (post-hoc). Fernald components sum to his total.")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank())
}

# F2. Which normal? post-2022Q4 mean minus each regime mean
W <- add_cal(WC)
W$x <- factor(W$regime, levels = rev(c("1947-73", "1947-2004", "1973-95", "1995-2004", "2005-22")))
W$panel <- factor(gsub("^ +", "", LAB[W$series]), levels = gsub("^ +", "", LAB[c("bls_lp", "dtfp", "dtfp_util", "CD")]))
f2 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(W, blue, mode, horizontal = TRUE, estimate = "est") +
    facet_wrap(~panel, ncol = 2) +
    labs(title = "Which normal? Growth since 2022Q4 against earlier regimes",
         x = "Post-2022Q4 mean minus regime mean, pp per year", y = NULL,
         caption = paste0("Separate Newey–West(4) variances for the post and regime means; grey ±Δ = 0.5 pp/yr.\n",
                          "Intervals 50/90/95%, Monte Carlo calibrated (post-hoc).")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank(), panel.spacing = unit(10, "pt"))
}

# F3. B2: 8-quarter change in 4-quarter-average growth, distribution since 1950
D <- read.csv(file.path(inp, "B2_reference_distribution.csv"))
S <- read.csv(file.path(inp, "B2_acceleration_stat.csv"))
nm <- c(bls_lp = "Output per hour (BLS)", dtfp = "TFP", dtfp_util = "Utilization-adjusted TFP")
D$y <- factor(nm[D$series], levels = rev(nm)); S$y <- factor(nm[S$series], levels = rev(nm))
f3 <- function(mode) {
  ggplot(D, aes(x = S, y = y)) +
    stat_dots(quantiles = 50, fill = ail_mix(ail_col(blue, mode), ail_mode(mode)$paper, 0.45),
              colour = NA, height = 0.85) +
    geom_point(data = S, aes(x = S_last, y = y), shape = 23, size = 2.6, fill = ail_col(verm, mode),
               colour = ail_mode(mode)$ink, inherit.aes = FALSE, position = position_nudge(y = -0.08)) +
    geom_point(data = S, aes(x = S_1995_match, y = y), shape = 24, size = 2.4, fill = ail_mode(mode)$paper,
               colour = ail_mode(mode)$ink, inherit.aes = FALSE, position = position_nudge(y = -0.08)) +
    geom_vline(xintercept = 0, colour = ail_mix(ail_mode(mode)$ink, ail_mode(mode)$paper, 0.5)) +
    labs(title = "Is growth accelerating? Not on this measure",
         x = "Four-quarter-average growth now minus eight quarters earlier, pp per year", y = NULL,
         caption = paste0("Dots: 50 quantiles of the statistic, 1950Q1–2026Q3, windows touching 2020Q2–2021Q4 excluded.\n",
                          "Diamond: 2026Q3. Triangle: same point of the 1995 episode (1998Q4).")) +
    theme_ailabor(mode)
}

# F4. Industry coefficients across exposure measures and specifications
C <- read.csv(file.path(inp, "C_industry_regressions.csv")); C <- C[C$weighted == "True" | C$weighted == TRUE, ]
C <- add_int(C)
ml <- c(E1_eloundou_human = "Eloundou (human)", E2_aei_observed = "AEI observed", E3_felten_aioe = "Felten AIOE",
        E4_webb_ai = "Webb AI patents", E5_eloundou_gpt4 = "Eloundou (GPT-4)")
sl <- c(C1 = "vs growth 2014→2019", C2 = "vs growth 2014→2019, with controls", C3 = "vs growth 2004→2019, with controls", placebo = "Placebo (pre-period)")
C$x <- factor(ml[C$measure], levels = rev(ml)); C$panel <- factor(sl[C$spec], levels = sl)
f4 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(C, blue, mode, horizontal = TRUE, estimate = "est") + facet_wrap(~panel, ncol = 2) +
    labs(title = "Industry productivity growth and AI exposure",
         x = "pp/yr of labor-productivity growth per industry-SD of exposure", y = NULL,
         caption = paste0("151 4-digit industries, mostly manufacturing and trade (BLS detailed industries, 2022→2025), WLS by 2019 hours, HC3.\n",
                          "Grey ±Δ = 0.5 pp/yr per SD, fixed in the plan. Intervals 50/90/95%. Descriptive association only.")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank(), panel.spacing = unit(10, "pt"))
}

# F5. Our calibrated intervals beside published forecasts and the survey-based bottom-up figure
pick <- function(s, r, lab) { z <- WC[WC$series == s & WC$regime == r, ]; z$lab <- lab; z }
ours <- add_cal(rbind(pick("bls_lp", "2005-22", "Output per hour vs 2005–22"),
                      pick("bls_lp", "1947-2004", "Output per hour vs 1947–2004"),
                      pick("dtfp", "2005-22", "TFP vs 2005–22"), pick("dtfp", "1947-2004", "TFP vs 1947–2004"),
                      pick("dtfp_util", "2005-22", "Util.-adj. TFP vs 2005–22"),
                      pick("dtfp_util", "1947-2004", "Util.-adj. TFP vs 1947–2004")))
Fc <- read.csv(file.path(inp, "F_forecasts_v2.csv"))
rps <- jsonlite::fromJSON(file.path(inp, "rps_summary.json"))
v3 <- jsonlite::fromJSON(file.path(inp, "v3_checks.json"))  # v3: range over both clocks and endpoints
fc <- data.frame(lab = c("Acemoglu 2025: TFP, upper bound", "OECD 2024: TFP, scenario range",
                         "Aghion–Bunel 2024: TFP, median", "Goldman Sachs 2023: LP, scenario",
                         "Survey bottom-up (RPS): LP, our estimate"),
                 lo = c(Fc$lo, v3$range_lo),
                 hi = c(Fc$hi, v3$range_hi))
nr <- nrow(ours) + nrow(fc)
ours$x <- nr:(nr - nrow(ours) + 1); fc$x <- nrow(fc):1
f5 <- function(mode) {
  m <- ail_mode(mode); fc_col <- ail_col(verm, mode)
  ggplot() +
    geom_vline(xintercept = 0, colour = ail_mix(m$ink, m$paper, 0.5)) +
    geom_hline(yintercept = nrow(fc) + 0.5, colour = ail_mix(m$ink, m$paper, 0.75), linewidth = ail_lw(0.5)) +
    ail_pointintervals(ours, blue, mode, horizontal = TRUE, estimate = "est") +
    geom_linerange(data = fc, aes(y = x, xmin = lo, xmax = hi), colour = fc_col, linewidth = ail_lw(3)) +
    geom_point(data = fc, aes(y = x, x = (lo + hi) / 2), shape = 23, size = 2, fill = fc_col, colour = fc_col) +
    scale_y_continuous(breaks = c(ours$x, fc$x), labels = c(ours$lab, fc$lab)) +
    labs(title = "Measured shifts beside published AI forecasts",
         x = "pp per year", y = NULL,
         caption = paste0("Blue: measured post-2022Q4 differences, calibrated 50/90/95% intervals (four-year realized differences).\n",
                          "Red: forecasts of AI's annual contribution over about ten years, and the survey-based bottom-up range.\n",
                          "Different estimands: the comparison is one of scale, not a test.")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank())
}

# F6. Context: capital contributions by asset type, and BTOS AI use
K <- read.csv(file.path(inp, "D1_capital_by_asset.csv")); K <- add_int(K[K$kind == "contribution", ])
al <- c(info_processing_equip = "Information-processing equipment", software = "Software", r_and_d = "R&D",
        other_equip = "Other equipment", struct = "Structures")
K$x <- factor(al[K$asset], levels = rev(al))
f6 <- function(mode) {
  ggplot() + geom_vline(xintercept = 0, colour = ail_mix(ail_mode(mode)$ink, ail_mode(mode)$paper, 0.5)) +
    ail_pointintervals(K, blue, mode, horizontal = TRUE, estimate = "est") +
    labs(title = "Capital-input contributions by asset: post-2022Q4 minus 2005–22",
         x = "Change in contribution (alpha × asset weight × capital growth), pp per year", y = NULL,
         caption = "Fernald capital-input details; same mean-shift design, descriptive. Intervals 50/90/95%.") +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank())
}
B <- read.csv(file.path(inp, "D2_btos_ai_use.csv")); B$ref_end <- as.Date(B$ref_end)
B$lab <- ifelse(B$series == "uses_ai_now", "Uses AI now", "Expects to in 6 months")
f7 <- function(mode) {
  last <- B[ave(as.numeric(B$ref_end), B$series, FUN = max) == as.numeric(B$ref_end), ]
  ggplot(B, aes(ref_end, pct, colour = lab)) + geom_line(linewidth = ail_lw(0.9)) +
    scale_colour_manual(values = c("Uses AI now" = ail_col(blue, mode), "Expects to in 6 months" = ail_col(verm, mode)), guide = "none") +
    geom_text(data = last, aes(label = lab), hjust = 0, nudge_x = 15, size = 8, size.unit = "pt", family = ail_font()) +
    scale_x_date(expand = expansion(mult = c(0.02, 0.35))) +
    labs(title = "Share of US businesses using AI to produce goods or services",
         x = NULL, y = "% of businesses",
         caption = "Census BTOS, AI Core Questions (original wording), biweekly reference periods, Sep 2023–Sep 2025.") +
    theme_ailabor(mode)
}

# F8 (occupation scatter) removed in draft v3: the paper no longer reproduces per-occupation survey values.

# F9a/F9b (v4.1). Quarterly growth (thin, light) and the boosted HP trend (thick, same hue), with the break
# model's regime means as a thin dashed dark-grey step; NBER recessions shaded, pandemic dummy quarters as a bar at the top; explanation in the LaTeX caption. One figure per series.
FQ <- read.csv(file.path(inp, "filters_quarterly.csv"))
FQ$date <- as.Date(paste0(substr(FQ$quarter, 1, 4), "-", (as.integer(substr(FQ$quarter, 6, 6)) - 1) * 3 + 2, "-15"))
f9 <- function(series, hue, title) function(mode) {
  m <- ail_mode(mode); d <- FQ[FQ$series == series, ]
  deep <- ail_col(hue, mode); light <- ail_mix(deep, m$paper, 0.45)
  L <- rbind(data.frame(date = d$date, v = d$bhp, k = "Boosted HP trend"),
             data.frame(date = d$date, v = d$step, k = "Break model: regime means"))
  L$k <- factor(L$k, levels = unique(L$k))
  ggplot() +
    annotate("rect", xmin = as.Date(c("2001-03-01", "2007-12-01", "2020-02-01")),
             xmax = as.Date(c("2001-11-30", "2009-06-30", "2020-04-30")), ymin = -Inf, ymax = Inf,
             fill = ail_mix(m$ink, m$paper, 0.14)) +  # NBER recessions (peak to trough months)
    annotate("rect", xmin = as.Date("2020-04-01"), xmax = as.Date("2021-12-31"), ymin = 9.1, ymax = 10,
             fill = ail_mix(m$ink, m$paper, 0.45)) +  # pandemic dummy quarters 2020Q2-2021Q4
    annotate("text", x = as.Date("2019-10-01"), y = 9.55, label = "pandemic dummies", hjust = 1,
             size = 2.9, colour = ail_mix(m$ink, m$paper, 0.75)) +
    geom_hline(yintercept = 0, colour = ail_mix(m$ink, m$paper, 0.5), linewidth = ail_lw(0.4)) +
    geom_line(data = d, aes(date, g), colour = light, linewidth = ail_lw(0.45)) +
    geom_line(data = L, aes(date, v, colour = k, linetype = k, linewidth = k), na.rm = TRUE) +
    scale_colour_manual(values = setNames(c(deep, ail_mix(m$ink, m$paper, 0.8)), levels(L$k)), name = NULL) +
    scale_linetype_manual(values = setNames(c("solid", "22"), levels(L$k)), name = NULL) +
    scale_linewidth_manual(values = setNames(c(ail_lw(1.4), ail_lw(0.6)), levels(L$k)), name = NULL) +
    coord_cartesian(ylim = c(-6, 10)) +
    labs(title = title, x = NULL, y = "% per year (annualized quarterly log change)") +
    theme_ailabor(mode) + theme(legend.position = "bottom")
}
f9a <- f9("bls_lp", blue, "Output per hour: quarterly growth, boosted HP trend and the break model")
f9b <- f9("dtfp", verm, "TFP: quarterly growth, boosted HP trend and the break model")

figs <- list(prod_f1_growth_accounting = list(f1, 4), prod_f2_which_normal = list(f2, 4.6),
             prod_f3_acceleration = list(f3, 3.6), prod_f4_industry = list(f4, 4.8),
             prod_f5_forecasts = list(f5, 4.6), prod_f6_capital_assets = list(f6, 3.4),
             prod_f7_btos = list(f7, 3.4), prod_f9a_filters_lp = list(f9a, 3.6), prod_f9b_filters_tfp = list(f9b, 3.6))
for (nmf in names(figs)) ail_save(figs[[nmf]][[1]], nmf, out, height = figs[[nmf]][[2]])
cat("ok\n")
