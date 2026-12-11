import pytest
from logparse import parse_log, step_durations, slowest_steps

LOG = """2026-12-11T15:00:00.1Z ##[group]Run actions/checkout@v4
2026-12-11T15:00:02.1Z fetched
2026-12-11T15:00:03.1Z ##[endgroup]
2026-12-11T15:00:03.2Z ##[group]Run pip install -r requirements.txt
2026-12-11T15:00:40.0Z Successfully installed pandas
2026-12-11T15:00:41.0Z ##[endgroup]
2026-12-11T15:00:41.5Z ##[group]Run pytest -q
2026-12-11T15:00:50.0Z ##[error]1 failed
2026-12-11T15:01:10.0Z ##[endgroup]
"""

def test_parses_three_steps():
    assert [s["name"] for s in parse_log(LOG)] == ["actions/checkout@v4", "pip install -r requirements.txt", "pytest -q"]

def test_durations():
    d = step_durations(LOG).set_index("name").seconds
    assert d["pip install -r requirements.txt"] == 38 and d["pytest -q"] == 29

def test_errors_counted():
    assert step_durations(LOG).set_index("name").errors["pytest -q"] == 1

def test_slowest_first():
    assert slowest_steps(LOG, 1).name[0] == "pip install -r requirements.txt"

def test_ignores_noise_and_empty():
    assert parse_log("no timestamps here\n\n") == [] and step_durations("").empty

@pytest.mark.parametrize("n", [1, 2, 3, 5, 8, 13, 21, 34])
def test_n_slowest_bounded(n):
    assert len(slowest_steps(LOG, n)) == min(n, 3)
