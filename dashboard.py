#!/usr/bin/env python3
"""Generate dashboard.html from data/usage.jsonl, watch for changes, and serve it."""

import argparse
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import time

ROOT_DIR = Path(__file__).resolve().parent
DATA_FILE = ROOT_DIR / "data" / "usage.jsonl"
OUTPUT_FILE = ROOT_DIR / "dashboard.html"
DEFAULT_PORT = 8765


def load_snapshots(data_path: Path = DATA_FILE) -> list[dict]:
    """Read and parse valid JSONL snapshots from data_path."""
    if not data_path.exists():
        return []
    snapshots: list[dict] = []
    with data_path.open("r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                snapshots.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"Skipping malformed JSONL line {line_no}: {exc}", file=sys.stderr)
    return snapshots


def extract_series(snapshots: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    """Extract time-series points and latest bucket metadata from snapshots."""
    series_map: dict[str, dict] = {}
    latest_cards: list[dict] = []

    for snap in snapshots:
        ts = snap.get("timestamp")
        groups = (
            snap.get("usage", {})
            .get("command", {})
            .get("data", {})
            .get("groups", [])
        )
        if not ts or not groups:
            continue
        for group in groups:
            g_name = group.get("name", "Unknown")
            for bucket in group.get("buckets", []):
                b_id = bucket.get("id") or f"{g_name}-{bucket.get('name', 'bucket')}"
                b_name = bucket.get("name", b_id)
                frac = bucket.get("remaining_fraction")
                if frac is None:
                    continue
                pct = round(float(frac) * 100.0, 2)
                if b_id not in series_map:
                    series_map[b_id] = {
                        "id": b_id,
                        "group": g_name,
                        "name": b_name,
                        "points": [],
                        "_last_reset": None,
                    }
                entry = series_map[b_id]
                points = entry["points"]
                prev_reset = entry["_last_reset"]
                if points and prev_reset:
                    try:
                        prev_dt = datetime.fromisoformat(points[-1]["t"])
                        curr_dt = datetime.fromisoformat(ts)
                        reset_dt = datetime.fromisoformat(prev_reset.replace("Z", "+00:00"))
                        if prev_dt < reset_dt < curr_dt:
                            points.append({"t": reset_dt.isoformat(), "v": 100.0})
                    except ValueError:
                        pass
                points.append({"t": ts, "v": pct})
                entry["_last_reset"] = bucket.get("reset_time")

    if snapshots:
        last_groups = (
            snapshots[-1]
            .get("usage", {})
            .get("command", {})
            .get("data", {})
            .get("groups", [])
        )
        for group in last_groups:
            g_name = group.get("name", "Unknown")
            for bucket in group.get("buckets", []):
                frac = bucket.get("remaining_fraction")
                latest_cards.append(
                    {
                        "id": bucket.get("id", ""),
                        "group": g_name,
                        "name": bucket.get("name", ""),
                        "pct": round(float(frac) * 100.0, 1) if frac is not None else None,
                        "reset_time": bucket.get("reset_time", ""),
                        "description": bucket.get("description", ""),
                    }
                )

    return latest_cards, series_map


def render_html(snapshots: list[dict]) -> str:
    """Render a self-contained dashboard.html string from parsed snapshots."""
    latest_cards, series_map = extract_series(snapshots)
    last_ts = snapshots[-1].get("timestamp", "N/A") if snapshots else "No data yet"
    generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    payload = json.dumps(
        {
            "cards": latest_cards,
            "series": list(series_map.values()),
            "snapshotCount": len(snapshots),
            "lastTimestamp": last_ts,
            "generatedAt": generated_at,
        }
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AGY Usage Tracker</title>
  <style>
    :root {{
      --bg: #0f172a;
      --panel: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 24px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
    }}
    .container {{ max-width: 1100px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 24px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 16px;
    }}
    h1 {{ margin: 0; font-size: 1.5rem; }}
    .meta {{ color: var(--muted); font-size: 0.875rem; }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    .card.hidden {{ display: none; }}
    .card-info {{ min-width: 0; }}
    .card-group {{ font-size: 0.75rem; color: var(--accent); text-transform: uppercase; letter-spacing: 0.04em; }}
    .card-name {{ font-size: 0.95rem; margin: 4px 0 8px; color: var(--text); }}
    .card-pct {{ font-size: 1.65rem; font-weight: 700; }}
    .card-reset {{ font-size: 0.78rem; color: var(--muted); margin-top: 6px; }}
    .pie-wrap {{ flex-shrink: 0; width: 72px; height: 72px; }}
    .chart-panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px;
    }}
    .chart-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 12px;
    }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 8px; font-size: 0.85rem; }}
    .legend-item {{
      display: flex;
      align-items: center;
      gap: 6px;
      color: var(--text);
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 4px 10px;
      cursor: pointer;
      user-select: none;
    }}
    .legend-item.off {{ opacity: 0.45; text-decoration: line-through; }}
    .swatch {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
    canvas {{ width: 100%; height: 340px; display: block; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>AGY Usage Tracker</h1>
      <div class="meta" id="meta"></div>
    </header>
    <section class="cards" id="cards"></section>
    <section class="chart-panel">
      <div class="chart-header">
        <strong>Remaining Quota (%) Over Time</strong>
        <div class="legend" id="legend"></div>
      </div>
      <canvas id="chart"></canvas>
    </section>
  </div>
  <script>
    const DATA = {payload};
    const COLORS = ["#38bdf8", "#a78bfa", "#34d399", "#fbbf24", "#f87171", "#f472b6"];
    const visible = new Set(DATA.series.map((s) => s.id));

    document.getElementById("meta").textContent =
      `Snapshots: ${{DATA.snapshotCount}} | Last snapshot: ${{DATA.lastTimestamp}} | Built: ${{DATA.generatedAt}}`;

    function pieSvg(pct, color) {{
      if (pct === null) return "";
      const r = 28;
      const c = 2 * Math.PI * r;
      const filled = (Math.max(0, Math.min(100, pct)) / 100) * c;
      return `
        <svg class="pie-wrap" viewBox="0 0 72 72" aria-label="${{pct}}% remaining">
          <circle cx="36" cy="36" r="${{r}}" fill="none" stroke="#334155" stroke-width="10" />
          <circle cx="36" cy="36" r="${{r}}" fill="none" stroke="${{color}}" stroke-width="10"
            stroke-dasharray="${{filled.toFixed(2)}} ${{c.toFixed(2)}}"
            transform="rotate(-90 36 36)" />
        </svg>
      `;
    }}

    const cardsEl = document.getElementById("cards");
    function renderCards() {{
      cardsEl.innerHTML = "";
      if (!DATA.cards.length) {{
        cardsEl.innerHTML = '<div class="card">No usage snapshots found yet.</div>';
        return;
      }}
      DATA.cards.forEach((c, idx) => {{
        const color = COLORS[idx % COLORS.length];
        const div = document.createElement("div");
        div.className = "card" + (visible.has(c.id) ? "" : " hidden");
        const pctText = c.pct === null ? "N/A" : `${{c.pct}}%`;
        const resetText = c.reset_time ? `Resets: ${{new Date(c.reset_time).toLocaleString()}}` : "No active reset window";
        div.innerHTML = `
          <div class="card-info">
            <div class="card-group">${{c.group}}</div>
            <div class="card-name">${{c.name}}</div>
            <div class="card-pct">${{pctText}}</div>
            <div class="card-reset">${{resetText}}</div>
          </div>
          ${{pieSvg(c.pct, color)}}
        `;
        cardsEl.appendChild(div);
      }});
    }}

    const legendEl = document.getElementById("legend");
    DATA.series.forEach((s, idx) => {{
      const color = COLORS[idx % COLORS.length];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "legend-item";
      btn.innerHTML = `<span class="swatch" style="background:${{color}}"></span>${{s.group}} — ${{s.name}}`;
      btn.addEventListener("click", () => {{
        if (visible.has(s.id)) {{
          visible.delete(s.id);
          btn.classList.add("off");
        }} else {{
          visible.add(s.id);
          btn.classList.remove("off");
        }}
        renderCards();
        drawChart();
      }});
      legendEl.appendChild(btn);
    }});

    function drawChart() {{
      const canvas = document.getElementById("chart");
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext("2d");
      ctx.scale(dpr, dpr);

      const w = rect.width;
      const h = rect.height;
      const pad = {{ top: 16, right: 20, bottom: 34, left: 44 }};
      const plotW = w - pad.left - pad.right;
      const plotH = h - pad.top - pad.bottom;

      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = "#334155";
      ctx.fillStyle = "#94a3b8";
      ctx.font = "12px sans-serif";
      ctx.lineWidth = 1;

      for (let pct = 0; pct <= 100; pct += 25) {{
        const y = pad.top + plotH * (1 - pct / 100);
        ctx.beginPath();
        ctx.moveTo(pad.left, y);
        ctx.lineTo(w - pad.right, y);
        ctx.stroke();
        ctx.fillText(`${{pct}}%`, 6, y + 4);
      }}

      const allTimes = DATA.series.flatMap((s) => s.points.map((p) => new Date(p.t).getTime()));
      if (!allTimes.length) {{
        ctx.fillText("No time-series data to plot.", pad.left + 12, pad.top + 24);
        return;
      }}
      const minT = Math.min(...allTimes);
      const maxT = Math.max(...allTimes);
      const spanT = Math.max(1, maxT - minT);

      ctx.fillText(new Date(minT).toLocaleTimeString(), pad.left, h - 10);
      if (maxT > minT) {{
        const endLabel = new Date(maxT).toLocaleTimeString();
        ctx.fillText(endLabel, w - pad.right - ctx.measureText(endLabel).width, h - 10);
      }}

      DATA.series.forEach((s, idx) => {{
        if (!visible.has(s.id)) return;
        const color = COLORS[idx % COLORS.length];
        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        s.points.forEach((p, i) => {{
          const t = new Date(p.t).getTime();
          const x = pad.left + ((t - minT) / spanT) * plotW;
          const y = pad.top + plotH * (1 - p.v / 100);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }});
        ctx.stroke();

        s.points.forEach((p) => {{
          const t = new Date(p.t).getTime();
          const x = pad.left + ((t - minT) / spanT) * plotW;
          const y = pad.top + plotH * (1 - p.v / 100);
          ctx.beginPath();
          ctx.arc(x, y, 3, 0, Math.PI * 2);
          ctx.fill();
        }});
      }});
    }}

    renderCards();
    drawChart();
    window.addEventListener("resize", drawChart);
  </script>
</body>
</html>
"""


def build_dashboard(data_path: Path = DATA_FILE, output_path: Path = OUTPUT_FILE) -> None:
    """Regenerate output_path from data_path."""
    snapshots = load_snapshots(data_path)
    html = render_html(snapshots)
    output_path.write_text(html, encoding="utf-8")
    print(f"Generated {output_path.name} ({len(snapshots)} snapshots)")


def watch_loop(
    data_path: Path,
    output_path: Path,
    interval: float,
    stop_event: threading.Event,
) -> None:
    """Poll data_path for mtime/size changes and rebuild output_path."""
    last_sig: tuple[int, int] | None = None
    while not stop_event.is_set():
        if data_path.exists():
            stat = data_path.stat()
            sig = (stat.st_mtime_ns, stat.st_size)
        else:
            sig = (0, 0)
        if sig != last_sig:
            build_dashboard(data_path, output_path)
            last_sig = sig
        stop_event.wait(interval)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build, watch, and serve AGY usage dashboard.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"HTTP port (default: {DEFAULT_PORT}, not 8000)")
    parser.add_argument("--interval", type=float, default=1.0, help="Watch poll interval in seconds (default: 1.0)")
    parser.add_argument("--once", action="store_true", help="Generate dashboard.html once and exit")
    parser.add_argument("--no-serve", action="store_true", help="Watch and regenerate dashboard.html without starting HTTP server")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.port == 8000:
        print("Port 8000 is disallowed; use a different port (e.g. 8765).", file=sys.stderr)
        return 1

    if args.once:
        build_dashboard(DATA_FILE, OUTPUT_FILE)
        return 0

    stop_event = threading.Event()
    if args.no_serve:
        try:
            watch_loop(DATA_FILE, OUTPUT_FILE, args.interval, stop_event)
        except KeyboardInterrupt:
            stop_event.set()
        return 0

    watcher = threading.Thread(
        target=watch_loop,
        args=(DATA_FILE, OUTPUT_FILE, args.interval, stop_event),
        daemon=True,
    )
    watcher.start()

    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving dashboard at http://127.0.0.1:{args.port}/dashboard.html (watching {DATA_FILE.name})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        stop_event.set()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
