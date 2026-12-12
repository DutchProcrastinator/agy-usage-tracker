# AGENTS.md

A lightweight CLI/cron utility that runs `agy usage --json` and appends timestamped snapshots to a local JSONL log for future charting.
Stack: Python 3 (standard library only).

## Cold-Start Rules
- Read `HANDOFF.md` (if present), `TASKS.md`, and `DECISIONS.md` before exploring or editing.

## State-Sync Rules
- Verify scripts/tests run cleanly before committing.
- Keep `TASKS.md`, `DECISIONS.md`, `README.md`, and `HANDOFF.md` current.
- Keep `AGENTS.md` strictly under 60 lines.

## Coding Standards
- Python 3.10+ using only the standard library (`subprocess`, `json`, `datetime`, `pathlib`).
- Keep functions small, single-purpose, and well-documented.
- Never swallow errors silently; log or exit non-zero on `agy usage --json` failure.

## Verification & Git Hygiene
- Test locally: `python3 tracker.py`
- Make small, atomic commits after verified changes and `git push` to `origin` when a remote is configured.
