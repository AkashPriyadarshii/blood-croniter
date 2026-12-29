# blood-croniter

Zero-dependency cron expression engine written in Blood (`v0.0.26`), exporting a native C-ABI (`cdylib` + header) for Python (`ctypes`) and a `wasm32-unknown-unknown` target for Node.js/npm.

## Build & Verify
- Native C-ABI: `blood build croniter --release --emit cdylib --emit-header croniter.h -o libcroniter.so`
- WASM target: `blood build croniter --release --target wasm32-unknown-unknown --emit cdylib -o croniter.wasm`
- Python syntax: `python3 -m py_compile python/blood_croniter/__init__.py tests/test_python_api.py bench/benchmark.py`
- Python tests: `python3 -m unittest discover -s tests -v`
- Node syntax: `node --check npm/index.mjs`
- Workflow lint: `actionlint .github/workflows/ci.yml`
- Benchmark: `python3 bench/benchmark.py`

## Rules
- Pure Blood core in `src/lib.blood` with zero external dependencies and `namespace croniter`.
- `let` bindings are mutable by default in Blood `v0.0.26` (no `let mut`); use `@derive(Copy)` (no `copy struct`); use `mut out: [u8]` and pass `mut out` at call sites; use `u64` (no `usize`) and `.to_*()` conversions (no `as`).
- Non-generic `@export` C-ABI functions with no `fails` clauses; return `>= 0` on success, negative on error.
- Keep `python/blood_croniter` and `npm/` zero-dependency wrappers.
