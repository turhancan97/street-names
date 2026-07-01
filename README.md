# Street Names & Historical Figures

Do countries concentrate their street-naming around a small set of iconic
historical figures — or is that just a pattern noticed by chance in one or
two places? This project pulls every named street in a country from
OpenStreetMap and checks how often a curated list of historical figures
shows up, so the hypothesis can be tested with real data instead of anecdote.

Write-up: [`post/medium-post-draft.md`](post/medium-post-draft.md).

## How it works

Four small scripts, run in order, one country (ISO 3166-1 code) at a time:

```
python src/fetch_streets.py <ISO>        # 1. pull every named street from OSM
python src/discover_candidates.py <ISO>  # 2. sanity-check: what's missing from the config?
python src/match_figures.py <ISO>        # 3. count streets per configured figure
python src/visualize.py <ISO>            # 4. bar chart of the results
```

1. **`fetch_streets.py`** queries the Overpass API for every `highway` way
   tagged with a `name` in the given country (tags only, no geometry, which
   keeps even country-scale queries fast). Results are cached to
   `data/raw/{iso}.csv` so re-running the pipeline doesn't re-hit the API.
   Sub-national areas that aren't sovereign states (e.g. England within the
   UK) are looked up via an `overpass_area` override in
   `config/figures.yaml` instead of the default ISO3166-1 area filter.

2. **`discover_candidates.py`** is the bias check. It strips generic words
   (street/avenue/suffix words specific to each language) off every street
   name, keeps whatever looks like a multi-word personal name, and prints
   the most common ones **not already in the config** — so a curated list
   built from "figures I already assumed were common" gets challenged by
   the actual data before you trust it.

3. **`match_figures.py`** counts, per configured figure, how many streets
   match any of their name patterns (case-insensitive substring match).
   Writes `data/matches/{iso}.csv`.

4. **`visualize.py`** renders a horizontal bar chart per country, highlighting
   the #1 figure, to `output/{iso}_top_figures.png`.

All figures and their name-pattern variants live in one place:
[`config/figures.yaml`](config/figures.yaml). Add a country by adding an
entry there (and an `overpass_area` override if it isn't a sovereign state).

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Results so far

| Country | Named streets | #1 figure | #1 count | #2 count | Margin |
|---|---|---|---|---|---|
| France | 3,840,136 | Charles de Gaulle | 19,259 | 9,161 (Jean Jaurès) | 2.1x |
| Spain | 1,823,403 | Miguel de Cervantes | 3,462 | 2,807 (Ramón y Cajal) | 1.2x |
| England | 1,830,830 | Queen Victoria | 4,166 | 1,888 (Duke of Wellington) | 2.2x |
| Poland | 876,727 | Tadeusz Kościuszko | 5,914 | 5,709 (Jan Paweł II) | 1.04x |
| Turkey | 424,023 | Mustafa Kemal Atatürk | 4,489 | 1,193 (İsmet İnönü) | 3.8x |
| Portugal | 414,382 | Luís de Camões | 1,207 | 1,002 (Infante D. Henrique) | 1.2x |

The interesting finding isn't just "yes, a few names dominate" — it's that
countries split into two patterns. Turkey and France have one runaway
#1 that dwarfs everyone else; Poland, Portugal, and Spain instead spread
credit across several comparably-ranked figures. See the write-up for the
full story, including a couple of real bugs caught along the way (a Turkish
Unicode casing trap, and a silent Overpass timeout that looked like "France
has 0 streets").

## Notes / known limitations

- **Overpass is shared and rate-limited.** Large countries can take several
  minutes and multiple retries; France's ~3.84M named ways needed the query
  timeout bumped well past the default. Consider a local Overpass instance
  or Geofabrik OSM extracts for heavier use.
- **Matching is substring-based, not NLP.** It's a curated list plus string
  search — if a figure isn't in `config/figures.yaml`, they're invisible to
  the matcher. That's what `discover_candidates.py` is for.
- **Common surnames are a trap.** Patterns like `"lee"`, `"jackson"`, or
  `"monroe"` (used for the US config) will overcount, since those are common
  surnames independent of the historical figure. Distinctive multi-word names
  (as used for most non-US figures here) are much safer.
- **`share_of_named_streets` is a rough denominator.** Most streets aren't
  named after people at all — they're numbered, geographic, or descriptive
  (England's own discovery step turned up mostly "The Crescent"/"Station
  Approach"-style names). Absolute counts and relative rankings are more
  meaningful than the percentage on its own.
- **A near-zero count can be a real signal, not a bug.** Francisco Franco
  shows up on only 6 streets in Spain's ~1.8M-street dataset — a reflection
  of Spain's 2007 "Ley de Memoria Histórica," not a matching failure.
- **The candidate list is a seed, not a census.** Even after the discovery
  step, it's Wikipedia-famous figures someone could think to check, not an
  exhaustive database of every person with a namesake street.

## Project structure

```
config/figures.yaml   # countries, figures, name patterns, area overrides
src/
  fetch_streets.py       # Overpass -> data/raw/{iso}.csv
  discover_candidates.py # bias check -> unconfigured person-like names
  match_figures.py       # data/raw -> data/matches/{iso}.csv
  visualize.py           # data/matches -> output/{iso}_top_figures.png
post/medium-post-draft.md  # the write-up
data/                  # generated, gitignored
output/                 # generated, gitignored
```
