# agy-usage-tracker

A lightweight utility that runs `agy usage --json` and appends timestamped snapshots to `data/usage.jsonl` for tracking and charting Antigravity quota usage over time.

## Tech Stack
- Python 3 (standard library only)

## Usage
```bash
python3 tracker.py
python3 transcript_stats.py   # summarise Antigravity CLI transcripts into ~/.gemini/backup/antigravity-brain/
```

`transcript_stats.py` reads the Antigravity CLI transcripts in `~/.gemini/antigravity-cli/brain/` without modifying them. It stores token counts, model names and UTC days only, never prompt or response text. Unchanged transcripts are skipped.

## Continuity Docs
See `AGENTS.md`, `TASKS.md`, `DECISIONS.md`, and `HANDOFF.md` for project state and conventions.
