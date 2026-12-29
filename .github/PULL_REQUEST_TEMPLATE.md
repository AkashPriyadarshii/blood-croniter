## Summary

- What changed and why?

## Verification

- [ ] `python3 -m py_compile python/blood_croniter/__init__.py tests/test_python_api.py bench/benchmark.py`
- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `node --check npm/index.mjs`
- [ ] `actionlint .github/workflows/ci.yml`
- [ ] Live Blood `v0.0.26` build & `BLOOD_CRONITER_LIB` test (or note why not run locally)

## Notes

- Any breaking changes, follow-ups, or unverified gaps:
