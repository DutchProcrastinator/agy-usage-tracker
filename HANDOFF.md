# HANDOFF.md

## Completed
- Scaffolded `agy-usage-tracker` in `~/Projects/agy-usage-tracker`.
- Implemented and verified `tracker.py` (appends timestamped `agy usage --json` snapshots to `data/usage.jsonl`).

## Current State
- Clean working tree on `main` (local-only, no remote configured).

## Next Step
- Set up an hourly cron job or systemd timer to run `python3 ~/Projects/agy-usage-tracker/tracker.py`, then build a charting script/UI for `data/usage.jsonl`.
