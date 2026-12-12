# TASKS.md — Project State & Continuity Tracker

## Current Focus
Adding local token stats from Antigravity CLI transcripts alongside the quota snapshots.

## Immediate Next Steps
- [ ] Add a per-model panel to `dashboard.py` that reads `~/.gemini/backup/antigravity-brain/` sidecars.
- [ ] Estimate quota cost per model by lining up each window's token counts with the drop in remaining percent.
- [ ] Add a cleaner snapshot format (schema field, flat rows per bucket) and unit tests for the parsers.
- [ ] Set up hourly cron/systemd timer to run `tracker.py`.

## Active Bugs / Blockers
- None.

## Recently Completed
- [2026-12-12] `transcript_stats.py`: counts-only, incremental sidecars for Antigravity CLI brain transcripts (totals verified against raw sums).
- [2026-12-12] Fixed `dashboard.py` auto-polling (`tracker.py` every 5m), step-up `100%` reset projection, 60s auto-refresh, time-span presets + custom range, dynamic Y-axis zoom, and `localStorage` state persistence.
- [2026-12-12] Added `dashboard.py` to generate `dashboard.html` from `data/usage.jsonl`, watch for modifications, and serve on port 8765.
- [2026-12-12] Implemented and tested `tracker.py` to append `agy usage --json` snapshots to `data/usage.jsonl`.
- [2026-12-12] Initialized project scaffold and repository.
