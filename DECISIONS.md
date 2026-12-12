# DECISIONS.md — Architecture Decision Log

- [2026-12-12] Infer project per conversation from the most-referenced project path in tool calls — The brain logs have no project field. Paths appear in about half the conversations, so the rest show as `(none)`. Names are lower-cased. Treat as approximate.
- [2026-12-12] Use Python 3 standard library only — Keeps the hourly tracker zero-dependency and easy to run via cron or systemd.
- [2026-12-12] CLI and IDE transcripts get separate sidecar folders and dashboard panels — The two installs keep separate conversation histories with no overlap, so each total can be checked against its own source.
- [2026-12-12] Transcript importer stores counts only, outside the repo — Brain transcripts hold prompt and response text, so sidecars in `~/.gemini/backup/antigravity-brain/` keep token counts, model names and UTC days. Same rule as the Claude importer in `claude-usage-tracker`. The two stay separate.
- [2026-12-12] Importer hashes each transcript on every run — Same reasoning as the Claude importer: size and mtime alone can miss an edit, and the files are small.
- [2026-12-12] Store snapshots as JSON Lines (`data/usage.jsonl`) — Appending one JSON object per line with an ISO-8601 timestamp is atomic, human-readable, and easy to parse for charting later.
