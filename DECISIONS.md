# DECISIONS.md — Architecture Decision Log

- [2026-12-12] Use Python 3 standard library only — Keeps the hourly tracker zero-dependency and easy to run via cron or systemd.
- [2026-12-12] Store snapshots as JSON Lines (`data/usage.jsonl`) — Appending one JSON object per line with an ISO-8601 timestamp is atomic, human-readable, and easy to parse for charting later.
