"""Integration tests: parse large generated CI logs end to end (the slow part of the suite)."""
import pytest
from logparse import step_durations
from tests.gen import make_log, STEPS

@pytest.mark.parametrize("seed", range(24))
def test_large_log_every_step_found(seed):
    df = step_durations(make_log(120_000, seed=seed))
    assert set(df.name) == {f"{s}" for s in STEPS}
    assert (df.seconds >= 0).all()

@pytest.mark.parametrize("seed", range(8))
def test_large_log_errors_counted(seed):
    df = step_durations(make_log(60_000, seed=seed, error_every=1000))
    assert df.errors.sum() == 60
