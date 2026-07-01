"""Bar chart of top historical figures by street count, per country.

Usage:
    python src/visualize.py TR PL FR US
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
MATCH_DIR = ROOT / "data" / "matches"
OUTPUT_DIR = ROOT / "output"
CONFIG_PATH = ROOT / "config" / "figures.yaml"

BAR_COLOR = "#3f7cac"
TOP_COLOR = "#e0763f"
BACKGROUND = "#ffffff"
TEXT_COLOR = "#1f2937"
MUTED_COLOR = "#6b7280"
GRID_COLOR = "#e5e7eb"


def load_country_names() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return {c["iso"]: c["name"] for c in config["countries"]}


def plot_country(iso: str, country_name: str) -> None:
    df = pd.read_csv(MATCH_DIR / f"{iso}.csv").sort_values("street_count")
    total_matched = int(df["street_count"].sum())
    max_count = df["street_count"].max()

    height = max(3.5, 0.42 * len(df) + 1)
    fig, ax = plt.subplots(figsize=(8.5, height))
    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)

    colors = [TOP_COLOR if i == len(df) - 1 else BAR_COLOR for i in range(len(df))]
    bars = ax.barh(df["figure"], df["street_count"], color=colors, height=0.68, zorder=3)

    for bar, count in zip(bars, df["street_count"]):
        ax.text(
            bar.get_width() + max_count * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{count:,}",
            va="center",
            ha="left",
            fontsize=9.5,
            color=TEXT_COLOR,
        )

    ax.set_xlim(0, max_count * 1.16)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.tick_params(axis="y", labelsize=10.5, length=0, colors=TEXT_COLOR)
    ax.tick_params(axis="x", labelsize=9, colors=MUTED_COLOR)
    ax.set_xlabel("Streets named after this figure", fontsize=10, color=MUTED_COLOR, labelpad=8)

    fig.suptitle(
        f"Who gets the streets in {country_name}?",
        fontsize=15, fontweight="bold", x=0.03, ha="left", color=TEXT_COLOR,
    )
    ax.set_title(
        f"{total_matched:,} matched streets across {len(df)} historical figures",
        fontsize=10, color=MUTED_COLOR, loc="left", pad=10,
    )

    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#9ca3af")
    ax.grid(axis="x", color=GRID_COLOR, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / f"{iso}_top_figures.png"
    fig.savefig(out_path, dpi=200, facecolor=BACKGROUND)
    plt.close(fig)
    print(f"[{iso}] saved chart to {out_path}")


def main(isos: list[str]) -> None:
    country_names = load_country_names()
    for iso in isos:
        if not (MATCH_DIR / f"{iso}.csv").exists():
            print(f"[{iso}] no match data found, run match_figures.py first")
            continue
        plot_country(iso, country_names.get(iso, iso))


if __name__ == "__main__":
    isos = sys.argv[1:] or ["TR"]
    main(isos)
