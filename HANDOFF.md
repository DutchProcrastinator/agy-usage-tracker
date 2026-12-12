# HANDOFF.md

## Completed
- Created `dashboard.py` (Python 3 stdlib) to watch `data/usage.jsonl`, regenerate `dashboard.html` on changes, and serve on port `8765` (port `8000` disallowed).
- Added interactive model/bucket toggles, inline SVG remaining-usage pie charts, and automatic `100%` reset-point interpolation across snapshot gaps.
- Published repository to GitHub (`DutchProcrastinator/agy-usage-tracker`, `origin/main`).

## Current State
- `origin/main` is up to date; `dashboard.html` has local uncommitted changes from a background regeneration.

## Next Step
- Set up an hourly cron job or systemd timer to run `python3 ~/Documents/Projects/agy-usage-tracker/tracker.py` (`tracker.py`).
