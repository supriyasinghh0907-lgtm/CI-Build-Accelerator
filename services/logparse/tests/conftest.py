"""Deterministic test sharding: run with SHARD=i TOTAL_SHARDS=n to execute 1/n of the suite.

Tests are assigned by a stable hash of their node id, so every shard gets a fixed,
non-overlapping slice and the union of all shards is the full suite.
"""
import os, zlib

def pytest_collection_modifyitems(config, items):
    total = int(os.environ.get("TOTAL_SHARDS", "1"))
    shard = int(os.environ.get("SHARD", "1"))
    if total <= 1:
        return
    keep, drop = [], []
    for it in items:
        (keep if zlib.crc32(it.nodeid.encode()) % total == shard - 1 else drop).append(it)
    items[:] = keep
    config.hook.pytest_deselected(items=drop)
