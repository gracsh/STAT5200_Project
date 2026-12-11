# Generative AI and the Loss of High-Earning Entry-Level Jobs for Junior Workers

Code for the STAT 5200 (Fall 2026) final project by Grace Chen. The project
reproduces selected results from Tucker (2026), *"You're (Not) Hired: Artificial
Intelligence and Early Career Hiring in the Quarterly Workforce Indicators"*
(CES WP 26-27), and extends it to ask whether the AI-related decline in
early-career employment is concentrated in high-paying, training-intensive
industries, and whether young workers are reallocated toward lower-paying
industries.

## Reproduce the results

From the repository root, create a virtual environment, install the dependencies,
and regenerate the tables and figures using the bundled processed panel.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash run_all.sh --from-processed
```

The repository includes the analysis scripts in `src/`, three reference inputs
in `data/raw/`, the processed panel and industry measures in `data/processed/`,
and the original generated tables and figures in `output/`. The bundled
panel contains 736,100 aggregate Census QWI cells across 50 state-level
areas and 84 industries, covering 2017–2025. A raw-data rebuild requires a
separate QWI extract. See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for the
raw-data settings, source attribution, and study limitations.

## Main specification

Event study for workers aged 22–24 in state *s*, industry *i*, quarter *t*:

ln Y_sit = Σ_k β_k (E_i × 1[t = 2022q4 + k]) + α_si + δ_st + ε_sit

* E_i: industry exposure (Eloundou et al. GPT-4 β), standardised over 2019 private employment
* Outcomes are seasonally adjusted cell by cell (2017–2019 quarter-of-year means), because QWI counts are unadjusted and seasonality differs by industry
* Weights: 2019 cell employment; standard errors clustered by industry (84)
* Pooled estimates use 2021q1–2025q4 for the bundled panel. The 2017–2025 window is a robustness check

The triple difference adds workers aged 35–54 in the same state and industry
with state×industry×quarter fixed effects. Extensions interact exposure with
top-tercile industry pay / degree intensity / training, and regress the
low-pay share of young employment in each state on state-level exposure.

## Main results

- Ten quarters after 2022 Q4, the event-study estimate for employment among
  workers aged 22–24 in the top exposure quintile is −15.3 log points relative
  to lower-exposure industries, using 2022 Q3 as the reference quarter (about
  −14.2%). This is a single-quarter coefficient. Tucker (2026) reports −12.4%,
  comparing the four quarters ending in 2025 Q2 with the four quarters ending in
  2022 Q4, so the two numbers are close but not directly comparable.
  See [event-study estimates](output/tables/coefs_event.csv).
- In the 2021–2025 pooled model, a one-standard-deviation increase in exposure
  is associated with 3.8 log points lower employment and 3.9 log points lower
  hires among workers aged 22–24. The full-window employment estimate is smaller
  and less precise. See [pooled estimates](output/tables/all_pooled_estimates.csv).
- The triple-difference employment interaction (β2) is −7.8 log points for
  top-tercile pay and −7.5 for top-tercile degree requirements. The total effect
  in those industries (β1 + β2, with standard errors from the full cluster-robust
  covariance matrix) is −7.5 (s.e. 1.1) for pay and −7.9 (s.e. 1.2) for degree
  requirements. The estimate for other industries (β1) is small and not
  statistically significant. The interaction for top-tercile training
  requirements is smaller and imprecise.
  See [heterogeneity estimates](output/tables/tab_het.tex).
- State AI exposure is associated with a higher share of young employment in
  low-pay industries. The young-minus-older share estimate is smaller and
  sensitive to the sample window. Because the QWI are aggregate counts, these
  estimates describe changes in employment shares, not individual workers
  moving across industries. See [reallocation estimates](output/tables/tab_realloc.tex).
- Sample statistics quoted in the report's Data section (missing and zero
  observations by outcome, estimation sample sizes, and coverage of private
  employment) are in [data statistics](output/tables/data_stats.csv), produced by
  `src/06_data_stats.py`.
