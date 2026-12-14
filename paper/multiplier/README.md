# A Cross-Asset Multiplier for Short-Volatility Tail Risk (working draft)

Venelin Mirchev and Aleksandar Slavov, draft of 14 December 2026. Not for circulation.

- [main.pdf](main.pdf) is the 9-page draft; [main.tex](main.tex) is its source (built with pdflatex, run twice).
- [figures.py](figures.py) draws all three figures from the archived runs in
  `research/short_history_pooling/results/` and needs NumPy, pandas and Matplotlib.
- Every number in the text comes from a pre-registered test in `research/short_history_pooling`.
  The tests are listed in Appendix A, and `FINDINGS.md` and `RESULTS*.md` there give the details and any
  deviations.
- The design builds on the layout of the EWZ visual edition (`paper/transfer`, branch `paper/visual-edition`).

Before submission: a full journal and SSRN literature search, replication by the co-author, a check of
VIX-style indices against traded variance-swap strikes, and a timestamped freeze of the rule for a 2027 holdout.
