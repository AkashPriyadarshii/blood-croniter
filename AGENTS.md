# blood-croniter

Zero-dependency cron expression engine written in Blood (`v0.0.26`), exporting a native C-ABI (`cdylib` + header) for Python (`ctypes`) and a `wasm32-unknown-unknown` target for JS/npm.

## Build & Verify
- Native C-ABI: `blood build croniter --release --emit cdylib --emit-header croniter.h -o libcroniter.so`
- WASM target: `blood build croniter --release --target wasm32-unknown-unknown --emit cdylib -o croniter.wasm`
- Python tests: `python3 -m unittest discover -s tests -v`
- Workflow lint: `actionlint .github/workflows/ci.yml`
- Benchmark: `python3 bench/benchmark.py`

## Rules
- Pure Blood core in `src/lib.blood` with zero external dependencies.
- Use immutable `let` bindings and `@derive(Copy)` (no `let mut`, no `copy struct`).
- Non-generic `@export` C-ABI functions with no `fails` clauses; return `>= 0` on success, negative on error.
- Keep `python/blood_croniter` and `npm/` zero-dependency wrappers.
