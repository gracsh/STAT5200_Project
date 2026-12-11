# Reproducibility guide

## Regenerate the tables and figures

Use Python 3.13 with the package versions in `requirements.txt`. From the
repository root:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash run_all.sh --from-processed
```

This runs `04_models.py`, `05_figures.py`, and `06_data_stats.py`, using
`data/processed/qwi_panel.parquet` and
`data/processed/industry_measures_full.csv`. It writes model estimates,
descriptive tables, and figures to `output/`. A fresh run overwrites the
bundled outputs. A check on Python 3.13.18 regenerated all four figures,
matched all six LaTeX tables exactly, and matched the five CSV tables within
floating-point tolerance. Without the raw QWI extract, `06_data_stats.py`
recomputes the missing-data and sample-size statistics and keeps the bundled
private-employment coverage figures, which require the raw extract. Step 02 also reproduced the bundled industry
exposure measures.

## Inputs and provenance

| Input | Source | Purpose |
|---|---|---|
| `data/raw/qwi/` | [U.S. Census LEHD Quarterly Workforce Indicators](https://lehd.ces.census.gov/data/) | Aggregate private-sector employment, hires, separations, and earnings |
| `data/raw/oews_nat3d_2019.xlsx` | [BLS May 2019 OEWS national industry-specific estimates](https://www.bls.gov/oes/special-requests/oesm19in4.zip) | Occupational staffing weights by industry |
| `data/raw/occ_level.csv` | [Eloundou et al., GPTs are GPTs](https://github.com/openai/GPTs-are-GPTs) | Occupation-level AI exposure |
| `data/raw/occupation_2023_final.xlsx` | BLS Employment Projections 2022–32, Table 5.4, via [GPTs are GPTs](https://github.com/openai/GPTs-are-GPTs) | Typical entry education and training requirements |

The two files sourced through GPTs are GPTs are accompanied by the upstream
[MIT license](data/raw/LICENSE-GPTs-are-GPTs.txt). The three reference inputs
and all three processed files are bundled. Large raw QWI extracts are stored
locally in the ignored `data/raw/qwi/` directory.

## Rebuild the panel from raw QWI

A local run using the original R2026Q4 LED extract and the May 2019 OEWS
archive reproduced all 736,100 rows of the bundled panel exactly after
sorting by state, industry, age group, year, and quarter. It also reproduced
the two industry-measure files and all result tables within floating-point
tolerance for CSVs, matched the LaTeX tables byte for byte, and regenerated
all four figures. The OEWS workbook extracted from the archive matched the
bundled workbook byte for byte. The raw QWI CSV and the full OEWS ZIP are
kept outside the repository.

Use the [LED Extraction Tool](https://ledextract.ces.census.gov/) to obtain
QWI release R2026Q4, when available. Select state geography, private
ownership, NAICS three-digit subsectors, both sexes combined, all firm ages
and sizes, and unadjusted data for 2017 Q1 through 2025 Q4. Select all ages
(A00) plus A03, A04, A05, and A06, and the indicators Emp, HirA, Sep, and EarnS.
The original project records Alaska as unavailable in its extract. Put
the CSV or nonoverlapping bulk CSV.gz files in `data/raw/qwi/` and run:

```bash
bash run_all.sh --skip-download
```

Step 02 rebuilds industry exposure and training measures from the reference
inputs. Step 03 merges those measures with QWI and rebuilds the panel and
industry classifications. Steps 04 and 05 regenerate the results.

Running `bash run_all.sh` first attempts to fetch the current bulk QWI
release for every configured state and the BLS OEWS archive from the source
sites. That mode depends on each state file and archive being available. The
latest release may include revisions or extra quarters, so use the original
release and fixed extraction window to compare against the bundled results.
The bundled panel is the starting point for a rerun without the raw extract.

## Interpretation

- State × industry × age × quarter observations measure aggregate changes. They cannot establish individual job transitions.
- Age proxies for career stage. Training measures typical occupational requirements.
- AI exposure estimates potential task exposure. The design studies differential changes after 2022 and requires stronger assumptions for causal claims.
- The course report should include the literature, data, fitted models, results, and limitations, with a link to this repository.
