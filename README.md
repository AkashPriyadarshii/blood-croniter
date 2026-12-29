<h1 align="center">blood-croniter</h1>

<p align="center">
  Python <code>croniter</code> &amp; JS <code>cron-parser</code> rebuilt in pure Blood — native <code>cdylib</code> + WASM
</p>

<p align="center">
  <img alt="Blood 0.0.26" src="https://img.shields.io/badge/Blood-0.0.26-b91c1c?style=flat-square" />
  <img alt="caps: []" src="https://img.shields.io/badge/caps-%5B%5D-0f766e?style=flat-square" />
  <img alt="Benchmarks: TBD — measured in CI" src="https://img.shields.io/badge/Benchmarks-TBD%20%E2%80%94%20measured%20in%20CI-475569?style=flat-square" />
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-2563eb?style=flat-square" />
</p>

---

> **Pre-alpha (`0.1.0`) & non-affiliation:** `blood-croniter` targets Blood `v0.0.26` and has not yet been published to PyPI or npm. Native compilation and live ABI tests run in CI (see [.github/workflows/ci.yml](.github/workflows/ci.yml)). This project is not affiliated with `kiorky/croniter`, `fast-croniter`, `harrisiirak/cron-parser`, or the Blood compiler team.

## Why Blood?

- **One core, two targets:** a single zero-dependency `src/lib.blood` engine compiles to a native shared library (`libcroniter.so` / `libcroniter.dylib` + `croniter.h`) and a `wasm32-unknown-unknown` module (`croniter.wasm`).
- **Zero runtime dependencies:** `python/blood_croniter` uses only the Python standard library (`ctypes`), and `npm/index.mjs` uses only `node:fs/promises` and `WebAssembly`.
- **Iterative, bounded core:** no recursive parser or search loops, standard Vixie/`croniter` OR semantics when both day-of-month and day-of-week are restricted, and signed 64-bit overflow guards on `base_epoch`.

## Comparison

| Engine | Implementation | Runtime Deps | Native / WASM | Throughput (`bench/benchmark.py`) |
| --- | --- | --- | --- | --- |
| `croniter` | Pure Python | `python-dateutil` | No / No | TBD — measured in CI |
| `fast-croniter` | Rust (PyO3) | Compiled wheel | Native / No | TBD — measured in CI |
| `cron-parser` | JavaScript | `luxon` | No / No | TBD — measured in CI |
| **`blood-croniter`** | **Pure Blood `v0.0.26`** | **None** | **`cdylib` + `wasm32`** | **TBD — measured in CI** |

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
