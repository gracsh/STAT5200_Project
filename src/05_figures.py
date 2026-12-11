"""Descriptive statistics and figures.

Figures
  fig1_raw_trends.pdf      young employment & hires by exposure quintile, indexed to 2022q3
  fig2_es_young.pdf        event study, eq. (1): employment and hires of 22-24 year olds
  fig3_ddd.pdf             event study, eq. (2): young vs. older
  fig4_realloc.pdf         event study, eq. (4): low-pay share of young employment
Tables
  tab_desc.tex             industry characteristics by exposure quintile
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import FIG, PROC, TAB, YOUNG

plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})
BLUE, ORANGE, GREY = "#1f5aa6", "#d9822b", "#7f7f7f"


def tq_label(t: int) -> str:
    return f"{t // 4}q{t % 4 + 1}"


def plot_es(ax, d, color, label, marker="o", ls="-"):
    """Point estimates as a line with markers; 95% CI as a shaded band."""
    d = d.sort_values("k")
    ax.fill_between(d["k"], d["lo"], d["hi"], color=color, alpha=0.18, lw=0,
                    label="95% CI")
    ax.plot(d["k"], d["b"], color=color, ls=ls, lw=1.3, marker=marker, ms=4,
            mfc=color, mec=color, label=label)


def finish_es(ax, ylabel):
    ax.axhline(0, color="black", lw=0.6)
    ax.axvline(-0.5, color=GREY, ls=":", lw=1.0)
    ax.set_xlabel("Quarters relative to 2022q4 (ChatGPT release)")
    ax.set_ylabel(ylabel)


def bottom_legend(fig, axes, labels=None):
    """One legend for the whole figure, centred under the panels."""
    handles, labs = [], []
    for ax in axes:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labs:
                handles.append(h); labs.append(l)
    fig.legend(handles, labels or labs, loc="lower center", ncol=len(handles),
               frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1))


def fig_raw(panel, ind):
    y = panel[panel["agegrp"] == YOUNG].merge(ind[["naics3", "exp_quintile"]], on="naics3")
    y = y.dropna(subset=["Emp", "HirA"])
    # balanced cells only, so composition does not drift
    nq = y["t"].nunique()
    y = y[y.groupby(["state", "naics3"])["t"].transform("nunique") == nq]
    agg = y.groupby(["exp_quintile", "t"])[["Emp", "HirA"]].sum().reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, var, title in zip(axes, ["Emp", "HirA"], ["Employment, ages 22-24", "Hires, ages 22-24"]):
        styles = {1: dict(color=GREY, ls="--", marker="s", mfc="white",
                          label="Least exposed quintile"),
                  5: dict(color=BLUE, ls="-", marker="o", mfc=BLUE,
                          label="Most exposed quintile")}
        for q in (1, 5):
            s = agg[agg["exp_quintile"] == q].set_index("t")[var]
            # four-quarter moving average removes seasonality in the raw counts
            s = s.rolling(4).mean().dropna()
            base = s.loc[2022 * 4 + 2]
            st = styles[q]
            ax.plot(s.index, 100 * s / base, color=st["color"], ls=st["ls"], lw=1.3,
                    marker=st["marker"], ms=4, mfc=st["mfc"], mec=st["color"],
                    label=st["label"])
        ticks = [t for t in s.index if t % 4 == 0]
        ax.set_xticks(ticks[::2], [str(t // 4) for t in ticks[::2]])
        ax.axvline(2022 * 4 + 3, color=GREY, ls=":", lw=1.0)
        ax.set_title(title)
        ax.set_ylabel("Index, 2022q3 = 100 (4-qtr avg)")
    bottom_legend(fig, axes[:1])
    fig.savefig(FIG / "fig1_raw_trends.pdf")


def fig_event(coefs):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, var, title in zip(axes, ["Emp", "HirA"], ["Employment", "Hires"]):
        plot_es(ax, coefs[coefs["model"] == f"young_{var}"], BLUE, "Estimate, ages 22-24")
        finish_es(ax, "Effect of +1 s.d. exposure (log points)")
        ax.set_title(title)
    bottom_legend(fig, axes[:1])
    fig.savefig(FIG / "fig2_es_young.pdf")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, var, title in zip(axes, ["Emp", "HirA"], ["Employment", "Hires"]):
        plot_es(ax, coefs[coefs["model"] == f"ddd_{var}"], ORANGE, "Estimate, 22-24 vs. 35-54",
                marker="s", ls="--")
        finish_es(ax, "Young $-$ older, per +1 s.d. exposure")
        ax.set_title(title)
    bottom_legend(fig, axes[:1])
    fig.savefig(FIG / "fig3_ddd.pdf")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    plot_es(axes[0], coefs[coefs["model"] == "realloc_young_share_low"], BLUE, "Ages 22-24")
    axes[0].collections[-1].set_label("95% CI (ages 22-24)")
    finish_es(axes[0], "Percentage points")
    axes[0].set_title("Low-pay share of young employment")
    plot_es(axes[1], coefs[coefs["model"] == "realloc_gap"], ORANGE, "Young $-$ older",
            marker="^", ls="--")
    axes[1].collections[-1].set_label("95% CI (young $-$ older)")
    finish_es(axes[1], "Percentage points")
    axes[1].set_title("Young minus older low-pay share")
    bottom_legend(fig, axes)
    fig.savefig(FIG / "fig4_realloc.pdf")


def tab_desc(panel, ind):
    y19 = panel[(panel["year"] == 2019)]
    young = y19[y19["agegrp"] == YOUNG].groupby("naics3")[["Emp", "HirA"]].mean()
    allage = y19[y19["agegrp"] == "A00"].groupby("naics3")["Emp"].mean().rename("EmpAll")
    d = ind.set_index("naics3").join(young).join(allage)
    d["young_share"] = 100 * d["Emp"] / d["EmpAll"]
    d["hire_rate"] = 100 * d["HirA"] / d["Emp"]
    rows = []
    for q, g in d.groupby("exp_quintile"):
        w = g["EmpAll"]
        rows.append({
            "Quintile": int(q), "Industries": len(g),
            "Exposure (beta)": np.average(g["dv_rating_beta"], weights=w),
            "Monthly earnings 2019 (\\$)": np.average(g["earn_2019"], weights=w),
            "OJT months": np.average(g["ojt_months"], weights=w),
            "BA-required share": np.average(g["ba_required"], weights=w),
            "Share aged 22--24 (\\%)": np.average(g["young_share"], weights=w),
            "Young hire rate (\\%)": np.average(g["hire_rate"], weights=g["Emp"]),
        })
    t = pd.DataFrame(rows)
    fmt = {"Exposure (beta)": "{:.2f}", "Monthly earnings 2019 (\\$)": "{:,.0f}",
           "OJT months": "{:.1f}", "BA-required share": "{:.2f}",
           "Share aged 22--24 (\\%)": "{:.1f}", "Young hire rate (\\%)": "{:.1f}"}
    lines = [r"\begin{tabular}{l" + "c" * 5 + "}", r"\toprule",
             " & " + " & ".join(f"Q{q}" for q in t["Quintile"]) + r" \\", r"\midrule"]
    for c in ["Industries", *fmt]:
        vals = [str(v) if c == "Industries" else fmt[c].format(v) for v in t[c]]
        lines.append(c + " & " + " & ".join(vals) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "tab_desc.tex").write_text("\n".join(lines) + "\n")
    t.to_csv(TAB / "tab_desc.csv", index=False)
    top = ind.sort_values("dv_rating_beta", ascending=False)
    pd.concat([top.head(8), top.tail(8)])[["naics3", "naics_title", "dv_rating_beta",
                                           "earn_2019", "ojt_months"]].to_csv(
        TAB / "most_least_exposed.csv", index=False)


def main():
    panel = pd.read_parquet(PROC / "qwi_panel.parquet")
    ind = pd.read_csv(PROC / "industry_measures_full.csv", dtype={"naics3": str})
    coefs = pd.read_csv(TAB / "coefs_event.csv")
    tab_desc(panel, ind)
    fig_raw(panel, ind)
    fig_event(coefs)
    print("Figures and descriptive table written.")


if __name__ == "__main__":
    main()
