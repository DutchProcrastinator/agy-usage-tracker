# HANDOFF.md

## Completed
- `transcript_stats.py` reads two Antigravity sources: CLI (`~/.gemini/antigravity-cli/brain/`) and IDE (`~/.gemini/antigravity/brain/`). Each writes counts-only sidecars to its own folder under `~/.gemini/backup/`.
- Sidecars hold per-model totals, per-UTC-day totals, and an inferred project (the most-referenced `~/Documents/Projects/<name>` or `~/Projects/<name>` path in tool calls, lower-cased, `(none)` if absent). Schema is 2.
- `dashboard.py` shows one "Antigravity ... Tokens" panel per source: per-model totals, the last 7 active UTC days, and a by-project table. Stacked chart boxes have a 24px gap.
- Verified: CLI 42 conversations and IDE 60 conversations, with totals matching the raw transcript sums. Project totals match model totals in both sources. `dashboard.py --once` exits 0 from another directory.
- Commits: `39fd1f8`, `f9e6657`, `cd99373`, `001f6fe`. Pushed to `origin/main`.

## Current State
- Not checked in a browser: layout of the panels, the gap, and the project table.
- Uncommitted: `dashboard.html` is a regenerated build artifact. It has no source change.
- Untracked, left out on purpose: `CLAUDE.md` (your file) and `systemd/`.
- Service: `agy-usage-dashboard.service` runs the current code (restarted after the last code change). It will need a restart after any future `dashboard.py` edit.
- Project names are inferred from tool-call paths, so they are approximate. Mixed-project conversations count once.
- Not built yet: burn rate and time-to-empty, per-window summary, quota-cost estimate per model.

## Next Step
- Open `http://127.0.0.1:8765/dashboard.html` and check the panel layout and the by-project table.
- Then pick the next stat: the per-window summary (`dashboard.py`, `transcript_stats.py`).
