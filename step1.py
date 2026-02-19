from __future__ import annotations

from pathlib import Path

import pandas as pd
from statsmodels.stats.proportion import proportions_ztest


ROOT = Path(__file__).resolve().parent
BRAND_LIFT_CSV = ROOT / "Brand Lift Study Results - Sheet1.csv"
OUT_DIR = ROOT / "outputs"


def add_significance(brand_lift: pd.DataFrame) -> pd.DataFrame:
    df = brand_lift.copy()

    df["Absolute_Lift"] = df["Exposed_Rate"] - df["Control_Rate"]

    p_values = []
    z_stats = []
    for row in df.itertuples(index=False):
        counts = [row.Control_Consideration, row.Exposed_Consideration]
        nobs = [row.Control_Responses, row.Exposed_Responses]
        z, p = proportions_ztest(counts, nobs)
        z_stats.append(float(z))
        p_values.append(float(p))

    df["z_stat"] = z_stats
    df["p_value"] = p_values
    df["is_significant"] = df["p_value"] < 0.05
    return df


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    brand = pd.read_csv(BRAND_LIFT_CSV)
    brand_sig = add_significance(brand)

    out_path = OUT_DIR / "brand_lift_with_significance.csv"
    brand_sig.to_csv(out_path, index=False)

    sig_n = int(brand_sig["is_significant"].sum())
    total_n = int(len(brand_sig))
    print(f"Wrote: {out_path}")
    print(f"Significant studies: {sig_n}/{total_n} ({sig_n / total_n:.0%})")
    print("Significance rate by channel:")
    print(
        (
            brand_sig.groupby("Channel")["is_significant"]
            .mean()
            .sort_values(ascending=False)
        ).to_string()
    )


if __name__ == "__main__":
    main()
