from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from statsmodels.stats.proportion import proportions_ztest


ROOT = Path(__file__).resolve().parent
HISTORIC_CSV = ROOT / "Historic Campaign Data - Sheet1.csv"
BRAND_LIFT_CSV = ROOT / "Brand Lift Study Results - Sheet1.csv"
CREATIVE_CSV = ROOT / "Creative Performance Report - Sheet1.csv"

OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"


@dataclass(frozen=True)
class SlideInputs:
    markets: list[str]
    budget_usd: float
    duration_weeks: int


def _coerce_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    hist = pd.read_csv(HISTORIC_CSV)
    brand = pd.read_csv(BRAND_LIFT_CSV)
    creative = pd.read_csv(CREATIVE_CSV)

    hist = _coerce_numeric(hist, ["Spend_USD", "Impressions", "Reach", "Conversions"])
    brand = _coerce_numeric(
        brand,
        [
            "Control_Responses",
            "Control_Consideration",
            "Exposed_Responses",
            "Exposed_Consideration",
            "Control_Rate",
            "Exposed_Rate",
            "Relative_Lift",
        ],
    )
    creative = _coerce_numeric(
        creative,
        [
            "Point_Est_Awareness",
            "Point_Est_Consideration",
            "Point_Est_Purchase_Intent",
        ],
    )
    return hist, brand, creative


def add_significance_and_lift(brand: pd.DataFrame) -> pd.DataFrame:
    df = brand.copy()
    df["Absolute_Lift"] = df["Exposed_Rate"] - df["Control_Rate"]

    p_values = []
    z_stats = []
    for row in df.itertuples(index=False):
        # Use getattr for robust access (and to keep type checkers happy).
        counts = [
            getattr(row, "Control_Consideration"),
            getattr(row, "Exposed_Consideration"),
        ]
        nobs = [getattr(row, "Control_Responses"), getattr(row, "Exposed_Responses")]
        z, p = proportions_ztest(counts, nobs)
        z_stats.append(float(z))
        p_values.append(float(p))

    df["z_stat"] = z_stats
    df["p_value"] = p_values
    df["is_significant"] = df["p_value"] < 0.05
    return df


def compute_efficiency(hist: pd.DataFrame) -> pd.DataFrame:
    agg = (
        hist.groupby(["Market", "Channel"], as_index=False)
        .agg(
            {
                "Spend_USD": "sum",
                "Impressions": "sum",
                "Reach": "sum",
                "Conversions": "sum",
            }
        )
        .copy()
    )
    agg["CPA"] = agg["Spend_USD"] / agg["Conversions"]
    agg["CPM"] = agg["Spend_USD"] / agg["Impressions"] * 1000
    agg["CPR"] = agg["Spend_USD"] / agg["Reach"] * 1000
    return pd.DataFrame(agg)


def compute_cplu(hist: pd.DataFrame, brand_sig: pd.DataFrame) -> pd.DataFrame:
    hist_cmc = (
        hist.groupby(["Campaign_Name", "Market", "Channel"], as_index=False)
        .agg(
            {
                "Spend_USD": "sum",
                "Reach": "sum",
                "Impressions": "sum",
                "Conversions": "sum",
            }
        )
        .copy()
    )

    joined = hist_cmc.merge(
        brand_sig[
            [
                "Campaign_Name",
                "Market",
                "Channel",
                "Control_Rate",
                "Exposed_Rate",
                "Relative_Lift",
                "Absolute_Lift",
                "p_value",
                "is_significant",
            ]
        ],
        on=["Campaign_Name", "Market", "Channel"],
        how="left",
    )

    sig = joined[joined["is_significant"] == True].copy()  # noqa: E712
    sig["lifted_users"] = sig["Absolute_Lift"] * sig["Reach"]
    sig["CPLU"] = sig["Spend_USD"] / sig["lifted_users"]
    return pd.DataFrame(sig)


def compute_creative_summary(creative: pd.DataFrame) -> pd.DataFrame:
    df = creative.rename(
        columns={
            "Point_Est_Awareness": "Awareness_Lift",
            "Point_Est_Consideration": "Consideration_Lift",
            "Point_Est_Purchase_Intent": "Purchase_Intent_Lift",
        }
    ).copy()
    seg = df[df["Age_Group"] == "18-24"].copy()
    avg = (
        seg.groupby("Creative_Name", as_index=False)[
            ["Awareness_Lift", "Consideration_Lift", "Purchase_Intent_Lift"]
        ]
        .mean()
        .sort_values("Consideration_Lift", ascending=False)
    )
    return pd.DataFrame(avg)


def setup_plot_style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.dpi": 140,
            "savefig.dpi": 140,
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
        }
    )


def plot_cpa_by_channel(eff: pd.DataFrame) -> Path:
    df = (
        eff.groupby("Channel", as_index=False)
        .agg({"Spend_USD": "sum", "Conversions": "sum"})
        .copy()
    )
    df["CPA"] = df["Spend_USD"] / df["Conversions"]
    df = df.sort_values("CPA")

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.barplot(
        data=df,
        x="Channel",
        y="CPA",
        hue="Channel",
        ax=ax,
        palette="viridis",
        legend=False,
    )
    ax.set_title("Historic efficiency: CPA by channel (lower is better)")
    ax.set_ylabel("CPA (USD per signup)")
    ax.set_xlabel("")
    for i, v in enumerate(df["CPA"].tolist()):
        ax.text(i, v, f"{v:,.2f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()

    out = FIG_DIR / "cpa_by_channel.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_market_mix(hist: pd.DataFrame) -> Path:
    m = (
        hist.groupby("Market", as_index=False)
        .agg({"Spend_USD": "sum", "Conversions": "sum"})
        .copy()
    )
    m["Share_Conv"] = m["Conversions"] / m["Conversions"].sum()
    m["Share_Spend"] = m["Spend_USD"] / m["Spend_USD"].sum()
    m = m.sort_values("Share_Conv", ascending=False)

    plot_df = m.melt(
        id_vars=["Market"], value_vars=["Share_Spend", "Share_Conv"], var_name="Metric"
    )
    plot_df["Metric"] = plot_df["Metric"].map(
        {"Share_Spend": "Spend share", "Share_Conv": "Signup share"}
    )

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.barplot(data=plot_df, x="Market", y="value", hue="Metric", ax=ax)
    ax.set_title("Market mix: spend share vs signup share")
    ax.set_ylabel("Share")
    ax.set_xlabel("")
    ax.yaxis.set_major_formatter(lambda x, pos: f"{x:.0%}")
    ax.legend(title="")
    fig.tight_layout()

    out = FIG_DIR / "market_mix.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_cplu_by_channel(cplu: pd.DataFrame) -> Path:
    df = cplu.copy()
    df = df.replace([pd.NA, float("inf"), -float("inf")], pd.NA)
    df = df.dropna(subset=["CPLU"])

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.boxplot(
        data=df,
        x="Channel",
        y="CPLU",
        hue="Channel",
        ax=ax,
        palette="Set2",
        legend=False,
    )
    ax.set_title("Brand lift efficiency: CPLU by channel (significant studies only)")
    ax.set_ylabel("CPLU (USD per lifted user)")
    ax.set_xlabel("")
    fig.tight_layout()

    out = FIG_DIR / "cplu_by_channel.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_creative_consideration(creative_avg_18_24: pd.DataFrame) -> Path:
    df = creative_avg_18_24.sort_values("Consideration_Lift", ascending=True)

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.barplot(
        data=df,
        y="Creative_Name",
        x="Consideration_Lift",
        hue="Creative_Name",
        ax=ax,
        palette="mako",
        legend=False,
    )
    ax.set_title("Creative testing (18-24): average consideration lift")
    ax.set_xlabel("Consideration lift (points)")
    ax.set_ylabel("")
    fig.tight_layout()

    out = FIG_DIR / "creative_consideration_18_24.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def write_outputs(
    eff: pd.DataFrame,
    brand_sig: pd.DataFrame,
    cplu: pd.DataFrame,
    creative_avg: pd.DataFrame,
) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    eff.to_csv(OUT_DIR / "historic_efficiency_market_channel.csv", index=False)
    brand_sig.to_csv(OUT_DIR / "brand_lift_with_significance.csv", index=False)
    cplu.to_csv(OUT_DIR / "cplu_significant_joined.csv", index=False)
    creative_avg.to_csv(OUT_DIR / "creative_avg_lift_18_24.csv", index=False)


def fmt_usd(x: float) -> str:
    return f"${x:,.0f}"


def fmt_num(x: float) -> str:
    return f"{x:,.0f}"


def fmt_dec(x: float) -> str:
    return f"{x:,.2f}"


def generate_slides(
    inputs: SlideInputs,
    hist: pd.DataFrame,
    eff: pd.DataFrame,
    brand_sig: pd.DataFrame,
    cplu: pd.DataFrame,
    creative_avg: pd.DataFrame,
    fig_paths: dict[str, Path],
) -> Path:
    # Key rollups used for narrative
    by_channel = (
        eff.groupby("Channel", as_index=False)
        .agg(
            {
                "Spend_USD": "sum",
                "Conversions": "sum",
                "Reach": "sum",
                "Impressions": "sum",
            }
        )
        .copy()
    )
    by_channel["CPA"] = by_channel["Spend_USD"] / by_channel["Conversions"]
    by_channel = by_channel.sort_values("CPA")

    by_market = (
        hist.groupby("Market", as_index=False)
        .agg({"Spend_USD": "sum", "Conversions": "sum", "Reach": "sum"})
        .copy()
    )
    by_market["CPA"] = by_market["Spend_USD"] / by_market["Conversions"]
    by_market["Conv_per_reach"] = by_market["Conversions"] / by_market["Reach"]
    by_market = by_market.sort_values("Conv_per_reach", ascending=False)

    sig_n = int(brand_sig["is_significant"].sum())
    total_n = int(len(brand_sig))
    sig_rate_display = float(
        (brand_sig[brand_sig["Channel"] == "Display"]["is_significant"].mean())
    )

    cplu_med = cplu.groupby("Channel")["CPLU"].median().sort_values().to_dict()
    cplu_best = cplu.sort_values("CPLU").head(5).copy()

    best_creative = (
        creative_avg.sort_values("Consideration_Lift", ascending=False).head(1).iloc[0]
    )

    out_path = ROOT / "slides.md"

    def rel(p: Path) -> str:
        # Make slide image links portable (repo-relative).
        try:
            return p.relative_to(ROOT).as_posix()
        except Exception:
            return p.as_posix()

    content = f"""---
marp: true
title: Google Step Up Challenge - Data Science Route
theme: default
paginate: true
---

# Gemini Pro Student Campaign

Data-driven strategy from historic performance + brand lift + creative testing.

- Budget: {fmt_usd(inputs.budget_usd)}
- Duration: {inputs.duration_weeks} weeks
- Candidate markets (from data): {", ".join(inputs.markets)}

---

## What We Analyzed (per README.md)

- Historic performance: Spend, Impressions, Reach, Conversions
- Brand lift: Control vs Exposed consideration; z-test significance (p < 0.05)
- Joined spend to lift to compute CPLU (Cost Per Lifted User)
- Creative testing: lift by creative/market/channel for 18-24

---

## Insight 1: Search is the signup efficiency engine

- Best CPA channel overall: `{by_channel.iloc[0]["Channel"]}` at ~{fmt_dec(by_channel.iloc[0]["CPA"])} USD/signup
- Social + YouTube deliver mid CPA (~{fmt_dec(by_channel[by_channel.Channel == "Social"]["CPA"].iloc[0])} / ~{fmt_dec(by_channel[by_channel.Channel == "YouTube"]["CPA"].iloc[0])})
- Display is cheapest reach (low CPM/CPR) but weakest for direct signups (highest CPA)

![CPA by channel]({rel(fig_paths["cpa_by_channel"])})

---

## Insight 2: SA + EG over-index on signups (vs UK + DE)

- Conversion per reach is highest in `{by_market.iloc[0]["Market"]}` and `{by_market.iloc[1]["Market"]}`
- UK + DE are expensive for signups in the historic set (higher CPA, lower conversion per reach)

![Market mix]({rel(fig_paths["market_mix"])})

---

## Insight 3: Brand lift is reliable on YouTube + Social

- Significant studies: {sig_n}/{total_n} ({sig_n / total_n:.0%})
- Significance rate: Display ~{sig_rate_display:.0%}; Social/YouTube 100%
- Median CPLU (lower is better):
  - YouTube: {fmt_dec(cplu_med.get("YouTube", float("nan")))}
  - Social: {fmt_dec(cplu_med.get("Social", float("nan")))}
  - Display: {fmt_dec(cplu_med.get("Display", float("nan")))}

![CPLU by channel]({rel(fig_paths["cplu_by_channel"])})

---

## Insight 4: Best lift efficiency comes from SA/EG on YouTube/Social

Top lowest CPLU examples (significant only):

| Campaign | Market | Channel | CPLU | Absolute lift |
|---|---:|---:|---:|---:|
"""

    for row in cplu_best.itertuples(index=False):
        content += f"| {row.Campaign_Name} | {row.Market} | {row.Channel} | {fmt_dec(row.CPLU)} | {row.Absolute_Lift:.3f} |\n"

    content += f"""

Interpretation: prioritize platforms/markets that produce statistically significant lift at low CPLU.

---

## Insight 5: Creative testing says "Life Hack" wins for 18-24

- Highest avg consideration lift (18-24): `{best_creative["Creative_Name"]}` ({best_creative["Consideration_Lift"]:.2f} points)
- Also strong on awareness and purchase intent across markets/channels in the test set

![Creative consideration lift]({rel(fig_paths["creative_consideration"])})

---

## Recommended 8-Week Plan (3 markets)

Pick markets that maximize lift + signups: **SA + EG + DE**

- SA + EG: strongest historic signup propensity + best CPLU examples
- DE: competitive CPLU on YouTube/Social and adds EU scale; deprioritize UK vs DE on lift efficiency

Channel roles:
- **Search**: capture demand + drive signups efficiently (conversion engine)
- **YouTube + Social**: primary consideration lift (statistically reliable)
- **Display**: cheap reach; use selectively for frequency/retargeting (not a primary lift driver)

---

## Budget Allocation (decision)

We will deploy {fmt_usd(inputs.budget_usd)} total media as follows:

- 55% YouTube + Social (lift)
- 35% Search (signup capture)
- 10% Display (retarget + frequency)

Market split within YouTube+Social:
- SA 40% / EG 40% / DE 20%

---

## Creative & Measurement

Creative:
- Lead with **Life Hack** theme for 18-24 across YouTube/Social
- Localize per market; keep 2nd-best creative as a challenger in each market

Measurement:
- Run brand lift in YouTube + Social; only act on significant results (p < 0.05)
- Track CPLU weekly (Spend / (Reach * Absolute_Lift)) to compare tactics apples-to-apples

---

# Appendix: Reproducible Outputs

- `outputs/brand_lift_with_significance.csv`
- `outputs/historic_efficiency_market_channel.csv`
- `outputs/cplu_significant_joined.csv`
- `outputs/creative_avg_lift_18_24.csv`
- Figures: `outputs/figures/*.png`
"""

    out_path.write_text(content, encoding="utf-8")
    return out_path


def main() -> None:
    inputs = SlideInputs(
        markets=["SA", "EG", "DE"], budget_usd=10_000_000, duration_weeks=8
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    setup_plot_style()

    hist, brand, creative = load_data()
    brand_sig = add_significance_and_lift(brand)
    eff = compute_efficiency(hist)
    cplu = compute_cplu(hist, brand_sig)
    creative_avg = compute_creative_summary(creative)

    write_outputs(eff=eff, brand_sig=brand_sig, cplu=cplu, creative_avg=creative_avg)

    fig_paths = {
        "cpa_by_channel": plot_cpa_by_channel(eff),
        "market_mix": plot_market_mix(hist),
        "cplu_by_channel": plot_cplu_by_channel(cplu),
        "creative_consideration": plot_creative_consideration(creative_avg),
    }

    slides_path = generate_slides(
        inputs=inputs,
        hist=hist,
        eff=eff,
        brand_sig=brand_sig,
        cplu=cplu,
        creative_avg=creative_avg,
        fig_paths=fig_paths,
    )

    print(f"Wrote slides: {slides_path}")
    print(f"Wrote outputs to: {OUT_DIR}")
    print(f"Wrote figures to: {FIG_DIR}")


if __name__ == "__main__":
    main()
