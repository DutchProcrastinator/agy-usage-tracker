# HANDOFF.md

## Completed
- Added a "By project" table to each token panel (conversations, steps, input, cache read, output). The project is inferred per conversation from the most-referenced `~/Documents/Projects/<name>` or `~/Projects/<name>` path in tool calls. Names are lower-cased, and conversations with no project path show as `(none)`. Sidecar schema bumped to 2, so all sidecars were rebuilt. Verified: project totals match the model totals in both sources. Not committed yet.
- Added the Antigravity IDE source. `transcript_stats.py` now reads `~/.gemini/antigravity/brain/` as well as the CLI brain, with separate sidecar folders (`antigravity-brain` for CLI, `antigravity-ide-brain` for IDE). The dashboard has an "Antigravity IDE Tokens" panel next to the CLI one. Verified: IDE has 60 conversations and 2,036 steps, and the totals match the raw sums. No conversation appears in both sources.
- Added a 24px gap between stacked chart boxes (`.chart-panel + .chart-panel`).
- Restarted `agy-usage-dashboard.service`; the served page has both panels. Not yet checked in a browser.
- `dashboard.py` now shows an "Antigravity CLI Tokens" panel: totals per model and the last 7 active UTC days. It reads the sidecars through `transcript_stats.py` and re-syncs them on each build. The watcher also rebuilds when transcript activity changes.
- Verified: `dashboard.py --once` exits 0 from another working directory (188 snapshots). The panel's totals match the importer's. Not yet checked in a browser.
- Added `transcript_stats.py`: reads `~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl` and writes one counts-only sidecar per conversation to `~/.gemini/backup/antigravity-brain/`. Incremental: unchanged files are skipped by size and SHA-256.
- Verified: 42 conversations, 770 token steps. Totals match the raw sums (input 4,342,894; cache read 29,115,885; output 582,058). A second run updates 0 and skips 42. `dashboard.py --once` exits 0 (185 snapshots).
- Earlier: dotted 5-hour and solid weekly boundary lines in `dashboard.py` / `dashboard.html`.

## Current State
- `dashboard.py`, `dashboard.html` have uncommitted changes: the new panel, plus the older changes from before this session. `systemd/` is untracked.

## Next Step
- Commit the project table (`transcript_stats.py`, `dashboard.py`, `dashboard.html`, `HANDOFF.md`).
- Check the project names: they are inferred, and conversations with no path show as `(none)`. Confirm the mapping looks right in the browser.
