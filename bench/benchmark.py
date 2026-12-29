"""3-way benchmark harness: Python croniter vs Rust fast-croniter vs blood-croniter.

Gracefully skips any engine that is not installed or built locally.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

EXPRESSIONS = [
    "*/5 * * * *",
    "0 9-17 * * 1-5",
    "15,45 */2 1,15 * *",
    "0 0 1 1 *",
]
BASE_EPOCH = 1700000000  # 2023-11-14T22:13:20Z
ITERATIONS = 5000


def bench_python_croniter() -> float | None:
    try:
        from croniter import croniter  # type: ignore[import-not-found]
    except ImportError:
        print("skip  croniter (Python)    — not installed (pip install croniter)")
        return None
    t0 = time.perf_counter()
    for _ in range(ITERATIONS):
        for expr in EXPRESSIONS:
            it = croniter(expr, BASE_EPOCH)
            _ = it.get_next()
    return time.perf_counter() - t0


def bench_fast_croniter() -> float | None:
    try:
        import fast_croniter  # type: ignore[import-not-found]
    except ImportError:
        print("skip  fast-croniter (Rust) — not installed (pip install fast-croniter)")
        return None
    t0 = time.perf_counter()
    for _ in range(ITERATIONS):
        for expr in EXPRESSIONS:
            _ = fast_croniter.croniter(expr, BASE_EPOCH).get_next()
    return time.perf_counter() - t0


def bench_blood_croniter() -> float | None:
    import blood_croniter

    try:
        lib = blood_croniter.load_library()
    except blood_croniter.LibraryNotFoundError:
        print("skip  blood-croniter       — native lib not built (run blood build ...)")
        return None
    t0 = time.perf_counter()
    for _ in range(ITERATIONS):
        for expr in EXPRESSIONS:
            _ = blood_croniter.next(expr, BASE_EPOCH, lib=lib)
    return time.perf_counter() - t0


def main() -> int:
    total_calls = ITERATIONS * len(EXPRESSIONS)
    print(f"blood-croniter benchmark ({total_calls} next() calls per engine)\n")
    runners = [
        ("croniter (Python)", bench_python_croniter),
        ("fast-croniter (Rust)", bench_fast_croniter),
        ("blood-croniter (Blood)", bench_blood_croniter),
    ]
    completed = 0
    for name, fn in runners:
        elapsed = fn()
        if elapsed is not None:
            completed += 1
            ops = total_calls / elapsed if elapsed > 0 else float("inf")
            print(f"done  {name:<22} {elapsed * 1000:8.2f} ms  ({ops:,.0f} ops/s)")
    if completed == 0:
        print("\nNo engines available to benchmark.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
