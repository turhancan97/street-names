"""Surface person-like street names not yet covered by config/figures.yaml.

This is the sanity check for the "is my top-3 hypothesis actually the top 3"
question: it strips generic words (street/avenue/rue/etc.) per the country's
`strip_position`, groups by the remaining name, and prints the most common
ones that don't match any configured figure -- so you can tell whether your
curated list is missing a bigger fish before drawing conclusions.

Usage:
    python src/discover_candidates.py PL FR US TR
"""
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
CONFIG_PATH = ROOT / "config" / "figures.yaml"

# crude "is this plausibly a person's name" filter: multi-word, no digits.
# It over-includes non-person multi-word names (e.g. "Wojska Polskiego") --
# that's fine, the point is to catch missed *people*, and you eyeball the
# output either way.
PERSON_LIKE = re.compile(r"^[^\d]+$")


def strip_generic(name: str, generic_words: list[str], position: str) -> str:
    if position == "none" or not generic_words:
        return name
    tokens = name.split()
    if not tokens:
        return name
    generic_set = {w.lower() for w in generic_words}
    if position == "suffix" and tokens[-1].lower().strip(".") in generic_set:
        tokens = tokens[:-1]
    elif position == "prefix" and tokens[0].lower() in generic_set:
        tokens = tokens[1:]
    return " ".join(tokens)


def main(isos: list[str], top_n: int = 25) -> None:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        config = yaml.safe_load(f)
    by_iso = {c["iso"]: c for c in config["countries"]}

    for iso in isos:
        if iso not in by_iso:
            print(f"[{iso}] no entry in config/figures.yaml, skipping")
            continue
        raw_path = RAW_DIR / f"{iso}.csv"
        if not raw_path.exists():
            print(f"[{iso}] no raw data found, run fetch_streets.py first")
            continue

        country_cfg = by_iso[iso]
        known_patterns = "|".join(
            p for figure in country_cfg["figures"] for p in figure["patterns"]
        )

        df = pd.read_csv(raw_path)
        stripped = df["street_name"].apply(
            lambda n: strip_generic(
                n, country_cfg.get("generic_words", []), country_cfg["strip_position"]
            )
        )
        multi_word = stripped[stripped.str.split().str.len() >= 2]
        multi_word = multi_word[multi_word.str.match(PERSON_LIKE)]

        # normalize Turkish "İ" before lowering -- see match_figures.py
        already_known = (
            multi_word.str.replace("İ", "i", regex=False)
            .str.lower()
            .str.contains(known_patterns, case=False, regex=True, na=False)
        )
        unmatched_counts = multi_word[~already_known].value_counts().head(top_n)

        print(f"\n[{iso}] top {top_n} un-configured person-like street names:")
        print(unmatched_counts.to_string())


if __name__ == "__main__":
    isos = sys.argv[1:] or ["PL"]
    main(isos)
