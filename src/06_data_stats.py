"""Sample statistics reported in the Data section.

1. Missing / non-positive observations for workers aged 22-24, by outcome, and
   how many observations each step of the estimation sample removes.
2. Coverage: share of 2019 private employment (all ages, 49 states + DC) in
   the 84 industries with an exposure measure.

Output: output/tables/data_stats.csv
"""
import numpy as np
import pandas as pd

from config import AGE_LABELS, PROC, RAW, TAB, YOUNG

rows = []

# ---- 1. Young-worker panel: missing and non-positive values ---------------
panel = pd.read_parquet(PROC / "qwi_panel.parquet")
y = panel[panel["agegrp"] == YOUNG].copy()
n_all = len(y)
rows.append(("young_obs_total", n_all))
rows.append(("young_cells_total", y.groupby(["state", "naics3"]).ngroups))
w = y[y["year"] == 2019].groupby(["state", "naics3"])["Emp"].mean().rename("w")
y = y.merge(w.reset_index(), on=["state", "naics3"], how="left")
for v in ["Emp", "HirA", "Sep"]:
    miss = y[v].isna().sum()
    zero = (y[v] == 0).sum()
    rows += [(f"{v}_missing", miss), (f"{v}_missing_share", miss / n_all),
             (f"{v}_zero", zero), (f"{v}_zero_share", zero / n_all)]
    d = y[(y[v] > 0) & (y["w"] > 0)].copy()
    rows.append((f"{v}_after_positive_and_weight", len(d)))
    pre = d[d["year"] <= 2019]
    full4 = pre.groupby(["state", "naics3"])["quarter"].nunique()
    ok = full4[full4 == 4].index
    d = d.set_index(["state", "naics3"]).loc[lambda x: x.index.isin(ok)]
    rows.append((f"{v}_final_full_sample", len(d)))
    rows.append((f"{v}_final_share_of_total", len(d) / n_all))

# ---- 2. Coverage of private employment -------------------------------------
# Needs the raw QWI extract (not committed); skipped when it is absent, e.g.
# with `bash run_all.sh --from-processed`.
qwi_files = sorted((RAW / "qwi").glob("*.csv*"))
if not qwi_files:
    print("Raw QWI files not found in data/raw/qwi/: skipping the coverage statistics.")
    prev = TAB / "data_stats.csv"
    if prev.exists():  # keep previously computed coverage rows
        old = pd.read_csv(prev)
        rows += [tuple(r) for r in old[old["statistic"].str.startswith("cov_")].values]
    pd.DataFrame(rows, columns=["statistic", "value"]).to_csv(TAB / "data_stats.csv", index=False)
    raise SystemExit(0)
cols = ["geo_level", "ind_level", "industry", "agegrp", "sex", "year", "Emp"]
raw = pd.concat(pd.read_csv(f, usecols=lambda c: c in cols,
                            dtype={"industry": str, "agegrp": str, "geo_level": str,
                                   "ind_level": str})
                for f in qwi_files)
raw = raw[(raw["geo_level"] == "S") & (raw["ind_level"] == "3") & (raw["agegrp"] == "A00")
          & (raw["year"] == 2019)]
if "sex" in raw:
    raw = raw[raw["sex"].astype(int) == 0]
# average over the four quarters of the 2019 sum across states
by_ind = raw.groupby("industry")["Emp"].sum() / 4
ind = pd.read_csv(PROC / "industry_measures_full.csv", dtype={"naics3": str})
covered = by_ind[by_ind.index.isin(ind["naics3"])].sum()
total = by_ind.sum()
rows += [("cov_denominator_2019_avg_emp", total), ("cov_numerator_2019_avg_emp", covered),
         ("cov_share", covered / total), ("cov_industries_total", len(by_ind)),
         ("cov_industries_matched", int(by_ind.index.isin(ind["naics3"]).sum()))]
excl = by_ind[~by_ind.index.isin(ind["naics3"])].sort_values(ascending=False)
for k, v in excl.items():
    rows.append((f"cov_excluded_{k}", v))

out = pd.DataFrame(rows, columns=["statistic", "value"])
out.to_csv(TAB / "data_stats.csv", index=False)
print(out.to_string(index=False))
