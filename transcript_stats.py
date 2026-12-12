#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarise Antigravity CLI transcripts into small per-conversation stats sidecars.

Reads ~/.gemini/antigravity-cli/brain/<conversation>/.system_generated/logs/transcript.jsonl
and writes one <conversation>.stats.json per transcript under ~/.gemini/backup/antigravity-brain/.
A transcript is re-parsed only when its size or SHA-256 differs from its sidecar.

Only token counts, model names and timestamps are stored; no prompt or response text.
Transcripts are read-only.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

SCHEMA_VERSION = 2  # 2: added project (inferred from the most-referenced project path)
NO_PROJECT = "(none)"
TRANSCRIPT_RELPATH = Path(".system_generated") / "logs" / "transcript.jsonl"
SIDECAR_SUFFIX = ".stats.json"
UNKNOWN_MODEL = "unknown"
TOKEN_KEYS = ("input_tokens", "cache_read_tokens", "output_tokens")
DEFAULT_BRAIN_DIR = Path.home() / ".gemini" / "antigravity-cli" / "brain"
DEFAULT_BACKUP_DIR = Path.home() / ".gemini" / "backup" / "antigravity-brain"
IDE_BRAIN_DIR = Path.home() / ".gemini" / "antigravity" / "brain"
IDE_BACKUP_DIR = Path.home() / ".gemini" / "backup" / "antigravity-ide-brain"
# Each source keeps its own sidecar folder so CLI and IDE stats stay separate.
SOURCES = {
    "cli": (DEFAULT_BRAIN_DIR, DEFAULT_BACKUP_DIR),
    "ide": (IDE_BRAIN_DIR, IDE_BACKUP_DIR),
}


def sha256_hex(data: bytes) -> str:
    """Return the SHA-256 hex digest of the given bytes."""
    return hashlib.sha256(data).hexdigest()


def as_int(value: object) -> int:
    """Return value as an int, or 0 when it is missing or not a number."""
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def parse_lines(data: bytes) -> tuple[list[dict], int, bool]:
    """Parse JSON Lines into (records, skipped_line_count, partial_tail).

    A final line without a trailing newline may be mid-write, so it is dropped and reported.
    """
    text = data.decode("utf-8", errors="replace")
    partial = bool(text) and not text.endswith("\n")
    lines = text.split("\n")
    if partial:
        lines = lines[:-1]
    records, skipped = [], 0
    for line in lines:
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            skipped += 1
            continue
        if isinstance(record, dict):
            records.append(record)
        else:
            skipped += 1
    return records, skipped, partial


def model_steps(records: list[dict]) -> list[dict]:
    """Return one (timestamp, model, token counts) entry per step that reports token usage."""
    steps = []
    for record in records:
        if "input_tokens" not in record:
            continue
        model = record.get("model")
        steps.append({
            "created_at": record.get("created_at") if isinstance(record.get("created_at"), str) else "",
            "model": model if isinstance(model, str) and model else UNKNOWN_MODEL,
            "input_tokens": as_int(record.get("input_tokens")),
            "cache_read_tokens": as_int(record.get("cache_read_tokens")),
            "output_tokens": as_int(record.get("output_tokens")),
        })
    return steps


def empty_bucket() -> dict[str, int]:
    """Return a zeroed token bucket with a step counter."""
    return {"steps": 0, **{key: 0 for key in TOKEN_KEYS}}


def add_step(bucket: dict[str, int], step: dict) -> None:
    """Add one step's token counts to a bucket."""
    bucket["steps"] += 1
    for key in TOKEN_KEYS:
        bucket[key] += step[key]


def utc_day(timestamp: str) -> str | None:
    """Return the UTC calendar day (YYYY-MM-DD) of an ISO-8601 timestamp, or None if unparseable."""
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d")


PROJECT_PATH = re.compile(
    re.escape(str(Path.home())) + r"/(?:Documents/Projects|Projects)/([A-Za-z0-9._-]+)"
)


def infer_project(records: list[dict]) -> str:
    """Return the project folder name (lower-cased) that the transcript refers to most, or NO_PROJECT.

    Only the names are counted; the matched text itself is not stored.
    """
    counts: dict[str, int] = defaultdict(int)
    for record in records:
        text = json.dumps(record.get("tool_calls", "")) + str(record.get("content", ""))
        for match in PROJECT_PATH.findall(text):
            counts[match.lower()] += 1
    if not counts:
        return NO_PROJECT
    return max(counts, key=lambda name: (counts[name], name))


def summarise(conversation: str, source: Path, size: int, digest: str,
              records: list[dict], skipped: int, partial: bool) -> dict:
    """Build the sidecar dict: totals per model and per model per UTC day."""
    models: dict[str, dict[str, int]] = defaultdict(empty_bucket)
    days: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(empty_bucket))
    undated = 0
    for step in model_steps(records):
        add_step(models[step["model"]], step)
        day = utc_day(step["created_at"])
        if day is None:
            undated += 1
            continue
        add_step(days[day][step["model"]], step)
    return {
        "schema": SCHEMA_VERSION,
        "conversation": conversation,
        "project": infer_project(records),
        "source_size": size,
        "source_sha256": digest,
        "lines_skipped": skipped,
        "partial_tail": partial,
        "undated_steps": undated,
        "models": {name: dict(bucket) for name, bucket in sorted(models.items())},
        "days": {day: {name: dict(b) for name, b in sorted(per.items())}
                 for day, per in sorted(days.items())},
    }


def load_sidecar(path: Path) -> dict | None:
    """Return the parsed sidecar, or None if it is missing or unreadable."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def is_unchanged(sidecar: dict | None, size: int, digest: str) -> bool:
    """Return True when the sidecar was built from the same bytes at the current schema version."""
    return (sidecar is not None
            and sidecar.get("schema") == SCHEMA_VERSION
            and sidecar.get("source_size") == size
            and sidecar.get("source_sha256") == digest)


def write_sidecar(path: Path, stats: dict) -> None:
    """Write the sidecar atomically (temp file, then rename) so readers never see a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def process_transcript(conversation: str, source: Path, sidecar: Path, report: dict) -> None:
    """Re-parse one transcript if it changed, and update its sidecar. Errors go to report['errors']."""
    try:
        data = source.read_bytes()
    except OSError as exc:
        report["errors"].append(f"{source}: cannot read ({exc.__class__.__name__})")
        return
    size, digest = len(data), sha256_hex(data)
    if is_unchanged(load_sidecar(sidecar), size, digest):
        report["unchanged"] += 1
        return
    records, skipped, partial = parse_lines(data)
    stats = summarise(conversation, source, size, digest, records, skipped, partial)
    try:
        write_sidecar(sidecar, stats)
    except OSError as exc:
        report["errors"].append(f"{sidecar}: cannot write ({exc.__class__.__name__})")
        return
    report["updated"] += 1


def sync(brain_dir: Path, backup_dir: Path) -> dict:
    """Process every conversation under brain_dir and return a report of counts and errors."""
    report: dict = {"updated": 0, "unchanged": 0, "errors": []}
    if not brain_dir.is_dir():
        report["errors"].append(f"brain directory not found: {brain_dir}")
        return report
    for source in sorted(brain_dir.glob(f"*/{TRANSCRIPT_RELPATH}")):
        conversation = source.parents[2].name
        sidecar = backup_dir / f"{conversation}{SIDECAR_SUFFIX}"
        process_transcript(conversation, source, sidecar, report)
    return report


def load_all_sidecars(backup_dir: Path) -> list[dict]:
    """Return every readable sidecar in backup_dir."""
    if not backup_dir.is_dir():
        return []
    return [s for s in (load_sidecar(p) for p in sorted(backup_dir.glob(f"*{SIDECAR_SUFFIX}"))) if s]


def print_totals(sidecars: list[dict]) -> None:
    """Print token totals per model across all sidecars to stdout."""
    totals: dict[str, dict[str, int]] = defaultdict(empty_bucket)
    for sidecar in sidecars:
        for name, bucket in sidecar.get("models", {}).items():
            for key, value in bucket.items():
                totals[name][key] += as_int(value)
    print(f"{len(sidecars)} conversations")
    for name, bucket in sorted(totals.items()):
        print(f"{name}: steps={bucket['steps']} input={bucket['input_tokens']} "
              f"cache_read={bucket['cache_read_tokens']} output={bucket['output_tokens']}")


def main(argv: list[str] | None = None) -> int:
    """Sync sidecars for each source and print totals. Returns 0 on success, 1 if any transcript failed."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", choices=[*SOURCES, "all"], default="all",
                        help="which Antigravity install to read (default: all)")
    args = parser.parse_args(argv)
    failed = False
    for name in (SOURCES if args.source == "all" else [args.source]):
        brain_dir, backup_dir = SOURCES[name]
        report = sync(brain_dir, backup_dir)
        for error in report["errors"]:
            print(f"Error: {error}", file=sys.stderr)
        failed = failed or bool(report["errors"])
        print(f"[{name}] updated={report['updated']} unchanged={report['unchanged']} errors={len(report['errors'])}")
        print_totals(load_all_sidecars(backup_dir))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
