# Contributing to blood-croniter

Thank you for your interest in contributing to `blood-croniter`.

## Scope & Design Rules

- Keep the core engine in `src/lib.blood` pure Blood (`v0.0.26`) with zero external dependencies.
- Blood `v0.0.26` syntax: `let` bindings are mutable by default (no `let mut`), use `@derive(Copy)` (no `copy struct`), and pass `mut out` at call sites taking `mut [u8]`.
- Keep `python/blood_croniter` and `npm/index.mjs` zero-dependency wrappers.
- Do not add fake or unverified benchmark numbers. Only record measurements produced by `python3 bench/benchmark.py` against real compiled artifacts.

## Local Checks

Before opening a pull request, run:

```bash
python3 -m py_compile python/blood_croniter/__init__.py tests/test_python_api.py bench/benchmark.py
python3 -m unittest discover -s tests -v
node --check npm/index.mjs
actionlint .github/workflows/ci.yml
```

If you have Blood `v0.0.26` installed locally, also build and run live C-ABI tests:

```bash
blood build croniter --release --emit cdylib --emit-header croniter.h -o libcroniter.so
BLOOD_CRONITER_LIB="$PWD/libcroniter.so" python3 -m unittest discover -s tests -v
```

## Pull Requests

- Use Conventional Commit style for commit messages.
- Keep changes small and focused on one logical fix or feature.
- Fill out `.github/PULL_REQUEST_TEMPLATE.md`, separating verified checks from anything not run locally.
