# The Shared Variance Multiplier Hypothesis (working draft)

Venelin Mirchev and Aleksandar Slavov, draft of 14 December 2026. Not for circulation.

- [main.pdf](main.pdf) is the 6-page draft, written as a hypothesis paper: a teaser figure, the hypothesis stated
  in a box, the evidence, three candidate explanations, implications and counterexamples.
- [main.tex](main.tex) is its source. Build it with pdflatex, run twice. Every figure is drawn in LaTeX
  (TikZ/pgfplots) from the tables in `data/`.
- [make_data.py](make_data.py) writes those tables from the archived runs in
  `research/short_history_pooling/results/` and the derived panels in `research/short_history_pooling/data_build/`.
  Run it with `python paper/multiplier/make_data.py`.
- Figure 2 (each market's own 95th percentile) is descriptive and computed by `make_data.py` with seed 20261231.
  Every other number comes from a pre-registered test, listed in Appendix B. `FINDINGS.md` and `RESULTS*.md` in
  the research folder give the details and any deviations.

Before submission: a full journal and SSRN literature search, replication by the co-author, a check of
VIX-style indices against traded variance-swap strikes, and a timestamped freeze of the rule for a 2027 holdout.
