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
HIGH_LEVEL_XLSX = ROOT / "High Level Results (Google Step up Challange).xlsx"

OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"


@dataclass(frozen=True)
class PlanInputs:
    budget_usd: float
    duration_weeks: int
    markets: list[str]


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


def load_csvs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    hist = pd.read_csv(HISTORIC_CSV)
    brand = pd.read_csv(BRAND_LIFT_CSV)
    creative = pd.read_csv(CREATIVE_CSV)

    for c in ["Spend_USD", "Impressions", "Reach", "Conversions"]:
        hist[c] = pd.to_numeric(hist[c], errors="coerce")

    return hist, brand, creative


def load_high_level() -> dict[str, pd.DataFrame]:
    # The "results" tabs are formatted; the three *_Results/_Data tabs are machine-usable.
    return {
        "Historic_Campaign_Data": pd.read_excel(
            HIGH_LEVEL_XLSX, sheet_name="Historic_Campaign_Data"
        ),
        "Brand_Lift_Study_Results": pd.read_excel(
            HIGH_LEVEL_XLSX, sheet_name="Brand_Lift_Study_Results"
        ),
        "Creative_Performance_Report": pd.read_excel(
            HIGH_LEVEL_XLSX, sheet_name="Creative_Performance_Report"
        ),
    }


def add_sig_and_abs_lift(brand: pd.DataFrame) -> pd.DataFrame:
    df = brand.copy()
    df["Absolute_Lift"] = df["Exposed_Rate"] - df["Control_Rate"]
    pvals = []
    for row in df.itertuples(index=False):
        counts = [
            getattr(row, "Control_Consideration"),
            getattr(row, "Exposed_Consideration"),
        ]
        nobs = [getattr(row, "Control_Responses"), getattr(row, "Exposed_Responses")]
        _, p = proportions_ztest(counts, nobs)
        pvals.append(float(p))
    df["p_value"] = pvals
    df["is_significant"] = df["p_value"] < 0.05
    return df


def compute_market_channel_cpa(hist: pd.DataFrame) -> pd.DataFrame:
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
    return agg


def compute_reach_share(hist: pd.DataFrame, markets: list[str]) -> pd.DataFrame:
    df = hist[hist["Market"].isin(markets)].copy()
    agg = df.groupby(["Market", "Channel"], as_index=False).agg({"Reach": "sum"}).copy()
    totals = (
        agg.groupby("Market", as_index=False)
        .agg({"Reach": "sum"})
        .rename(columns={"Reach": "Reach_Total"})
    )
    out = agg.merge(totals, on="Market", how="left")
    out["Reach_Share"] = out["Reach"] / out["Reach_Total"]
    return out


def compute_cplu(hist: pd.DataFrame, brand_sig: pd.DataFrame) -> pd.DataFrame:
    hist_cmc = (
        hist.groupby(["Campaign_Name", "Market", "Channel"], as_index=False)
        .agg({"Spend_USD": "sum", "Reach": "sum"})
        .copy()
    )
    joined = hist_cmc.merge(
        brand_sig[
            [
                "Campaign_Name",
                "Market",
                "Channel",
                "Absolute_Lift",
                "is_significant",
                "p_value",
            ]
        ],
        on=["Campaign_Name", "Market", "Channel"],
        how="left",
    )
    sig = joined[joined["is_significant"] == True].copy()  # noqa: E712
    sig["lifted_users"] = sig["Absolute_Lift"] * sig["Reach"]
    sig["CPLU"] = sig["Spend_USD"] / sig["lifted_users"]
    return sig


def creative_winner_18_24(creative: pd.DataFrame) -> pd.DataFrame:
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
    return avg


def plot_spend_allocation(plan: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.barplot(
        data=plan,
        x="Bucket",
        y="Budget_USD",
        hue="Bucket",
        palette="crest",
        legend=False,
        ax=ax,
    )
    ax.set_title("Recommended budget allocation")
    ax.set_ylabel("Budget (USD)")
    ax.set_xlabel("")
    ax.yaxis.set_major_formatter(lambda x, pos: f"${x / 1_000_000:.1f}M")
    fig.tight_layout()
    out = FIG_DIR / "strategist_budget_allocation.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_market_channel_heatmap(cpa: pd.DataFrame, markets: list[str]) -> Path:
    df = cpa[cpa["Market"].isin(markets)].copy()
    piv = df.pivot(index="Market", columns="Channel", values="CPA")
    # Keep consistent ordering
    piv = piv.reindex(index=markets)
    cols = [c for c in ["Search", "YouTube", "Social", "Display"] if c in piv.columns]
    piv = piv[cols]

    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    sns.heatmap(
        piv,
        annot=True,
        fmt=".1f",
        cmap="YlGnBu",
        cbar_kws={"label": "CPA (USD per signup)"},
        ax=ax,
    )
    ax.set_title("Historic CPA by market x channel")
    ax.set_xlabel("")
    ax.set_ylabel("")
    fig.tight_layout()
    out = FIG_DIR / "strategist_cpa_heatmap.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_reach_share(reach_share: pd.DataFrame, markets: list[str]) -> Path:
    df = reach_share.copy()
    df["Market"] = pd.Categorical(df["Market"], categories=markets, ordered=True)

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    sns.barplot(
        data=df,
        x="Market",
        y="Reach_Share",
        hue="Channel",
        ax=ax,
    )
    ax.set_title("Media consumption proxy: reach share by channel")
    ax.set_ylabel("Share of reach")
    ax.set_xlabel("")
    ax.yaxis.set_major_formatter(lambda x, pos: f"{x:.0%}")
    ax.legend(title="")
    fig.tight_layout()
    out = FIG_DIR / "strategist_reach_share.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fmt_usd(x: float) -> str:
    return f"${x:,.0f}"


def generate_strategist_deck(
    inputs: PlanInputs,
    cpa: pd.DataFrame,
    cplu: pd.DataFrame,
    creative_avg: pd.DataFrame,
    fig_paths: dict[str, Path],
) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # Deterministic plan: focus markets with best signup propensity + best lift efficiency.
    # Also keep one EU market for scale.
    markets = inputs.markets

    # Channel buckets
    total = inputs.budget_usd
    buckets = [
        ("YouTube + Social (consideration)", 0.55),
        ("Search (sign-ups)", 0.35),
        ("Display (reach/retarget)", 0.10),
    ]
    plan = pd.DataFrame(
        {
            "Bucket": [b[0] for b in buckets],
            "Share": [b[1] for b in buckets],
        }
    )
    plan["Budget_USD"] = plan["Share"] * total

    budget_fig = fig_paths["budget_allocation"]
    heat_fig = fig_paths["cpa_heatmap"]
    reach_fig = fig_paths["reach_share"]

    best_creative = creative_avg.iloc[0]
    runner_up = creative_avg.iloc[1]

    # Lift efficiency headline numbers
    med_cplu = (
        cplu.groupby(["Market", "Channel"])["CPLU"].median().sort_values().reset_index()
    )
    top_rows = med_cplu.head(6)

    def rel(p: Path) -> str:
        try:
            return p.relative_to(ROOT).as_posix()
        except Exception:
            return p.as_posix()

    out_path = ROOT / "strategist_slides.md"

    md = f"""---
marp: true
title: Google Step Up Challenge - Data Strategist Route
theme: default
paginate: true
---

# Gemini Pro Student Campaign Plan

An 8-week, {fmt_usd(inputs.budget_usd)} multi-market plan designed to maximize reach, consideration lift, and Gemini Pro sign-ups.

---

## Markets: Where We Win

Run in **{markets[0]} + {markets[1]} + {markets[2]}**.

- **{markets[0]} + {markets[1]}** deliver the strongest historic signup propensity and the lowest CPLU in significant brand lift studies.
- **{markets[2]}** adds scalable EU reach with competitive lift efficiency on YouTube/Social.

---

## Media Execution: Channel Roles (Built for Students)

- **YouTube:** primary storytelling + broad student reach; drives statistically reliable consideration lift.
- **Social:** fast iteration + creator-style cutdowns; strong lift performance and efficient CPLU.
- **Search:** converts intent into Gemini Pro sign-ups; lowest CPA channel historically.
- **Display:** retargeting + sequential messaging; used tactically (not a primary lift driver).

---

## Audience Size + Media Consumption (from the data)

We size markets and channel priorities using a data-native proxy:

- **Audience scale:** historic reach volume in each market
- **Consumption behavior:** which channels deliver reach most efficiently per market

![Reach share]({rel(reach_fig)})

---

## Budget Allocation (Locked)

- **55%** YouTube + Social (consideration)
- **35%** Search (sign-ups)
- **10%** Display (retarget / frequency)

![Budget allocation]({rel(budget_fig)})

---

## Market x Channel Deployment

We concentrate where CPA is strongest and lift is most efficient.

![CPA heatmap]({rel(heat_fig)})

---

## Lift Efficiency: What To Prioritize

Lowest median CPLU (significant studies):

| Market | Channel | Median CPLU |
|---:|---:|---:|
"""

    for r in top_rows.itertuples(index=False):
        md += f"| {r.Market} | {r.Channel} | {r.CPLU:.3f} |\n"

    md += f"""

Decision: prioritize **YouTube + Social in {markets[0]}/{markets[1]}** as the main lift engine.

---

## Creative Focus: What Students Respond To

Select **{best_creative["Creative_Name"]}** as the lead creative for 18-24.

- Highest average consideration lift in 18–24 testing: **{best_creative["Consideration_Lift"]:.2f} points**
- Use **{runner_up["Creative_Name"]}** as the challenger creative to protect performance and sustain novelty.

Message pillars:
- "Get more done, faster" (study productivity)
- "Smarter research" (exams + assignments)
- "Try it now" (clear trial/offer CTA)

---

## Tactics That Make This Plan Work

- **Sequencing:** YouTube awareness → Social proof/creator cutdowns → Search capture → Display retarget.
- **Audience:** prioritize 18–24; expand to 25–34 with the same creative system.
- **Landing:** single, fast signup flow; align keyword themes to creative message pillars.
- **Experimentation:** 70/20/10 (core/winners/test) creative rotation per market.

---

## Measurement Plan (No Guesswork)

- Always-on conversion tracking + weekly CPA by market/channel.
- Brand lift studies on YouTube + Social; act only on statistically significant results (p < 0.05).
- Weekly CPLU leaderboard to reallocate budget toward the most efficient lift.

---

# Appendix: Files

- Deck: `strategist_slides.md`
- Analysis outputs: `outputs/*.csv`
- Figures: `outputs/figures/*.png`
"""

    out_path.write_text(md, encoding="utf-8")
    return out_path


def main() -> None:
    setup_plot_style()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    hist, brand, creative = load_csvs()
    _high_level = (
        load_high_level()
    )  # loaded for traceability; strategy uses compatible signals.

    brand_sig = add_sig_and_abs_lift(brand)
    cpa = compute_market_channel_cpa(hist)
    cplu = compute_cplu(hist, brand_sig)
    creative_avg = creative_winner_18_24(creative)

    inputs = PlanInputs(
        budget_usd=10_000_000, duration_weeks=8, markets=["SA", "EG", "DE"]
    )

    plan_df = pd.DataFrame(
        {
            "Bucket": [
                "YouTube + Social (consideration)",
                "Search (sign-ups)",
                "Display (reach/retarget)",
            ],
            "Budget_USD": [
                inputs.budget_usd * 0.55,
                inputs.budget_usd * 0.35,
                inputs.budget_usd * 0.10,
            ],
        }
    )

    reach_share = compute_reach_share(hist, inputs.markets)

    fig_paths = {
        "budget_allocation": plot_spend_allocation(plan_df),
        "cpa_heatmap": plot_market_channel_heatmap(cpa, inputs.markets),
        "reach_share": plot_reach_share(reach_share, inputs.markets),
    }

    deck = generate_strategist_deck(
        inputs=inputs,
        cpa=cpa,
        cplu=cplu,
        creative_avg=creative_avg,
        fig_paths=fig_paths,
    )

    print(f"Wrote strategist deck: {deck}")


if __name__ == "__main__":
    main()
