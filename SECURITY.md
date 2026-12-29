# Security Policy

## Reporting a Vulnerability

If you discover a security issue in `blood-croniter` (for example, an out-of-bounds read/write, integer overflow, memory corruption across the C-ABI or WASM boundary, or unsafe wrapper behavior), please do **not** open a public issue with exploit details.

Instead, report it privately via GitHub Security Advisories on the repository (**Security → Advisories → Report a vulnerability**).

Please include:
- A minimal reproduction input (cron expression and `base_epoch`).
- Affected target (`cdylib` / Python wrapper / WASM loader).
- Observed behavior vs expected behavior.

## Supported Versions

This project is currently pre-alpha (`0.1.0`) targeting Blood `v0.0.26`. Security fixes are applied on the `main` branch.
