# HANDOFF.md

## Completed
- Quota chart in `dashboard.py` and `dashboard.html`, three commits (all pushed to `origin/main`):
  - `fb2c7de` Make quota chart easier to read.
  - `bacc23a` Always connect quota chart points.
  - `4f6a769` Skip idle five-hour reset times on the chart.
- Earlier, from the last handoff: Antigravity CLI and IDE token panels, per-project table (`transcript_stats.py`, `dashboard.py`).

## Current State
- Working tree is clean for tracked files. `main` matches `origin/main`.
- Untracked and left out on purpose: `CLAUDE.md` (your file) and `systemd/`.
- Not checked in a browser: the quota chart after the last three commits, and the token panels from before.
- Service `agy-usage-dashboard.service` must be restarted after any `dashboard.py` edit.
- Project names in the token panels are inferred from tool-call paths, so they are approximate.

## Next Step
- Open `http://127.0.0.1:8765/dashboard.html` and check the quota chart: points, idle reset handling, and the time-span presets.
- Then tackle the first open item in `TASKS.md`. Files needed: `dashboard.py`, `dashboard.html`, `transcript_stats.py`.
