# Changelog

All notable changes to `blood-croniter` will be documented in this file.

## [Unreleased]

### Changed
- Aligned `package.blood` to canonical Blood `v0.0.26` `Package { ... Ffi { ... } }` syntax.
- Added `namespace croniter` and `mut` call-site forwarding in `src/lib.blood`.
- Replaced recursive parser, matcher, search, and integer-formatting helpers with iterative `while` loops.
- Fixed DOM + DOW combination to standard Vixie/`croniter` OR semantics when both fields are restricted.
- Added signed 64-bit overflow guard on `base_epoch` (`0..=9223372036728545347`) in Blood, Python, and JS wrappers.
- Hardened `python/blood_croniter/__init__.py` with `threading.Lock()` library caching, fail-fast `BLOOD_CRONITER_LIB` handling, ASCII `UnicodeEncodeError`/`UnicodeDecodeError` guards, and strict `1 <= rc <= len(buf)` + digits-only output validation.
- Hardened `npm/index.mjs` by removing hardcoded WASM linear memory offset `64`, requiring exported `blood_alloc`/`blood_free`, validating memory bounds and epoch ranges, and documenting Node-only loading.
- Pinned all GitHub Actions in `.github/workflows/ci.yml` to 40-hex commit SHAs, added a `lint` job, installed `lld` for Linux WASM builds, and uploaded native/WASM artifacts.
- Added governance docs (`CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `NOTICE.md`, `CHANGELOG.md`, `.github/dependabot.yml`, `.github/PULL_REQUEST_TEMPLATE.md`).

### Added
- Regression tests in `tests/test_python_api.py` covering overflow epochs, non-ASCII safety, `rc` bounds and non-digit output, missing `BLOOD_CRONITER_LIB`, DOM+DOW OR semantics, and gated live C-ABI round-trip testing.

## [0.1.0] - 2026-12-29

### Added
- Initial Blood `v0.0.26` 5-field cron engine scaffold (`src/lib.blood`, `package.blood`).
- Zero-dependency Python `ctypes` wrapper (`python/blood_croniter`) and Node.js WASM loader (`npm/index.mjs`).
- Benchmark harness (`bench/benchmark.py`) and initial CI workflow.
