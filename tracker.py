#!/usr/bin/env python3
"""Run `agy usage --json` and append a timestamped snapshot to data/usage.jsonl."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

DATA_FILE = Path(__file__).resolve().parent / "data" / "usage.jsonl"


def fetch_usage() -> dict:
    """Execute `agy usage --json` and return the parsed JSON payload."""
    result = subprocess.run(
        ["agy", "usage", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def append_snapshot(usage: dict, output_path: Path = DATA_FILE) -> None:
    """Append a timestamped usage snapshot as a single JSON line."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "usage": usage,
    }
    with output_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def main() -> int:
    try:
        usage = fetch_usage()
        append_snapshot(usage)
    except subprocess.CalledProcessError as exc:
        print(f"Error running agy usage --json: {exc.stderr.strip() or exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"Error parsing JSON output: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
