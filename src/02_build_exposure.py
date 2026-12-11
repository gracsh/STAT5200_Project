"""Build industry-level AI exposure and training-intensity measures.

Occupation-level inputs
  * Eloundou et al. (2024) exposure, O*NET-SOC 8-digit -> averaged to SOC 6-digit.
      main measure  : dv_rating_beta   (GPT-4 rating, E1 + 0.5*E2)
      robustness    : human_rating_beta (human annotators)
  * BLS Employment Projections Table 5.4: typical on-the-job training and
    typical entry education, by SOC 6-digit.

Aggregation
  Industry measure = employment-weighted mean over detailed occupations, using
  the OEWS May 2019 national staffing pattern of each NAICS 3-digit industry
  (pre-ChatGPT, pre-COVID weights). Weights are renormalised over occupations
  with a non-missing occupation measure.

Output: data/processed/industry_measures.csv (one row per NAICS 3-digit industry)
"""
import numpy as np
import pandas as pd

from config import NAICS17_TO_22, OJT_MONTHS, PROC, RAW


def load_exposure() -> pd.DataFrame:
    occ = pd.read_csv(RAW / "occ_level.csv")
    occ["soc"] = occ["O*NET-SOC Code"].str[:7]
    cols = ["dv_rating_beta", "human_rating_beta", "dv_rating_alpha"]
    return occ.groupby("soc", as_index=False)[cols].mean()


def load_training() -> pd.DataFrame:
    t = pd.read_excel(RAW / "occupation_2023_final.xlsx", sheet_name="Table 5.4", header=1)
    t = t.rename(columns={
        "2022 National Employment Matrix code": "soc",
        "Typical education needed for entry": "educ",
        "Typical on-the-job training needed to attain competency in the occupation": "ojt",
    })
    t = t[t["soc"].astype(str).str.match(r"^\d\d-\d{4}$")]
    t["ojt"] = t["ojt"].fillna("None")
    t["ojt_months"] = t["ojt"].map(OJT_MONTHS)
    t["ba_required"] = t["educ"].isin(
        ["Bachelor's degree", "Master's degree", "Doctoral or professional degree"]
    ).astype(float)
    return t[["soc", "ojt_months", "ba_required"]]


def load_staffing() -> pd.DataFrame:
    s = pd.read_excel(RAW / "oews_nat3d_2019.xlsx", dtype=str)
    s.columns = [c.lower() for c in s.columns]
    s = s[s["o_group"].str.lower() == "detailed"].copy()
    s["tot_emp"] = pd.to_numeric(s["tot_emp"].str.replace(",", ""), errors="coerce")
    s["naics3"] = s["naics"].str[:3]
    s = s.rename(columns={"occ_code": "soc"})
    return s[["naics3", "naics_title", "soc", "tot_emp"]].dropna(subset=["tot_emp"])


def match_occupation_measure(staff: pd.DataFrame, occ: pd.DataFrame, cols) -> pd.DataFrame:
    """Merge on SOC 6-digit; fall back to the 5-digit broad group mean."""
    m = staff.merge(occ, on="soc", how="left")
    broad = occ.assign(b=occ["soc"].str[:6]).groupby("b")[cols].mean()
    miss = m[cols[0]].isna()
    fill = broad.reindex(m.loc[miss, "soc"].str[:6])
    m.loc[miss, cols] = fill[cols].to_numpy()
    return m


def wmean(df: pd.DataFrame, col: str) -> float:
    ok = df[col].notna()
    return np.average(df.loc[ok, col], weights=df.loc[ok, "tot_emp"])


def main() -> None:
    staff = load_staffing()
    staff = match_occupation_measure(staff, load_exposure(),
                                     ["dv_rating_beta", "human_rating_beta", "dv_rating_alpha"])
    staff = match_occupation_measure(staff, load_training(), ["ojt_months", "ba_required"])

    cov = {c: (staff.loc[staff[c].notna(), "tot_emp"].sum() / staff["tot_emp"].sum())
           for c in ["dv_rating_beta", "ojt_months"]}
    print("Employment-weighted match rates:", {k: round(v, 3) for k, v in cov.items()})

    rows = []
    for (n3, title), g in staff.groupby(["naics3", "naics_title"]):
        rows.append({
            "naics3": n3, "naics_title": title, "oews_emp_2019": g["tot_emp"].sum(),
            **{c: wmean(g, c) for c in ["dv_rating_beta", "human_rating_beta",
                                        "dv_rating_alpha", "ojt_months", "ba_required"]},
        })
    ind = (pd.DataFrame(rows)
           .sort_values("oews_emp_2019", ascending=False)
           .drop_duplicates("naics3"))

    # Add NAICS 2022 codes that replaced 2017 codes (QWI uses NAICS 2022)
    meas = ["dv_rating_beta", "human_rating_beta", "dv_rating_alpha", "ojt_months", "ba_required"]
    new = []
    for n22, parts in NAICS17_TO_22.items():
        g = ind[ind["naics3"].isin(parts)]
        row = {"naics3": n22, "naics_title": " + ".join(g["naics_title"]) + " (NAICS 2022)",
               "oews_emp_2019": g["oews_emp_2019"].sum()}
        row.update({c: np.average(g[c], weights=g["oews_emp_2019"]) for c in meas})
        new.append(row)
    ind = pd.concat([ind, pd.DataFrame(new)], ignore_index=True)
    ind.to_csv(PROC / "industry_measures.csv", index=False)
    print(f"Wrote {len(ind)} industries to industry_measures.csv")
    print(ind.sort_values("dv_rating_beta", ascending=False)
             [["naics3", "naics_title", "dv_rating_beta", "ojt_months"]].head(8).to_string())


if __name__ == "__main__":
    main()
