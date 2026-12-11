"""Build the analysis panel from raw QWI files.

Unit: state x NAICS 3-digit industry x age group x quarter, private sector,
both sexes, all firm ages/sizes.

Also constructs industry pay from QWI itself: the 2019 average of monthly
earnings of stable all-age workers (EarnS, agegrp A00), employment weighted
across states.

Outputs
  data/processed/qwi_panel.parquet     long panel (ages A00, A03-A06)
  data/processed/industry_measures_full.csv  exposure + training + pay + terciles
"""
import numpy as np
import pandas as pd

from config import (AGE_LABELS, EVENT_Q, EVENT_YEAR, PROC, QWI_VARS, RAW,
                    START_YEAR)

KEEP_AGES = ["A00", *AGE_LABELS]
USECOLS = ["geo_level", "geography", "ind_level", "industry", "ownercode", "sex", "agegrp",
           "firmage", "firmsize", "year", "quarter", *QWI_VARS]


def read_qwi(path) -> pd.DataFrame:
    """Read one QWI csv (bulk state file or LED Extraction Tool export).

    Filters are applied only for columns present, since extraction-tool files
    may already be restricted (e.g. no firmage/firmsize columns).
    """
    df = pd.read_csv(path, usecols=lambda c: c in USECOLS,
                     dtype={"geography": str, "industry": str, "agegrp": str,
                            "ownercode": str, "ind_level": str})
    keep = df["agegrp"].isin(KEEP_AGES) & (df["year"] >= START_YEAR)
    if "sex" in df:
        keep &= df["sex"].astype(int) == 0
    for c in ("firmage", "firmsize"):
        if c in df:
            keep &= df[c].astype(int) == 0
    if "geo_level" in df:
        keep &= df["geo_level"] == "S"   # drop national totals
    if "ind_level" in df:
        keep &= df["ind_level"] == "3"
    df = df[keep & (df["industry"].str.len() == 3)]
    return df.drop(columns=[c for c in ("sex", "firmage", "firmsize", "ind_level", "ownercode", "geo_level")
                            if c in df])


def main() -> None:
    files = sorted((RAW / "qwi").glob("*.csv*"))
    if not files:
        raise SystemExit("No QWI files in data/raw/qwi/; run 01_download.py first.")
    panel = pd.concat([read_qwi(f) for f in files], ignore_index=True)
    ages = sorted(panel["agegrp"].unique())
    if "A03" not in ages:
        raise SystemExit(f"QWI data has age groups {ages}; need A03 (22-24) and comparison ages.")
    panel = panel.rename(columns={"geography": "state", "industry": "naics3"})
    panel["state"] = panel["state"].str.zfill(2)
    panel["t"] = panel["year"] * 4 + panel["quarter"] - 1
    t0 = EVENT_YEAR * 4 + EVENT_Q - 1
    panel["rel"] = panel["t"] - t0
    panel["yq"] = panel["year"].astype(str) + "q" + panel["quarter"].astype(str)
    print(f"Panel: {len(panel):,} rows, {panel.state.nunique()} states, "
          f"{panel.naics3.nunique()} industries, {panel.yq.min()}-{panel.yq.max()}")

    # Industry pay (2019, all ages), employment-weighted across states
    base = panel[(panel["agegrp"] == "A00") & (panel["year"] == 2019)].dropna(subset=["EarnS", "Emp"])
    pay = (base.groupby("naics3")
               .apply(lambda g: np.average(g["EarnS"], weights=g["Emp"]), include_groups=False)
               .rename("earn_2019").reset_index())

    ind = pd.read_csv(PROC / "industry_measures.csv", dtype={"naics3": str})
    ind = ind.merge(pay, on="naics3", how="inner")
    # Terciles weighted by 2019 private employment so each tercile holds ~1/3 of jobs
    emp19 = base.groupby("naics3")["Emp"].sum().rename("qwi_emp_2019")
    ind = ind.merge(emp19, on="naics3", how="left")

    def wtercile(x, w):
        order = np.argsort(x.to_numpy())
        cw = np.cumsum(w.to_numpy()[order]) / w.sum()
        out = np.empty(len(x), dtype=int)
        out[order] = np.minimum((cw * 3 - 1e-9).astype(int), 2) + 1
        return out

    for col, name in [("earn_2019", "wage_terc"), ("ojt_months", "train_terc"),
                      ("ba_required", "degree_terc")]:
        ind[name] = wtercile(ind[col], ind["qwi_emp_2019"])
    w = ind["qwi_emp_2019"]
    for col in ["dv_rating_beta", "human_rating_beta"]:
        mu = np.average(ind[col], weights=w)
        sd = np.sqrt(np.average((ind[col] - mu) ** 2, weights=w))
        ind[col + "_z"] = (ind[col] - mu) / sd
    # Top quintile of exposure (employment weighted), as in Tucker (2026)
    srt = ind.sort_values("dv_rating_beta")
    cw = srt["qwi_emp_2019"].cumsum() / srt["qwi_emp_2019"].sum()
    ind["exp_quintile"] = (np.minimum((cw * 5 - 1e-9).astype(int), 4) + 1).reindex(ind.index)
    ind.to_csv(PROC / "industry_measures_full.csv", index=False)

    panel = panel.merge(ind[["naics3"]], on="naics3", how="inner")
    panel.to_parquet(PROC / "qwi_panel.parquet", index=False)
    print(f"Saved panel with {panel.naics3.nunique()} matched industries.")


if __name__ == "__main__":
    main()
