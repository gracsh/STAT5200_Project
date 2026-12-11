# Generative AI and Early-Career Job Opportunities — STAT 5200

This repository is being prepared for the STAT 5200 (Fall 2026) final project. The study reproduces selected results inspired by Tucker (2026), *You're (Not) Hired: Artificial Intelligence and Early Career Hiring in the Quarterly Workforce Indicators*, and explores whether early-career job opportunities have declined disproportionately in high-paying and training-intensive industries.

**Upload status: incomplete.** The setup files and documentation have been committed, but the five analysis scripts, data inputs, processed panel, generated result tables, and figures from the original project archive have **not yet been uploaded**. Please do not consider this repository independently reproducible until those files are present. The complete prepared project is available in the original `ai-early-career-github-ready.zip` archive shared in the ChatGPT conversation.

## Data
- U.S. Census LEHD [Quarterly Workforce Indicators](https://lehd.ces.census.gov/data/) (state × NAICS three-digit industry × age × quarter, employment/hiring/separation/earnings), private-sector quarterly data 2017–2025.
- BLS May 2019 OEWS industry-specific occupational employment estimates.
- [Eloundou et al. occupational AI exposure](https://github.com/openai/GPTs-are-GPTs).
- BLS Employment Projections occupation education and training requirements.

Raw QWI extracts can be obtained from the [LED Extraction Tool](https://ledextract.ces.census.gov/); keep large source extracts out of GitHub.

## Intended reproduction commands
After **all project files have been uploaded**, set up a Python 3.10+ environment:

```bash
python -m pip install -r requirements.txt
bash run_all.sh
# or from existing raw data:
bash run_all.sh --skip-download
# or from an existing processed panel:
bash run_all.sh --from-processed
python verify_project.py
```

These commands do **not** run successfully in the current partial repository because the source scripts and data are not yet present.

See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for source provenance and statistical limitations.

## Research limitations
AI exposure is not observed employer AI adoption. QWI cells cannot establish individual worker downgrading or long-term career progression. Differential post-2022 changes are observational and should not be described as causally identified without stronger assumptions.

The final course report must be written in LaTeX, describe the problem and literature, data, fitted models and interpretation, conclusions and limitations, and link to the finished GitHub repository.
