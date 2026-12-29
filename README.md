# blood-croniter

Zero-dependency 5-field cron expression engine written in [Blood](https://github.com/anomalyco/blood) (`v0.0.26`), targeting:

- **Native C-ABI (`cdylib` + `.h` header)** for Python via `ctypes` (`python/blood_croniter`)
- **WebAssembly (`wasm32-unknown-unknown`)** for JavaScript / npm (`npm/index.mjs`)

## Supported Cron Syntax

Standard 5-field expressions: `minute hour day-of-month month day-of-week`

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

## Build

Requires the Blood compiler (`v0.0.26+`, installed via `AkashPriyadarshii/setup-blood@v0.1.1` in CI).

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
- `-4`: invalid base epoch (must be `>= 0`)

## Python Usage

```python
from blood_croniter import is_valid, next, prev

is_valid("*/5 * * * *")            # True
next("*/5 * * * *", 1700000000)    # 1700000100 (int epoch seconds)
prev("0 * * * *", 1700000000)      # 1699999200 (int epoch seconds)
```

If the native library (`libcroniter.so`, `libcroniter.dylib`, or `croniter.dll`) has not been built yet, the wrapper raises `LibraryNotFoundError` with build instructions instead of silently substituting another engine.

## JavaScript / WASM Usage

```js
import { loadCroniter } from "./npm/index.mjs";

const cron = await loadCroniter("./croniter.wasm");
cron.isValid("*/5 * * * *");
```

`npm/index.mjs` is a minimal zero-dependency `WebAssembly.instantiate` loader that expects a compiled `croniter.wasm` artifact.

## Tests & Benchmark

```bash
# Offline Python API & reference tests
python3 -m unittest discover -s tests -v

# 3-way benchmark (gracefully skips uninstalled libraries)
python3 bench/benchmark.py
```

## License

MIT — see [LICENSE](LICENSE).
