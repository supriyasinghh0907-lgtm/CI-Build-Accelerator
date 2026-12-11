"""CI doctor: compare two GitHub Actions workflows and find the slowest steps.

Uses only the standard library and the GitHub REST API:
  python tools/ci_doctor.py --repo owner/name [--baseline baseline.yml] [--optimized optimized.yml]
Set GITHUB_TOKEN for higher rate limits (it is set automatically inside Actions).
"""
from __future__ import annotations
import argparse, json, os, statistics, urllib.request
from datetime import datetime

API = "https://api.github.com"

def _get(path: str) -> dict:
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def _t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")

def secs(a: str | None, b: str | None) -> float:
    return (_t(b) - _t(a)).total_seconds() if a and b else 0.0

def workflow_stats(repo: str, wf: str, get=_get, limit: int = 10) -> dict:
    runs = get(f"/repos/{repo}/actions/workflows/{wf}/runs?status=success&per_page={limit}")["workflow_runs"]
    runs = sorted(runs, key=lambda r: r["run_started_at"])
    durations, steps, cache_hits, jobs_n = [], {}, 0, []
    for r in runs:
        durations.append(secs(r["run_started_at"], r["updated_at"]))
        jobs = get(f"/repos/{repo}/actions/runs/{r['id']}/jobs?per_page=100")["jobs"]
        jobs_n.append(len(jobs))
        for j in jobs:
            for s in j.get("steps", []):
                steps.setdefault(s["name"], []).append(secs(s.get("started_at"), s.get("completed_at")))
                if s["name"].startswith("Install Python dependencies") and s.get("conclusion") == "skipped":
                    cache_hits += 1
    warm = durations[1:] if len(durations) > 1 else durations   # first run fills the caches
    slow = sorted(((n, statistics.median(v)) for n, v in steps.items()), key=lambda x: -x[1])[:5]
    return {"workflow": wf, "runs": len(runs), "median_s": statistics.median(warm) if warm else 0.0,
            "first_run_s": durations[0] if durations else 0.0, "jobs": max(jobs_n, default=0),
            "slowest_steps": slow, "dependency_installs_skipped": cache_hits}

def report(b: dict, o: dict) -> str:
    cut = (1 - o["median_s"] / b["median_s"]) * 100 if b["median_s"] else 0.0
    lines = ["# CI doctor report", "",
             "| Workflow | Successful runs | Parallel jobs | Median wall-clock (warm cache) |", "|---|---|---|---|",
             f"| {b['workflow']} | {b['runs']} | {b['jobs']} | {b['median_s']:.0f} s |",
             f"| {o['workflow']} | {o['runs']} | {o['jobs']} | {o['median_s']:.0f} s |", "",
             f"**Pipeline time cut: {cut:.0f}%** ({b['median_s']:.0f} s to {o['median_s']:.0f} s); "
             f"dependency installs skipped by cache: {o['dependency_installs_skipped']}", "",
             f"## Slowest steps in {b['workflow']} (median seconds)", ""]
    lines += [f"{i}. {n}: {s:.0f} s" for i, (n, s) in enumerate(b["slowest_steps"], 1)]
    return "\n".join(lines) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--baseline", default="baseline.yml")
    ap.add_argument("--optimized", default="optimized.yml")
    ap.add_argument("--summary")
    a = ap.parse_args()
    text = report(workflow_stats(a.repo, a.baseline), workflow_stats(a.repo, a.optimized))
    print(text)
    if a.summary:
        with open(a.summary, "a") as f:
            f.write(text)

if __name__ == "__main__":
    main()
