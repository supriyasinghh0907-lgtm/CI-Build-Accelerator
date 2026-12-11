import random
from datetime import datetime, timedelta

STEPS = ["actions/checkout@v4", "pip install -r requirements.txt", "go build ./...", "pytest -q", "docker build .", "upload artifact"]

def make_log(n_lines: int, seed: int = 0, error_every: int = 0) -> str:
    rng = random.Random(seed); t = datetime(2026, 12, 11, 15, 0, 0); out = []
    per = max(1, n_lines // len(STEPS))
    for s in STEPS:
        out.append(f"{t:%Y-%m-%dT%H:%M:%S}.0000000Z ##[group]Run {s}")
        for i in range(per):
            t += timedelta(seconds=rng.choice([0, 0, 0, 1]))
            msg = "##[error]Process completed with exit code 1" if error_every and i % error_every == 0 else f"line {i} ok"
            out.append(f"{t:%Y-%m-%dT%H:%M:%S}.0000000Z {msg}")
        out.append(f"{t:%Y-%m-%dT%H:%M:%S}.0000000Z ##[endgroup]")
    return "\n".join(out)
