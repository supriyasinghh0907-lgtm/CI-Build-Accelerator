"""Parse CI job logs into step timings.

Log lines look like GitHub Actions raw logs:
    2026-12-11T15:00:01.1234567Z ##[group]Run pip install -r requirements.txt
    2026-12-11T15:00:41.0000000Z ##[endgroup]
"""
from __future__ import annotations
import re
from datetime import datetime
import pandas as pd

LINE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?Z (.*)$")
GROUP = re.compile(r"^##\[group\](?:Run )?(.*)$")

def _ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")

def parse_log(text: str) -> list[dict]:
    """Return one record per step: name, start, end, lines, errors."""
    steps, cur = [], None
    for raw in text.splitlines():
        m = LINE.match(raw)
        if not m:
            continue
        ts, body = _ts(m.group(1)), m.group(2)
        g = GROUP.match(body)
        if g:
            if cur:
                cur["end"] = ts; steps.append(cur)
            cur = {"name": g.group(1).strip(), "start": ts, "end": ts, "lines": 0, "errors": 0}
            continue
        if cur:
            cur["end"] = ts; cur["lines"] += 1
            if "##[error]" in body or " ERROR " in body:
                cur["errors"] += 1
    if cur:
        steps.append(cur)
    return steps

def step_durations(text: str) -> pd.DataFrame:
    df = pd.DataFrame(parse_log(text))
    if df.empty:
        return pd.DataFrame(columns=["name", "seconds", "lines", "errors"])
    df["seconds"] = (df.end - df.start).dt.total_seconds()
    return df.groupby("name", as_index=False).agg(seconds=("seconds", "sum"), lines=("lines", "sum"), errors=("errors", "sum"))

def slowest_steps(text: str, n: int = 5) -> pd.DataFrame:
    return step_durations(text).sort_values("seconds", ascending=False).head(n).reset_index(drop=True)
