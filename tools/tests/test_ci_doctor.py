import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ci_doctor as d

def fake_api(runs_by_wf, jobs_by_run):
    def get(path):
        if "/workflows/" in path:
            wf = path.split("/workflows/")[1].split("/")[0]
            return {"workflow_runs": runs_by_wf[wf]}
        rid = int(path.split("/runs/")[1].split("/")[0])
        return {"jobs": jobs_by_run[rid]}
    return get

def run(i, start, end):
    return {"id": i, "run_started_at": start, "updated_at": end}

def step(name, a, b, conclusion="success"):
    return {"name": name, "started_at": a, "completed_at": b, "conclusion": conclusion}

RUNS = {"baseline.yml": [run(1, "2026-12-11T10:00:00Z", "2026-12-11T10:04:00Z"),
                         run(2, "2026-12-11T11:00:00Z", "2026-12-11T11:04:10Z"),
                         run(3, "2026-12-11T12:00:00Z", "2026-12-11T12:03:50Z")],
        "optimized.yml": [run(4, "2026-12-11T10:00:00Z", "2026-12-11T10:02:30Z"),
                          run(5, "2026-12-11T11:00:00Z", "2026-12-11T11:01:00Z"),
                          run(6, "2026-12-11T12:00:00Z", "2026-12-11T12:01:00Z")]}
JOBS = {1: [{"steps": [step("Install Python dependencies", "2026-12-11T10:00:10Z", "2026-12-11T10:01:10Z")]}],
        2: [{"steps": [step("Install Python dependencies", "2026-12-11T11:00:10Z", "2026-12-11T11:01:20Z")]}],
        3: [{"steps": [step("Install Python dependencies", "2026-12-11T12:00:10Z", "2026-12-11T12:01:00Z")]}],
        4: [{"steps": [step("Install Python dependencies (only on cache miss)", "2026-12-11T10:00:10Z", "2026-12-11T10:01:10Z")]}] * 4,
        5: [{"steps": [step("Install Python dependencies (only on cache miss)", None, None, "skipped")]}] * 4,
        6: [{"steps": [step("Install Python dependencies (only on cache miss)", None, None, "skipped")]}] * 4}

def test_warm_median_ignores_first_run():
    s = d.workflow_stats("o/r", "optimized.yml", get=fake_api(RUNS, JOBS))
    assert s["median_s"] == 60 and s["first_run_s"] == 150 and s["jobs"] == 4

def test_cache_hits_counted():
    s = d.workflow_stats("o/r", "optimized.yml", get=fake_api(RUNS, JOBS))
    assert s["dependency_installs_skipped"] == 8

def test_report_cut_and_slowest_step():
    g = fake_api(RUNS, JOBS)
    text = d.report(d.workflow_stats("o/r", "baseline.yml", get=g), d.workflow_stats("o/r", "optimized.yml", get=g))
    assert "Pipeline time cut: 75%" in text and "Install Python dependencies: 60 s" in text
