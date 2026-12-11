# Generative AI May Steal High-Earning Entry-Level Job Opportunities from Junior Workers

STAT 5200 (Fall 2026) final project. This project replicates selected results from Tucker (2026), *You're (Not) Hired: Artificial Intelligence and Early Career Hiring in the Quarterly Workforce Indicators* (CES WP 26-27), and investigates whether declines in early-career hiring concentrate in high-wage and training-intensive industries.

## Data sources
- Census LEHD **Quarterly Workforce Indicators** (QWI, R2026Q4): employment, hires, separations and earnings by state × NAICS 3-digit industry × age × quarter, private sector, 2017Q1–2025Q4. [LED Extraction Tool](https://ledextract.ces.census.gov/)
- **BLS OEWS May 2019**: industry-specific occupational staffing patterns.
- **Eloundou et al. (2024)**: [GPT occupational exposure](https://github.com/openai/GPTs-are-GPTs), `occ_level.csv`.
- **BLS Employment Projections**: education and on-the-job training by occupation.

Large raw QWI files are omitted. To obtain them via the LED Extraction Tool, select private-sector, all available states, NAICS 3-digit, sex = all, ages 14–99, 22–24, 25–34, 35–44 and 45–54; indicators Emp, HirA, Sep and EarnS; 2017Q1–2025Q4. Save exports in `data/raw/qwi/`. The original project archive includes a processed panel.

## Reproduce the project

Requires Python 3.10 or later.

```bash
pip install -r requirements.txt
bash run_all.sh
python verify_project.py
```

The analysis consists of:
1. `src/01_download.py` — download QWI and OEWS.
2. `src/02_build_exposure.py` — construct industry exposure and training measures.
3. `src/03_build_panel.py` — construct age × state × industry × quarter panel.
4. `src/04_models.py` — estimate event studies, DDD, heterogeneity and reallocation models.
5. `src/05_figures.py` — prepare tables and figures.

See `REPRODUCIBILITY.md` and `src/config.py` for assumptions, parameters and exact execution options.

## Research question and empirical approach

Does the expansion of generative AI disproportionately reduce hiring of younger workers in high-paying or training-intensive industries, potentially shifting their job opportunities toward lower-wage employment?

The preferred event study relates industry-level AI exposure to post-2022 changes in log employment and hiring, absorbing state-industry and state-quarter fixed effects. A triple-difference specification compares younger and older workers within industry-state-quarter cells. QWI does **not** trace individual workers across industries, so changes in low-wage employment shares cannot establish individual occupational downgrading.

## Outputs in the original project archive
- `output/tables/`: descriptive, main model, heterogeneity, reallocation and robustness tables.
- `output/figures/`: trends, event studies and reallocation figures.

## Limitations
AI exposure is potential task exposure, not observed firm AI adoption. Observational post-ChatGPT estimates are not automatically causal. Age is a proxy for seniority, and industry-level changes cannot establish individual career trajectories.

The STAT 5200 LaTeX report should include introduction/literature, data, empirical models, fitted results with interpretations, conclusions and limitations, with a link to this GitHub repository.