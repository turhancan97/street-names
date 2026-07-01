"""Match raw street names against the curated historical-figures list.

Reads data/raw/{iso}.csv (produced by fetch_streets.py) and config/figures.yaml,
and writes data/matches/{iso}.csv with one row per figure: how many streets
reference them, and what share of all named streets that represents.

Usage:
    python src/match_figures.py TR PL FR US
"""
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
MATCH_DIR = ROOT / "data" / "matches"
CONFIG_PATH = ROOT / "config" / "figures.yaml"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def match_country(iso: str, country_cfg: dict) -> pd.DataFrame:
    raw_path = RAW_DIR / f"{iso}.csv"
    df = pd.read_csv(raw_path)
    # Python's default .lower() turns Turkish "İ" into "i" + a combining dot
    # (U+0307), not plain "i" -- which breaks substring matching against
    # patterns like "inönü". Normalize it first so "İnönü" -> "inönü".
    names_lower = df["street_name"].str.replace("İ", "i", regex=False).str.lower()
    total_streets = len(df)

    rows = []
    for figure in country_cfg["figures"]:
        mask = names_lower.str.contains(
            "|".join(figure["patterns"]), case=False, regex=True, na=False
        )
        count = int(mask.sum())
        rows.append(
            {
                "figure": figure["name"],
                "street_count": count,
                "share_of_named_streets": count / total_streets if total_streets else 0,
            }
        )

    result = pd.DataFrame(rows).sort_values("street_count", ascending=False)
    result.attrs["total_streets"] = total_streets
    return result


def main(isos: list[str]) -> None:
    config = load_config()
    by_iso = {c["iso"]: c for c in config["countries"]}
    MATCH_DIR.mkdir(parents=True, exist_ok=True)

    for iso in isos:
        if iso not in by_iso:
            print(f"[{iso}] no entry in config/figures.yaml, skipping")
            continue
        if not (RAW_DIR / f"{iso}.csv").exists():
            print(f"[{iso}] no raw data found, run fetch_streets.py first")
            continue

        result = match_country(iso, by_iso[iso])
        out_path = MATCH_DIR / f"{iso}.csv"
        result.to_csv(out_path, index=False)
        print(f"[{iso}] {result['street_count'].sum()} matched streets "
              f"out of {result.attrs['total_streets']} named streets")


if __name__ == "__main__":
    isos = sys.argv[1:] or ["TR"]
    main(isos)
