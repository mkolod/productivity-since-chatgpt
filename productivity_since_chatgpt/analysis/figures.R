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
DELTA <- 0.5
LAB <- c(bls_lp = "Output per hour (BLS)", fernald_dLP = "Output per hour (Fernald)",
         CD = "  Capital deepening", LC = "  Labor composition", dtfp = "  TFP",
         dutil = "    Utilization", dtfp_util = "    Utilization-adjusted TFP")
muted <- function(mode) ail_mix(ail_mode(mode)$ink, ail_mode(mode)$paper, 0.7)

# F1. Growth accounting of the 2022Q4 shift (vs 2005Q1-2022Q3)
A <- read.csv(file.path(inp, "A_growth_accounting.csv")); A <- A[A$hac == "hac4", ]
A <- add_int(A); A$x <- factor(LAB[A$series], levels = rev(LAB))
f1 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(A, blue, mode, horizontal = TRUE, estimate = "est") +
    labs(title = "Where the 2022Q4 shift in productivity growth comes from",
         x = "Shift in growth from 2022Q4 vs 2005Q1–2022Q3, pp per year", y = NULL,
         caption = paste0("Mean-shift regression, HAC(4), pandemic dummies 2020Q2–2021Q4; data to 2026Q3. Grey: ±Δ = 0.5 pp/yr,\n",
                          "fixed in the plan. Intervals 50/90/95% (asymptotic; finite-sample check in the results note). Fernald components sum to his total.")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank())
}

# F2. Which normal? post-2022Q4 mean minus each regime mean
W <- read.csv(file.path(inp, "W_which_normal.csv"))
W <- W[W$hac == "hac4" & W$series %in% c("bls_lp", "dtfp", "dtfp_util", "CD"), ]
W <- add_int(W)
W$x <- factor(W$regime, levels = rev(c("1947-73", "1947-2004", "1973-95", "1995-2004", "2005-22")))
W$panel <- factor(gsub("^ +", "", LAB[W$series]), levels = gsub("^ +", "", LAB[c("bls_lp", "dtfp", "dtfp_util", "CD")]))
f2 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(W, blue, mode, horizontal = TRUE, estimate = "est") +
    facet_wrap(~panel, ncol = 2) +
    labs(title = "Which normal? Growth since 2022Q4 against earlier regimes",
         x = "Post-2022Q4 mean minus regime mean, pp per year", y = NULL,
         caption = "Pooled regime + post sample, HAC(4); grey ±Δ = 0.5 pp/yr. Intervals 50/90/95%.") +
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
sl <- c(C1 = "C1 post − 2015–19", C2 = "C2 + controls", C3 = "C3 vs 2005–19", placebo = "Placebo (pre-period)")
C$x <- factor(ml[C$measure], levels = rev(ml)); C$panel <- factor(sl[C$spec], levels = sl)
f4 <- function(mode) {
  ggplot() + ail_margin(DELTA, mode, axis = "x") +
    ail_pointintervals(C, blue, mode, horizontal = TRUE, estimate = "est") + facet_wrap(~panel, ncol = 2) +
    labs(title = "Industry productivity growth and AI exposure",
         x = "pp/yr of labor-productivity growth per industry-SD of exposure", y = NULL,
         caption = paste0("151 4-digit industries (BLS detailed industries, 2022–2025), WLS by 2019 hours, HC3.\n",
                          "Grey ±Δ = 0.5 pp/yr per SD, fixed in the plan. Intervals 50/90/95%. Descriptive association only.")) +
    theme_ailabor(mode) + theme(panel.grid.major.y = element_blank(), panel.spacing = unit(10, "pt"))
}

# F5. Our intervals against published forecasts (10-year averages)
Wf <- read.csv(file.path(inp, "W_which_normal.csv")); Wf <- Wf[Wf$hac == "hac4", ]
pick <- function(s, r, lab) { z <- Wf[Wf$series == s & Wf$regime == r, ]; data.frame(x = lab, est = z$est, se = z$se) }
ours <- add_int(rbind(pick("bls_lp", "2005-22", "Output per hour vs 2005–22"),
                      pick("bls_lp", "1947-2004", "Output per hour vs 1947–2004"),
                      pick("dtfp", "2005-22", "TFP vs 2005–22"), pick("dtfp", "1947-2004", "TFP vs 1947–2004"),
                      pick("dtfp_util", "2005-22", "Util.-adj. TFP vs 2005–22"),
                      pick("dtfp_util", "1947-2004", "Util.-adj. TFP vs 1947–2004")))
ours$lab <- ours$x; ours$x <- 6:1
Fc <- read.csv(file.path(inp, "F_forecasts.csv"))
Fc$short <- c("Acemoglu", "Aghion–Bunel", "OECD (Filippucci et al.)", "Goldman Sachs")
f5 <- function(mode) {
  tfp_rows <- c("TFP vs 2005–22", "TFP vs 1947–2004", "Util.-adj. TFP vs 2005–22", "Util.-adj. TFP vs 1947–2004")
  m <- ail_mode(mode); fc_col <- ail_col(verm, mode)
  ft <- Fc[Fc$concept == "TFP", ]; fl <- Fc[Fc$concept == "LP", ]
  ggplot() +
    annotate("rect", xmin = ft$lo[3], xmax = ft$hi[3], ymin = 0.5, ymax = 4.5, fill = ail_mix(fc_col, m$paper, 0.15)) +
    geom_vline(xintercept = c(ft$lo[1], ft$lo[2]), colour = fc_col, linetype = c("dotted", "dashed")) +
    annotate("segment", x = fl$lo, xend = fl$lo, y = 4.5, yend = 6.5, colour = fc_col, linetype = "longdash") +
    ail_pointintervals(ours, blue, mode, horizontal = TRUE, estimate = "est") +
    geom_vline(xintercept = 0, colour = ail_mix(m$ink, m$paper, 0.5)) +
    annotate("text", x = c(ft$lo[1], ft$lo[2], mean(c(ft$lo[3], ft$hi[3])), fl$lo), y = c(0.35, 0.35, 4.65, 6.75), hjust = c(1, 0, 0.5, 0.5),
             label = c("Acemoglu ", " Aghion–Bunel", "OECD range", "Goldman Sachs"), size = 8, size.unit = "pt",
             family = ail_font(), colour = fc_col) +
    labs(title = "Measured shifts against published AI forecasts",
         x = "pp per year", y = NULL,
         caption = paste0("Blue: our shifts (50/90/95%). Red: forecasts of AI's annual contribution over ~10 years (TFP for the lower four rows,\n",
                          "labor productivity for the top two). Forecasts are 10-year averages, not 2023–26 paths; comparison is descriptive.")) +
    scale_y_continuous(breaks = ours$x, labels = ours$lab) +
    coord_cartesian(clip = "off") + theme_ailabor(mode) + theme(panel.grid.major.y = element_blank())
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

figs <- list(prod_f1_growth_accounting = list(f1, 4), prod_f2_which_normal = list(f2, 4.6),
             prod_f3_acceleration = list(f3, 3.6), prod_f4_industry = list(f4, 4.8),
             prod_f5_forecasts = list(f5, 4.2), prod_f6_capital_assets = list(f6, 3.4),
             prod_f7_btos = list(f7, 3.4))
for (nmf in names(figs)) ail_save(figs[[nmf]][[1]], nmf, out, height = figs[[nmf]][[2]])
cat("ok\n")
