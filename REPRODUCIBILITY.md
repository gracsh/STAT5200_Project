# Reproducibility guide (STAT 5200)

The final report must contain introduction/literature review, data, models, fitted results and interpretation, conclusions, limitations, and a GitHub repository with code and documentation to replicate the analysis.

## Environment
Use Python 3.10+ in a clean virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Data sources

| Input | Source | Purpose |
|---|---|---|
| `data/raw/qwi/` | U.S. Census LEHD QWI / LED Extraction Tool | Employment, hiring, separations, earnings |
| `data/raw/oews_nat3d_2019.xlsx` | BLS OEWS May 2019 | Industry staffing shares |
| `data/raw/occ_level.csv` | Eloundou et al., GPTs are GPTs | Occupation AI exposure |
| `data/raw/occupation_2023_final.xlsx` | BLS Employment Projections | Education and training requirements |
| `data/processed/` | Generated scripts | Industry measures and analysis panel |

The original project ZIP contains processed data and outputs, but not raw QWI extracts; obtain these from the Census for full end-to-end replication.

## Running

```bash
bash run_all.sh
bash run_all.sh --skip-download
bash run_all.sh --from-processed
python verify_project.py
```

The first command downloads and processes all inputs; the second uses pre-existing raw inputs; the third only re-estimates models from an existing processed panel. Download availability and package compatibility must be checked in your environment.

## Statistical caveats

- State × industry × age × quarter observations do not track individual job transitions.
- Age is a proxy for career stage; training data reflect typical occupational requirements, not observed training received.
- AI exposure measures potential task exposure, not measured AI adoption.
- Event-study pre-trends and alternative clusters should be assessed before causal interpretation.
- The analysis is an independent reproduction/extension motivated by Tucker (2026), not an exact reproduction of confidential source computations.

Generated LaTeX tables and figures should be included and interpreted in the final report; a GitHub repository alone does not satisfy the report requirement.