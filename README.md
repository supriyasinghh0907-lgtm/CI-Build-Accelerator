# CI Build Accelerator

A small multi-service repo (Python and Go) with **two GitHub Actions pipelines for the same code**:
a slow, typical `baseline` pipeline and an `optimized` one. A third workflow, **CI doctor**, pulls
real run timings from the GitHub API, compares the two, and lists the slowest steps.

The point: find where CI time actually goes, fix the biggest bottlenecks first, and prove the
result with measured numbers, the same loop a customer engineer runs inside a customer's pipeline.

## What is in the repo

| Path | What it is |
|---|---|
| `services/logparse` | Python service that parses CI job logs into step timings (pandas, pyarrow); 45 tests, including integration tests on 60,000 to 120,000-line generated logs |
| `services/cachekey` | Go package that builds CI cache keys from lockfiles, with restore-key fallbacks; unit tests and a benchmark |
| `services/logparse/Dockerfile` | Dependencies installed in their own layer so code changes reuse the cached layer |
| `.github/workflows/baseline.yml` | One job, everything sequential, no caching, `docker build --no-cache` |
| `.github/workflows/optimized.yml` | 3 parallel jobs, Python tests split into 4 shards, cached virtualenv, Go build cache, Docker layer cache (GitHub Actions cache) |
| `.github/workflows/ci-report.yml` | Runs `tools/ci_doctor.py` and writes the comparison to the run summary |
| `tools/ci_doctor.py` | Standard-library CLI: median warm-cache wall-clock per workflow, cache hits, slowest steps |

## Optimizations, and why each one

1. **Parallel jobs.** Python tests, Go tests, and the Docker build do not depend on each other, so they run at the same time. Pipeline time becomes the slowest job, not the sum.
2. **Test sharding.** `conftest.py` assigns each test to 1 of 4 shards by a stable hash of its ID, so shards never overlap and together run the full suite.
3. **Cached virtualenv.** Keyed on the hash of the requirements files; on a hit the install step is skipped entirely, not just served from a download cache.
4. **Go build cache** through `actions/setup-go`.
5. **Docker layer cache** through Buildx and the GitHub Actions cache backend; the dependency layer is rebuilt only when `requirements.txt` changes.
6. **Concurrency control** cancels superseded runs on the same branch.

## Results (measured on GitHub-hosted runners)

Run `baseline` and `optimized` 3 times each, then run `ci-report`. The first optimized run fills the
caches, so CI doctor reports the median of the warm runs and shows the cold first run separately.

_Results table goes here after the runs._

## Run locally

```bash
pip install -r services/logparse/requirements-dev.txt
cd services/logparse && python -m pytest -q          # full suite
SHARD=1 TOTAL_SHARDS=4 python -m pytest -q           # one shard
cd ../cachekey && go test ./... && go test -bench=. ./...
python tools/ci_doctor.py --repo <owner>/CI-Build-Accelerator
python -m pytest -q tools/tests                       # CI doctor tests
```
