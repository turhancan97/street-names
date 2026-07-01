"""Download named streets for a country (or sub-national area) from
OpenStreetMap via Overpass.

Only pulls the `name` tag (not geometry), which keeps country-scale queries
fast enough to run interactively. Results are cached to data/raw/{iso}.csv
so re-running the pipeline doesn't re-hit the API.

Usage:
    python src/fetch_streets.py TR PL FR US

Most countries are looked up by their ISO 3166-1 code directly. Sub-national
areas that aren't sovereign states (e.g. England within the UK) don't have
an ISO3166-1 tag in OSM, so their area filter is looked up from
config/figures.yaml's optional `overpass_area` field instead -- see the
"England" entry for an example.
"""
import csv
import sys
import time
from pathlib import Path

import requests
import yaml

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "raw"
CONFIG_PATH = ROOT / "config" / "figures.yaml"

# overpass-api.de returns 406 for requests's default User-Agent/Accept headers.
HEADERS = {"User-Agent": "street-names-medium-post/0.1", "Accept": "*/*"}

DEFAULT_AREA_FILTER = 'area["ISO3166-1"="{iso}"][admin_level=2]'

QUERY_TEMPLATE = """
[out:json][timeout:600];
{area_filter}->.searchArea;
(
  way["highway"]["name"](area.searchArea);
);
out tags;
"""


def load_area_filters() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return {
        c["iso"]: c["overpass_area"]
        for c in config["countries"]
        if "overpass_area" in c
    }


def fetch_country(iso: str, area_filter: str, max_retries: int = 5) -> list[str]:
    query = QUERY_TEMPLATE.format(area_filter=area_filter)

    # The public Overpass instance is shared and flaky under load (429/504/
    # occasional 406s), so retry with backoff rather than failing outright.
    last_error = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(
                OVERPASS_URL, params={"data": query}, headers=HEADERS, timeout=900
            )
            resp.raise_for_status()
            body = resp.json()
            # Overpass returns HTTP 200 with an empty `elements` list and a
            # `remark` describing a server-side runtime error (e.g. a query
            # timeout) instead of a non-2xx status -- treat that as a
            # failure too, or large countries silently cache as empty.
            if body.get("remark"):
                raise RuntimeError(body["remark"])
            elements = body["elements"]
            return [
                el["tags"]["name"] for el in elements if "tags" in el and "name" in el["tags"]
            ]
        except (requests.HTTPError, requests.exceptions.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            wait = 5 * (attempt + 1)
            print(f"[{iso}] attempt {attempt + 1} failed ({exc}); retrying in {wait}s")
            time.sleep(wait)

    raise RuntimeError(f"[{iso}] failed after {max_retries} attempts") from last_error


def main(isos: list[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    area_filters = load_area_filters()
    for iso in isos:
        out_path = DATA_DIR / f"{iso}.csv"
        if out_path.exists():
            print(f"[{iso}] cached at {out_path}, skipping")
            continue

        area_filter = area_filters.get(iso, DEFAULT_AREA_FILTER.format(iso=iso))
        print(f"[{iso}] querying Overpass...")
        names = fetch_country(iso, area_filter)
        print(f"[{iso}] got {len(names)} named ways")

        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["street_name"])
            writer.writerows([[n] for n in names])

        # be polite to the shared public Overpass instance
        time.sleep(2)


if __name__ == "__main__":
    isos = sys.argv[1:] or ["TR"]
    main(isos)
