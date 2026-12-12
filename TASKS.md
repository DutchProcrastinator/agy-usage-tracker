# TASKS.md — Project State & Continuity Tracker

## Current Focus
Initial project bootstrap and minimal `agy usage --json` appender script.

## Immediate Next Steps
- [ ] Set up hourly cron/systemd timer to run `tracker.py`.

## Active Bugs / Blockers
- None.

## Recently Completed
- [2026-12-12] Added `dashboard.py` to generate `dashboard.html` from `data/usage.jsonl`, watch for modifications, and serve on port 8765.
- [2026-12-12] Implemented and tested `tracker.py` to append `agy usage --json` snapshots to `data/usage.jsonl`.
- [2026-12-12] Initialized project scaffold and repository.
