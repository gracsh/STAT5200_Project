"""Estimate all models in the report.

Models (numbers refer to equations in the report)
  (1) Event study, early-career workers (22-24):
        ln Y_sit = sum_k b_k (E_i x 1[t=k]) + a_si + d_st + e
  (2) Triple difference, 22-24 vs. 35-54 in the same state x industry:
        ln Y_siat = sum_k b_k (E_i x Young_a x 1[t=k]) + a_sia + g_sit + l_sat + e
  (3) Heterogeneity by industry pay / training (pooled post period)
  (4) Reallocation: state-level share of young employment in low-wage industries
        on state AI exposure

E_i is the Eloundou et al. GPT-4 exposure (beta) of industry i, standardised
to mean 0 / s.d. 1 across private employment. Regressions are weighted by the
cell's average 2019 employment of the relevant age group. Standard errors are
clustered by industry (models 1-3) or by state (model 4).

Outputs: output/tables/*.csv and *.tex, output/tables/coefs_*.csv for figures.
"""
import numpy as np
import pandas as pd
import pyfixest as pf

from config import AGE_LABELS, OLDER, PROC, REF_K, TAB, YOUNG

EXPO = "dv_rating_beta_z"
POOL_START = -7   # pooled estimates use 2021q1 (k = -7) to 2025q4: after the 2020
                  # COVID shock, and the pre-period in which event-study
                  # coefficients are flat


# ----------------------------------------------------------------------------
# Data preparation
# ----------------------------------------------------------------------------
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    panel = pd.read_parquet(PROC / "qwi_panel.parquet")
    ind = pd.read_csv(PROC / "industry_measures_full.csv", dtype={"naics3": str})
    panel = panel.merge(ind, on="naics3", how="inner")
    panel["post"] = (panel["rel"] >= 0).astype(int)
    panel["si"] = panel["state"] + "_" + panel["naics3"]
    panel["st"] = panel["state"] + "_" + panel["t"].astype(str)
    return panel, ind


def add_weights(df: pd.DataFrame, keys) -> pd.DataFrame:
    """Weight = cell's mean 2019 employment (keys identify the cell)."""
    w = (df[df["year"] == 2019].groupby(keys)["Emp"].mean().rename("w").reset_index())
    df = df.merge(w, on=keys, how="left")
    return df[df["w"] > 0]


def young_panel(panel: pd.DataFrame, age: str = YOUNG) -> pd.DataFrame:
    y = panel[panel["agegrp"] == age].copy()
    return add_weights(y, ["state", "naics3"])


def ddd_panel(panel: pd.DataFrame) -> pd.DataFrame:
    d = panel[panel["agegrp"].isin([YOUNG, *OLDER])].copy()
    d["young"] = (d["agegrp"] == YOUNG).astype(int)
    d["sia"] = d["si"] + "_" + d["agegrp"]
    d["sit"] = d["si"] + "_" + d["t"].astype(str)
    d["sat"] = d["st"] + "_" + d["agegrp"]
    return add_weights(d, ["state", "naics3", "agegrp"])


def win(df: pd.DataFrame) -> pd.DataFrame:
    """Restrict to the pooled-estimation window."""
    return df[df["rel"] >= POOL_START].copy()


def deseason(df: pd.DataFrame, col: str, keys) -> pd.DataFrame:
    """Remove each cell's own seasonal pattern, estimated on 2017q1-2019q4.

    Seasonal factor = mean of `col` in (cell, quarter-of-year) minus the cell
    mean, both over 2017-2019. Cells without all four seasons observed in
    2017-2019 are dropped. Raw QWI counts are not seasonally adjusted, and
    seasonality differs across industries (e.g. retail hiring in q4), which
    state x quarter fixed effects cannot absorb.
    """
    pre = df[df["year"] <= 2019]
    cell = pre.groupby(keys)[col].mean().rename("_m")
    seas = pre.groupby([*keys, "quarter"])[col].mean().rename("_mq").reset_index()
    seas = seas.merge(cell.reset_index(), on=keys)
    seas["_sf"] = seas["_mq"] - seas["_m"]
    full = seas.groupby(keys)["quarter"].transform("nunique") == 4
    out = df.merge(seas.loc[full, [*keys, "quarter", "_sf"]], on=[*keys, "quarter"], how="inner")
    out[col] = out[col] - out["_sf"]
    return out.drop(columns="_sf")


def log_outcome(df: pd.DataFrame, var: str, keys=("si",)) -> pd.DataFrame:
    out = df[df[var] > 0].copy()
    out["ly"] = np.log(out[var])
    return deseason(out, "ly", list(keys))


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def event_coefs(fit, label: str) -> pd.DataFrame:
    """Extract event-time coefficients from an i(rel, x) fit."""
    tab = fit.tidy().reset_index()
    tab = tab[tab["Coefficient"].str.startswith("rel::")].copy()
    tab["k"] = tab["Coefficient"].str.extract(r"rel::(-?\d+)").astype(int)
    tab = tab.rename(columns={"Estimate": "b", "Std. Error": "se"})
    ref = pd.DataFrame({"k": [REF_K], "b": [0.0], "se": [0.0]})
    out = pd.concat([tab[["k", "b", "se"]], ref]).sort_values("k")
    out["lo"], out["hi"] = out["b"] - 1.96 * out["se"], out["b"] + 1.96 * out["se"]
    out["model"] = label
    return out


def pooled(fit, terms) -> dict:
    t = fit.tidy()
    res = {}
    for term in terms:
        res[term] = (t.loc[term, "Estimate"], t.loc[term, "Std. Error"], t.loc[term, "Pr(>|t|)"])
    res["N"] = fit._N
    return res


def lincom(fit, a: str, b: str) -> tuple:
    """Estimate, s.e. and p-value of coef[a] + coef[b], using the fit's
    cluster-robust covariance and a t(G-1) reference distribution, the same
    convention pyfixest uses for the individual coefficients."""
    from scipy import stats
    names = list(fit._coefnames)
    i, j = names.index(a), names.index(b)
    beta, V = np.asarray(fit._beta_hat), np.asarray(fit._vcov)
    est = beta[i] + beta[j]
    se = float(np.sqrt(V[i, i] + V[j, j] + 2 * V[i, j]))
    df = int(np.min(fit._G)) - 1
    p = float(2 * stats.t.sf(abs(est / se), df))
    return est, se, p


def stars(p: float) -> str:
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def tex_table(rows, columns, path, notes=""):
    """rows: list of (label, [ (b, se, p) or None per column ]) ; plus N row."""
    lines = [r"\begin{tabular}{l" + "c" * len(columns) + "}", r"\toprule",
             " & " + " & ".join(columns) + r" \\", r"\midrule"]
    for label, cells in rows:
        if label == "N":
            lines.append(r"\midrule")
            lines.append("Observations & " + " & ".join(f"{c:,}" for c in cells) + r" \\")
            continue
        if label.startswith("#"):
            lines.append(label[1:] + " & " + " & ".join(cells) + r" \\")
            continue
        b = [f"{c[0]:.4f}{stars(c[2])}" if c else "" for c in cells]
        s = [f"({c[1]:.4f})" if c else "" for c in cells]
        lines.append(label + " & " + " & ".join(b) + r" \\")
        lines.append(" & " + " & ".join(s) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    path.write_text("\n".join(lines) + ("\n% " + notes if notes else "") + "\n")


# ----------------------------------------------------------------------------
# Models
# ----------------------------------------------------------------------------
def model_event_study(panel):
    """Eq. (1): early-career event studies + pooled DiD."""
    y = young_panel(panel)
    coefs, pooled_res = [], {}
    for var in [v for v in ["Emp", "HirA", "Sep"] if v in y and y[v].notna().any()]:
        d = log_outcome(y, var)
        fit = pf.feols(f"ly ~ i(rel, {EXPO}, ref={REF_K}) | si + st", data=d,
                       weights="w", vcov={"CRV1": "naics3"})
        coefs.append(event_coefs(fit, f"young_{var}"))
        d = win(d)
        d["Epost"] = d[EXPO] * d["post"]
        fp = pf.feols("ly ~ Epost | si + st", data=d, weights="w", vcov={"CRV1": "naics3"})
        pooled_res[var] = pooled(fp, ["Epost"])
    # Top-quintile version (closest to Tucker 2026)
    d = log_outcome(y, "Emp")
    d["top"] = (d["exp_quintile"] == 5).astype(int)
    fit = pf.feols(f"ly ~ i(rel, top, ref={REF_K}) | si + st", data=d,
                   weights="w", vcov={"CRV1": "naics3"})
    coefs.append(event_coefs(fit, "young_Emp_topq"))
    d = win(d)
    d["toppost"] = d["top"] * d["post"]
    fp = pf.feols("ly ~ toppost | si + st", data=d, weights="w", vcov={"CRV1": "naics3"})
    pooled_res["Emp_topq"] = pooled(fp, ["toppost"])
    return pd.concat(coefs), pooled_res


def model_ddd(panel):
    """Eq. (2): triple difference young vs. older."""
    d0 = ddd_panel(panel)
    d0["EY"] = d0[EXPO] * d0["young"]
    coefs, res = [], {}
    for var in ["Emp", "HirA"]:
        d = log_outcome(d0, var, keys=("sia",))
        fit = pf.feols(f"ly ~ i(rel, EY, ref={REF_K}) | sia + sit + sat", data=d,
                       weights="w", vcov={"CRV1": "naics3"})
        coefs.append(event_coefs(fit, f"ddd_{var}"))
        d = win(d)
        d["EYpost"] = d["EY"] * d["post"]
        fp = pf.feols("ly ~ EYpost | sia + sit + sat", data=d, weights="w",
                      vcov={"CRV1": "naics3"})
        res[var] = pooled(fp, ["EYpost"])
    return pd.concat(coefs), res


def model_heterogeneity(panel):
    """Eq. (3): is the decline concentrated in high-pay / high-training industries?"""
    res = {}
    y = young_panel(panel)
    d0 = ddd_panel(panel)
    for hname, col in [("wage", "wage_terc"), ("train", "train_terc"), ("degree", "degree_terc")]:
        for var in ["Emp", "HirA"]:
            # Difference-in-differences, young only
            d = win(log_outcome(y, var))
            d["H"] = (d[col] == 3).astype(int)
            d["Epost"] = d[EXPO] * d["post"]
            d["EpostH"] = d["Epost"] * d["H"]
            d["Hpost"] = d["H"] * d["post"]
            f = pf.feols("ly ~ Epost + EpostH + Hpost | si + st", data=d, weights="w",
                         vcov={"CRV1": "naics3"})
            res[(hname, var, "DD")] = pooled(f, ["Epost", "EpostH"])
            res[(hname, var, "DD")]["Total"] = lincom(f, "Epost", "EpostH")
            # Triple difference version
            d = win(log_outcome(d0, var, keys=("sia",)))
            d["H"] = (d[col] == 3).astype(int)
            d["EYpost"] = d[EXPO] * d["young"] * d["post"]
            d["EYpostH"] = d["EYpost"] * d["H"]
            d["YpostH"] = d["young"] * d["post"] * d["H"]
            f = pf.feols("ly ~ EYpost + EYpostH + YpostH | sia + sit + sat", data=d,
                         weights="w", vcov={"CRV1": "naics3"})
            res[(hname, var, "DDD")] = pooled(f, ["EYpost", "EYpostH"])
            res[(hname, var, "DDD")]["Total"] = lincom(f, "EYpost", "EYpostH")
    # Exposure effect separately within each pay tercile (young, DD)
    d = win(log_outcome(y, "Emp"))
    for k in (1, 2, 3):
        d[f"Epost_T{k}"] = d[EXPO] * d["post"] * (d["wage_terc"] == k)
        d[f"post_T{k}"] = d["post"] * (d["wage_terc"] == k)
    f = pf.feols("ly ~ Epost_T1 + Epost_T2 + Epost_T3 + post_T2 + post_T3 | si + st",
                 data=d, weights="w", vcov={"CRV1": "naics3"})
    res["by_wage_tercile"] = pooled(f, ["Epost_T1", "Epost_T2", "Epost_T3"])
    return res


def model_reallocation(panel, ind):
    """Eq. (4): state-level reallocation of young workers toward low-wage industries."""
    p = panel[panel["agegrp"].isin([YOUNG, *OLDER])].dropna(subset=["Emp"])
    # Keep state-industry cells observed in every quarter to avoid composition
    # changes from suppression
    nq = p["t"].nunique()
    full = p.groupby(["state", "naics3", "agegrp"])["t"].transform("nunique") == nq
    p = p[full]
    p["grp"] = np.where(p["agegrp"] == YOUNG, "young", "older")
    p["low"] = (p["wage_terc"] == 1)
    keys = ["state", "t", "rel", "year", "quarter", "grp"]
    tot = p.groupby(keys)["Emp"].sum()
    low = p[p["low"]].groupby(keys)["Emp"].sum()
    s = pd.DataFrame({"tot": tot, "low": low}).reset_index()
    s["share_low"] = 100 * s["low"] / s["tot"]
    s["ln_low"] = np.log(s["low"])
    s["ln_tot"] = np.log(s["tot"])

    # State exposure: 2019 young-employment-weighted mean industry exposure
    y19 = p[(p["grp"] == "young") & (p["year"] == 2019)].groupby(["state", "naics3"])["Emp"].mean()
    y19 = y19.reset_index().merge(ind[["naics3", "dv_rating_beta"]], on="naics3")
    ebar = y19.groupby("state").apply(lambda g: np.average(g["dv_rating_beta"], weights=g["Emp"]),
                                      include_groups=False).rename("Ebar")
    ebar = ((ebar - ebar.mean()) / ebar.std()).rename("Ebar_z").reset_index()
    s = s.merge(ebar, on="state")
    for c in ["share_low", "ln_low", "ln_tot"]:
        s = deseason(s, c, ["state", "grp"])
    s["post"] = (s["rel"] >= 0).astype(int)
    s["Epost"] = s["Ebar_z"] * s["post"]
    s.to_csv(TAB / "state_shares.csv", index=False)

    coefs, res = [], {}
    sy = s[s["grp"] == "young"]
    for outc in ["share_low", "ln_low", "ln_tot"]:
        fit = pf.feols(f"{outc} ~ i(rel, Ebar_z, ref={REF_K}) | state + t", data=sy,
                       vcov={"CRV1": "state"})
        coefs.append(event_coefs(fit, f"realloc_young_{outc}"))
        fp = pf.feols(f"{outc} ~ Epost | state + t", data=win(sy), vcov={"CRV1": "state"})
        res[("young", outc)] = pooled(fp, ["Epost"])
        # Window starting 2022q1, after the COVID-era recovery of low-wage services
        fp = pf.feols(f"{outc} ~ Epost | state + t", data=sy[sy["rel"] >= -3],
                      vcov={"CRV1": "state"})
        res[("young22", outc)] = pooled(fp, ["Epost"])
    # Young minus older share: differences out state-wide shifts in industry mix
    wide = s.pivot_table(index=["state", "t", "rel", "Ebar_z", "post", "Epost"],
                         columns="grp", values="share_low").reset_index()
    wide["gap"] = wide["young"] - wide["older"]
    fit = pf.feols(f"gap ~ i(rel, Ebar_z, ref={REF_K}) | state + t", data=wide,
                   vcov={"CRV1": "state"})
    coefs.append(event_coefs(fit, "realloc_gap"))
    fp = pf.feols("gap ~ Epost | state + t", data=win(wide), vcov={"CRV1": "state"})
    res[("gap", "share_low")] = pooled(fp, ["Epost"])
    fp = pf.feols("gap ~ Epost | state + t", data=wide[wide["rel"] >= -3], vcov={"CRV1": "state"})
    res[("gap22", "share_low")] = pooled(fp, ["Epost"])
    return pd.concat(coefs), res


def robustness(panel):
    """Pooled DiD for young employment under alternative choices."""
    full = young_panel(panel)
    base = full
    specs = {}

    def run(d, expo=EXPO, w="w", start=POOL_START):
        d = log_outcome(d, "Emp")
        d = d[d["rel"] >= start].copy()
        d["Epost"] = d[expo] * d["post"]
        f = pf.feols("ly ~ Epost | si + st", data=d, weights=w, vcov={"CRV1": "naics3"})
        return pooled(f, ["Epost"])

    specs["Baseline (2021q1--2025q4)"] = run(base)
    specs["Full sample (2017q1--2025q4)"] = run(full, start=-99)
    specs["Window from 2022q1"] = run(full, start=-3)
    specs["Human-rated exposure"] = run(base, expo="human_rating_beta_z")
    specs["Drop Information \\& Finance"] = run(base[~base["naics3"].str[:2].isin(["51", "52"])])
    specs["Unweighted"] = run(base.assign(one=1.0), w="one")
    specs["Ages 25--34"] = run(young_panel(panel, "A04"))
    pre = base[base["rel"] < 0].copy()
    pre["post"] = (pre["rel"] >= -4).astype(int)  # placebo: ChatGPT "released" in 2021q4
    specs["Placebo date 2021q4 (pre-period only)"] = run(pre)
    return specs


def main() -> None:
    panel, ind = load()
    print("Event studies...", flush=True)
    es, es_pooled = model_event_study(panel)
    print("Triple difference...", flush=True)
    dd, dd_pooled = model_ddd(panel)
    print("Heterogeneity...", flush=True)
    het = model_heterogeneity(panel)
    print("Reallocation...", flush=True)
    ra, ra_pooled = model_reallocation(panel, ind)
    print("Robustness...", flush=True)
    rob = robustness(panel)

    pd.concat([es, dd, ra]).to_csv(TAB / "coefs_event.csv", index=False)

    # ---- Table 2: main pooled estimates --------------------------------------
    dd_vars = [v for v in ["Emp", "HirA", "Sep"] if v in es_pooled]
    names = {"Emp": "Employment", "HirA": "Hires", "Sep": "Separations"}
    cols = [f"{names[v]} (DD)" for v in dd_vars] + ["Employment (DDD)", "Hires (DDD)"]
    cells = [es_pooled[v]["Epost"] for v in dd_vars] + [dd_pooled["Emp"]["EYpost"],
                                                       dd_pooled["HirA"]["EYpost"]]
    ns = [es_pooled[v]["N"] for v in dd_vars] + [dd_pooled["Emp"]["N"], dd_pooled["HirA"]["N"]]
    tex_table([("Exposure $\\times$ Post", cells), ("N", ns)], cols, TAB / "tab_main.tex")

    # ---- Table 3: heterogeneity --------------------------------------------
    cols, b1, b2, bt, ns = [], [], [], [], []
    for h, lab in [("wage", "Pay"), ("train", "Training"), ("degree", "Degree")]:
        for spec in ["DD", "DDD"]:
            r = het[(h, "Emp", spec)]
            k1, k2 = ("Epost", "EpostH") if spec == "DD" else ("EYpost", "EYpostH")
            cols.append(f"{lab} ({spec})")
            b1.append(r[k1]); b2.append(r[k2]); bt.append(r["Total"]); ns.append(r["N"])
    tex_table([("$\\beta_1$: Exposure $\\times$ Post (other industries)", b1),
               ("$\\beta_2$: $\\times$ High (difference)", b2),
               ("$\\beta_1+\\beta_2$: total effect in high group", bt), ("N", ns)],
              cols, TAB / "tab_het.tex")

    bt = het["by_wage_tercile"]
    tex_table([("Exposure $\\times$ Post", [bt["Epost_T1"], bt["Epost_T2"], bt["Epost_T3"]]),
               ("N", [bt["N"]] * 3)],
              ["Low-pay tercile", "Middle tercile", "High-pay tercile"], TAB / "tab_terciles.tex")

    # ---- Table 4: reallocation (two estimation windows) ------------------
    def rrow(tag, gtag):
        return [ra_pooled[(tag, "share_low")]["Epost"], ra_pooled[(gtag, "share_low")]["Epost"],
                ra_pooled[(tag, "ln_low")]["Epost"], ra_pooled[(tag, "ln_tot")]["Epost"]]
    tex_table([("Window 2021q1--2025q4", rrow("young", "gap")),
               ("Window 2022q1--2025q4", rrow("young22", "gap22")),
               ("#Observations (state $\\times$ quarter)",
                [f"{ra_pooled[('young', 'share_low')]['N']:,} / {ra_pooled[('young22', 'share_low')]['N']:,}"] * 4)],
              ["Low-pay share", "Young $-$ older share", "ln low-pay emp.", "ln total emp."],
              TAB / "tab_realloc.tex")

    # ---- Table 5: robustness -----------------------------------------------
    lines = [r"\begin{tabular}{lcccc}", r"\toprule",
             r"Specification & Estimate & S.E. & $p$-value & $N$ \\", r"\midrule"]
    for name, r in rob.items():
        b, se, p = r["Epost"]
        lines.append(f"{name} & {b:.4f}{stars(p)} & {se:.4f} & {p:.3f} & {r['N']:,} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "tab_robust.tex").write_text("\n".join(lines) + "\n")

    # Machine-readable dump of every pooled number
    flat = []
    for name, d in [("es", es_pooled), ("ddd", dd_pooled), ("ra", ra_pooled), ("rob", rob)]:
        for k, r in d.items():
            for term, v in r.items():
                if term != "N":
                    flat.append({"block": name, "spec": str(k), "term": term,
                                 "b": v[0], "se": v[1], "p": v[2], "N": r["N"]})
    for k, r in het.items():
        for term, v in r.items():
            if term != "N":
                flat.append({"block": "het", "spec": str(k), "term": term,
                             "b": v[0], "se": v[1], "p": v[2], "N": r["N"]})
    pd.DataFrame(flat).to_csv(TAB / "all_pooled_estimates.csv", index=False)
    print(pd.DataFrame(flat).to_string())


if __name__ == "__main__":
    main()
