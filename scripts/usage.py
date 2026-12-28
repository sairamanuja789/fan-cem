#!/usr/bin/env python3
"""Token and tool totals from Claude Code's own session logs for this project.

Usage: scripts/usage.py [--since 2026-12-28T12:20] [--note "Gate 1"]
With --note, one line is appended to reports/usage-log.md. Reads local files only and
prints totals, never message content.
"""
import argparse
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")

ap = argparse.ArgumentParser()
ap.add_argument("--since", help="local time, ISO format")
ap.add_argument("--note")
args = ap.parse_args()

# Claude Code names the log folder after the folder the session started in, which may be a parent. Other sessions, such as
# Backplane's own conversations, log beside it: take this session's log when its id is known, else the newest one.
logs = sorted((p for folder in (ROOT, *ROOT.parents) for p in (Path.home() / ".claude/projects" / str(folder).replace("/", "-")).glob("*.jsonl")),
              key=lambda p: (p.stem == os.environ.get("CLAUDE_CODE_SESSION_ID"), p.stat().st_mtime))
if not logs:
    raise SystemExit("No Claude Code session log found: token usage unavailable.")

since = datetime.fromisoformat(args.since).astimezone() if args.since else None
usage, tools, models, times = {}, {}, Counter(), []
for line in logs[-1].open():
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if "timestamp" not in e:
        continue
    t = datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).astimezone()
    if since and t < since:
        continue
    times.append(t)
    m = e.get("message")
    if e.get("type") == "assistant" and isinstance(m, dict):
        if m.get("usage"):
            usage[m["id"]] = m["usage"]     # one message can span several lines; keep the last
            models[m.get("model", "?")] += 1
        for c in m.get("content", []):
            if isinstance(c, dict) and c.get("type") == "tool_use":
                tools[c["id"]] = c["name"]
if not times:
    raise SystemExit("No entries in that period.")
total = {k: sum(u.get(k) or 0 for u in usage.values()) for k in KEYS}
minutes = (max(times) - min(times)).total_seconds() / 60
print(f"{min(times):%Y-%m-%d %H:%M} to {max(times):%H:%M} ({minutes:.0f} min, waiting time included)")
print("tokens:", ", ".join(f"{k.replace('_tokens', '')} {v:,}" for k, v in total.items()))
print(f"model calls: {len(usage)}; tool calls: {len(tools)}", dict(Counter(tools.values()).most_common(8)))
print("models:", ", ".join(m for m in models if m != "<synthetic>"))
if args.note:
    log = ROOT / "reports/usage-log.md"
    if not log.exists():
        log.write_text("# Usage log\n\nFrom Claude Code's session logs, written by `scripts/usage.py`. "
                       "Elapsed time includes waiting for the user.\n\n"
                       "| Work | Date | Minutes | Input | Output | Cache read | Cache write | Tool calls |\n|---|---|---|---|---|---|---|---|\n")
    with log.open("a") as f:
        f.write(f"| {args.note} | {min(times):%Y-%m-%d} | {minutes:.0f} | " + " | ".join(f"{total[k]:,}" for k in KEYS) + f" | {len(tools)} |\n")
