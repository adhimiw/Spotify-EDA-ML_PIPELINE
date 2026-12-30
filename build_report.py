"""Build a reproducible figure from the cleaned extract and validation results."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from validate_popularity import OUTPUT, ROOT


def report():
    scores = json.loads((OUTPUT / "metrics.json").read_text())
    data = pd.read_csv(ROOT / "data/spotify_processed.csv")
    by_format = data.groupby("album_type").track_popularity.mean().sort_values()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.3), layout="constrained")
    fig.set_facecolor("#101c22")
    for ax, title, labels, values, limit in [
        (
            axes[0],
            "Average popularity by release format",
            by_format.index.str.title(),
            by_format.values,
            70,
        ),
        (
            axes[1],
            "Mean absolute error on unseen artists",
            ["Boosting", "Training mean"],
            [scores["model"]["MAE"], scores["baseline"]["MAE"]],
            24,
        ),
    ]:
        ax.set_facecolor("#101c22")
        bars = ax.barh(
            labels,
            values,
            height=0.54,
            color=[
                "#61ddb2"
                if i == len(values) - 1 and ax is axes[0] or i == 0 and ax is axes[1]
                else "#8caac4"
                for i in range(len(values))
            ],
        )
        ax.bar_label(bars, padding=6, fmt="%.2f", color="white", fontsize=11)
        ax.set_title(title, color="white", loc="left", pad=18, fontsize=13)
        ax.set_xlim(0, limit)
        ax.spines[:].set_visible(False)
        ax.tick_params(colors="#dce7ed", length=0, pad=9)
        ax.set_xlabel("Popularity points", color="#c7d9e1", labelpad=10)
    fig.savefig(OUTPUT / "summary.png", dpi=160, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


if __name__ == "__main__":
    report()
