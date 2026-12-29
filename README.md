<h1 align="center">blood-croniter</h1>

<p align="center">
  Python <code>croniter</code> and JS <code>cron-parser</code> rebuilt in pure Blood: native <code>cdylib</code> + WASM
</p>

<p align="center">
  <a href="https://github.com/AkashPriyadarshii/blood-croniter/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/AkashPriyadarshii/blood-croniter/actions/workflows/ci.yml/badge.svg" /></a>
  <a href="https://awesome-blood.pages.dev/projects/AkashPriyadarshii/blood-croniter"><img alt="Awesome Blood Verified" src="https://awesome-blood.pages.dev/badges/AkashPriyadarshii/blood-croniter.svg" /></a>
  <a href="https://github.com/AkashPriyadarshii/blood-croniter/releases"><img alt="Release" src="https://img.shields.io/github/v/release/AkashPriyadarshii/blood-croniter?include_prereleases&style=flat-square" /></a>
  <a href="https://github.com/AkashPriyadarshii/blood-croniter/releases"><img alt="GitHub Downloads" src="https://img.shields.io/github/downloads/AkashPriyadarshii/blood-croniter/total?style=flat-square" /></a>
  <img alt="Blood 0.0.26" src="https://img.shields.io/badge/Blood-0.0.26-b91c1c?style=flat-square" />
  <img alt="caps: []" src="https://img.shields.io/badge/caps-%5B%5D-0f766e?style=flat-square" />
  <img alt="WASM: 9.4 KB (0 imports)" src="https://img.shields.io/badge/WASM-9.4%20KB%20(0%20imports)-7c3aed?style=flat-square" />
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2563eb?style=flat-square" /></a>
</p>

---

> **Pre-alpha (`0.2.0`) & non-affiliation:** `blood-croniter` targets Blood `v0.0.26` and has not yet been published to PyPI or npm (download prebuilt binaries and checksums from [GitHub Releases](https://github.com/AkashPriyadarshii/blood-croniter/releases)). Built and verified locally on Linux `aarch64` (`libcroniter.so`: `87 KB`, `croniter.wasm`: `9.4 KB`, `0` WASM imports, Python `ctypes` `13/13 OK`, Node WASM live OK). Not affiliated with `kiorky/croniter`, `fast-croniter`, `harrisiirak/cron-parser`, or the Blood compiler team.

## Why Blood?

- **One core, two targets:** a single zero-dependency `src/lib.blood` engine compiles to a native shared library (`87 KB` `libcroniter.so` + `croniter.h`) and a **`9.4 KB` zero-import `wasm32-unknown-unknown` module** (`croniter.wasm`).
- **Zero runtime dependencies:** `python/blood_croniter` uses only the Python standard library (`ctypes`), and `npm/index.mjs` uses only `node:fs/promises` and `WebAssembly`.
- **Iterative, bounded core:** no recursive parser or search loops, standard Vixie/`croniter` OR semantics when both day-of-month and day-of-week are restricted, and signed 64-bit overflow guards on `base_epoch`.

## Comparison

Measured on **2026-12-29** on Linux `aarch64` (`6.1.172-android14`, 4x Cortex-A720 up to 2.0 GHz + 4x Cortex-X4 up to 3.4 GHz), Python `3.12.16` (throwaway `uv` venv), Node `v26.15.1`, Blood `0.0.26`. Raw machine-readable output: [`bench/results-aarch64.json`](bench/results-aarch64.json).

| Engine | Implementation | Runtime Deps | Native / WASM | Median (20k `next()` calls) | Throughput | vs `croniter` |
| --- | --- | --- | --- | --- | --- | --- |
| `croniter` `8.0.1` | Pure Python | `python-dateutil`, `tzdata` | No / No | `812.27 ms` (min `811.72 ms`) | `24,622 ops/s` | `1.00x` |
| `fast-croniter` `0.2.0` | Rust (PyO3) | `python-dateutil`, `abi3` wheel | Native / No | `52.96 ms` (min `52.84 ms`) | `377,661 ops/s` | `15.34x` |
| `cron-parser` | JavaScript | `luxon` | No / No | TBD | TBD | TBD |
| **`blood-croniter` (native)** | **Pure Blood `v0.0.26`** | **None** | **`87 KB` `.so` (`ctypes`)** | **`84.53 ms` (min `83.78 ms`)** | **`236,596 ops/s`** | **`9.61x`** |
| **`blood-croniter` (WASM)** | **Pure Blood `v0.0.26`** | **None** | **`9.4 KB` `.wasm` (0 imports, Node ESM)** | **`47.60 ms` (min `40.66 ms`)** | **`420,182 ops/s`** | **`17.07x`** |

Methodology: 4 expressions (`*/5 * * * *`, `0 9-17 * * 1-5`, `15,45 */2 1,15 * *`, `0 0 1 1 *`) from `base_epoch = 1700000000`, `5,000` iterations each (`20,000` `next()` calls per pass), `400` warmup calls, `3` passes. All four engines matched identically on every expression (`1700000100`, `1700038800`, `1700007300`, `1704067200`). Python passes ran `gc.collect()` before timing and disabled GC inside the timed loop; Node ran `globalThis.gc()` via `--expose-gc` before each pass (V8 GC remained active during the loop). `blood-croniter` native timings include per-call `ctypes` buffer allocation and ASCII encoding/decoding; WASM timings include per-call `blood_alloc`/`blood_free` and UTF-8 encode/decode in `npm/index.mjs`. Pass-to-pass spread on Node WASM (`53.34` -> `47.60` -> `40.66 ms`) reflects V8 tier-up during early passes.

## Supported Cron Syntax

Standard 5-field UTC expressions: `minute hour day-of-month month day-of-week`

- Wildcard: `*`
- Single values: `0`, `15`, `59`
- Ranges: `1-5`, `9-17`
- Steps: `*/5`, `0-30/10`, `5/15`
- Lists: `1,15,30`, `0,10-20/2,59`

Field bounds:
- Minute: `0..=59`
- Hour: `0..=23`
- Day of month: `1..=31`
- Month: `1..=12`
- Day of week: `0..=6` (Sunday = `0`)

When both day-of-month and day-of-week are restricted (neither is `*`), a date matches if **either** field matches (standard Vixie / `croniter` OR rule).

## Prebuilt Release Artifacts

Every tagged `v*.*.*` release builds and attaches verified binaries via [`.github/workflows/release.yml`](.github/workflows/release.yml):

- Linux `x86_64`: `libcroniter.so` + `croniter.h`
- macOS `arm64`: `libcroniter.dylib` + `croniter.h`
- WebAssembly (`wasm32-unknown-unknown`, `0` imports): `croniter.wasm`
- Checksums: `SHA256SUMS.txt`

Download from [GitHub Releases](https://github.com/AkashPriyadarshii/blood-croniter/releases). PyPI and npm packages are not published yet.

## Build

Requires Blood `v0.0.26` (installed via `AkashPriyadarshii/setup-blood` in CI). Linux WASM builds also require `lld` (`wasm-ld`).

```bash
# Native shared library + C header
blood build croniter --release --emit cdylib --emit-header croniter.h -o libcroniter.so

# WebAssembly module
blood build croniter --release --target wasm32-unknown-unknown --emit cdylib -o croniter.wasm
```

## C-ABI Surface

| Symbol | Signature (Blood) | Return |
| --- | --- | --- |
| `cron_is_valid` | `(expr: [u8]) -> i32` | `1` valid, `0` invalid |
| `cron_next` | `(expr: [u8], base_epoch: i64, out: mut [u8]) -> i32` | byte count written to `out` (ASCII epoch seconds), `< 0` on error |
| `cron_prev` | `(expr: [u8], base_epoch: i64, out: mut [u8]) -> i32` | byte count written to `out` (ASCII epoch seconds), `< 0` on error |

Slices `[u8]` / `mut [u8]` map to `(ptr, size_t)` in C. Callers should check `blood_last_trap_code()` if a native trap occurs.

Error codes:
- `-1`: invalid cron expression
- `-2`: output buffer too small
- `-3`: no matching timestamp within search horizon (4 years)
- `-4`: invalid base epoch (must be in `0..=9223372036728545347`)

## Python Usage

```python
from blood_croniter import is_valid, next, prev

is_valid("*/5 * * * *")            # True
next("*/5 * * * *", 1700000000)    # 1700000100 (int epoch seconds)
prev("0 * * * *", 1700000000)      # 1699999200 (int epoch seconds)
```

- Set `BLOOD_CRONITER_LIB=/path/to/libcroniter.so` to pick an explicit shared library. If `BLOOD_CRONITER_LIB` is set and missing, `load_library()` fails fast with `LibraryNotFoundError`.
- If no compiled library is found, the wrapper raises `LibraryNotFoundError` with build instructions instead of falling back to another engine.

## JavaScript / WASM Usage (Node.js only)

```js
import { loadCroniter } from "./npm/index.mjs";

const cron = await loadCroniter("./croniter.wasm");
cron.isValid("*/5 * * * *");
```

`npm/index.mjs` is a Node.js-only loader (uses `node:fs/promises` for file paths). It requires `croniter.wasm` to export `memory`, `blood_alloc`, `blood_free`, `cron_is_valid`, `cron_next`, and `cron_prev`, and refuses to write to hardcoded linear memory offsets when an allocator is absent.

## Tests & Benchmark

```bash
# Python syntax check
python3 -m py_compile python/blood_croniter/__init__.py tests/test_python_api.py bench/benchmark.py

# Offline Python API & reference tests (live ABI test runs when BLOOD_CRONITER_LIB is set)
python3 -m unittest discover -s tests -v

# Node syntax check
node --check npm/index.mjs

# Workflow lint
actionlint .github/workflows/ci.yml

# 3-way benchmark (skips uninstalled engines)
python3 bench/benchmark.py
```

## Suggested GitHub Topics

`blood` · `blood-lang` · `cron` · `croniter` · `cron-parser` · `c-abi` · `cdylib` · `wasm` · `webassembly` · `ctypes`

## Governance & License

- [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [NOTICE.md](NOTICE.md) · [CHANGELOG.md](CHANGELOG.md)
- MIT — see [LICENSE](LICENSE).
