# US productivity since ChatGPT

Marek Kolodziej · Back to the postwar pace · Version 8.6, 17 December 2026

## Building the two documents

Keep the fonts directory beside both TeX files. Open a terminal in this directory and run the following commands with a current TeX Live installation.

```sh
latexmk -xelatex -interaction=nonstopmode -halt-on-error working-paper.tex
latexmk -xelatex -interaction=nonstopmode -halt-on-error technical-appendix.tex
```

Alternatively, run XeLaTeX twice on each document. On Overleaf, upload this archive, select XeLaTeX and choose one of the two TeX files as the main document. Switch the main document to build the other PDF.

Both documents are independent. Each contains its own figures, tables, links and typesetting definitions. The appendix includes its references directly, so no bibliography tool is required. The fonts are Lora and Inter. Their licenses are included in the respective font directories. Without the fonts directory, each file attempts to use installed fonts and then TeX Gyre alternatives. Substitution can change line breaks and pagination.

## Editing

The working paper has seven sections delimited by the sheet environment. Each starts on a fresh page. All six figures use TikZ and take their values from the version 8.6 estimates. The appendix has a linked guide and a separate bookmark for each topic. Look for the command apage to find section starts. After substantial changes, check page breaks, chart labels and the linked guide.

## Source and precision

The text and results come from the 17 December 2026 preprint supplied as a PDF. The dollar and workweek illustrations are calculated in Section A. The quarterly traces in Figure A1 are approximations recovered from the original vector plots. Interval endpoints in Table E1 that the preprint does not print come from productivity_since_chatgpt/analysis/output/cal_break_slope.csv in this repository. These graphics are for presentation. The published research materials linked in the appendix are the appropriate source for statistical replication.
