"""Zero-dependency ctypes wrapper for the blood-croniter native C-ABI library."""

from __future__ import annotations

import ctypes
import os
import sys
import threading
from pathlib import Path
from typing import Optional

__all__ = [
    "BloodCroniterError",
    "LibraryNotFoundError",
    "InvalidCronError",
    "BufferTooSmallError",
    "NoMatchError",
    "InvalidEpochError",
    "load_library",
    "is_valid",
    "next",
    "prev",
]

# (2^63 - 1) - (4-year horizon 126230400 + 60s minute rounding)
_MAX_EPOCH = (2**63 - 1) - 126230460

_ERROR_MESSAGES = {
    -1: "invalid cron expression",
    -2: "output buffer too small",
    -3: "no matching timestamp within 4-year search horizon",
    -4: f"invalid base epoch (must be in 0..={_MAX_EPOCH})",
}


class BloodCroniterError(RuntimeError):
    """Base error for blood-croniter failures."""


class LibraryNotFoundError(BloodCroniterError):
    """Raised when the compiled native blood-croniter shared library is missing."""


class InvalidCronError(BloodCroniterError, ValueError):
    """Raised when a cron expression is invalid (error code -1)."""


class BufferTooSmallError(BloodCroniterError):
    """Raised when the native output buffer is too small (error code -2)."""


class NoMatchError(BloodCroniterError):
    """Raised when no timestamp matches within the search horizon (error code -3)."""


class InvalidEpochError(BloodCroniterError, ValueError):
    """Raised when base_epoch is outside [0, (2^63 - 1) - 126230460] (error code -4)."""


def _default_lib_names() -> tuple[str, ...]:
    if sys.platform == "darwin":
        return ("libcroniter.dylib", "libcroniter.so")
    if sys.platform == "win32":
        return ("croniter.dll", "libcroniter.dll")
    return ("libcroniter.so", "libcroniter.dylib")


def _candidate_paths() -> list[Path]:
    candidates: list[Path] = []
    repo_root = Path(__file__).resolve().parent.parent.parent
    pkg_dir = Path(__file__).resolve().parent
    for base in (pkg_dir, repo_root, repo_root / "build", repo_root / "target"):
        for name in _default_lib_names():
            candidates.append(base / name)
    return candidates


def _build_hint() -> str:
    return (
        "Native blood-croniter library not found. Build it with:\n"
        "  blood build croniter --release --emit cdylib --emit-header croniter.h -o libcroniter.so\n"
        "Or set BLOOD_CRONITER_LIB=/path/to/libcroniter.so"
    )


def _raise_for_code(code: int, expr: str) -> None:
    if code == -1:
        raise InvalidCronError(f"{_ERROR_MESSAGES[-1]}: {expr!r}")
    if code == -2:
        raise BufferTooSmallError(_ERROR_MESSAGES[-2])
    if code == -3:
        raise NoMatchError(f"{_ERROR_MESSAGES[-3]}: {expr!r}")
    if code == -4:
        raise InvalidEpochError(_ERROR_MESSAGES[-4])
    raise BloodCroniterError(f"blood-croniter native error code {code} for {expr!r}")


def _check_trap(lib: ctypes.CDLL) -> None:
    trap_fn = getattr(lib, "blood_last_trap_code", None)
    if trap_fn is None:
        return
    trap = int(trap_fn())
    if trap != 0:
        raise BloodCroniterError(f"blood runtime trap code {trap}")


def _configure_library(lib: ctypes.CDLL) -> ctypes.CDLL:
    lib.cron_is_valid.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
    lib.cron_is_valid.restype = ctypes.c_int32

    lib.cron_next.argtypes = [
        ctypes.c_char_p,
        ctypes.c_size_t,
        ctypes.c_int64,
        ctypes.c_char_p,
        ctypes.c_size_t,
    ]
    lib.cron_next.restype = ctypes.c_int32

    lib.cron_prev.argtypes = [
        ctypes.c_char_p,
        ctypes.c_size_t,
        ctypes.c_int64,
        ctypes.c_char_p,
        ctypes.c_size_t,
    ]
    lib.cron_prev.restype = ctypes.c_int32

    trap_fn = getattr(lib, "blood_last_trap_code", None)
    if trap_fn is not None:
        trap_fn.argtypes = []
        trap_fn.restype = ctypes.c_int32
    return lib


_CACHED_LIB: Optional[tuple[Path, ctypes.CDLL]] = None
_LIB_LOCK = threading.Lock()


def load_library(path: Optional[str | os.PathLike[str]] = None) -> ctypes.CDLL:
    """Load the native blood-croniter shared library via ctypes."""
    global _CACHED_LIB
    if path is not None:
        lib_path = Path(path)
        if not lib_path.is_file():
            raise LibraryNotFoundError(f"{_build_hint()}\n(missing explicit path: {lib_path})")
        return _configure_library(ctypes.CDLL(str(lib_path.resolve())))

    env_path = os.environ.get("BLOOD_CRONITER_LIB")
    if env_path:
        lib_path = Path(env_path)
        if not lib_path.is_file():
            raise LibraryNotFoundError(
                f"{_build_hint()}\n(BLOOD_CRONITER_LIB does not exist: {lib_path})"
            )
        resolved = lib_path.resolve()
        with _LIB_LOCK:
            if _CACHED_LIB is None or _CACHED_LIB[0] != resolved:
                _CACHED_LIB = (resolved, _configure_library(ctypes.CDLL(str(resolved))))
            return _CACHED_LIB[1]

    with _LIB_LOCK:
        if _CACHED_LIB is not None:
            return _CACHED_LIB[1]

        for candidate in _candidate_paths():
            if candidate.is_file():
                resolved = candidate.resolve()
                _CACHED_LIB = (resolved, _configure_library(ctypes.CDLL(str(resolved))))
                return _CACHED_LIB[1]

    raise LibraryNotFoundError(_build_hint())


def _encode_expr(expr: str) -> bytes:
    if not isinstance(expr, str):
        raise TypeError(f"cron expression must be str, got {type(expr).__name__}")
    return expr.encode("ascii")


def is_valid(expr: str, *, lib: Optional[ctypes.CDLL] = None) -> bool:
    """Return True if ``expr`` is a valid 5-field standard cron expression."""
    if not isinstance(expr, str):
        raise TypeError(f"cron expression must be str, got {type(expr).__name__}")
    try:
        raw = _encode_expr(expr)
    except UnicodeEncodeError:
        return False
    handle = lib if lib is not None else load_library()
    rc = int(handle.cron_is_valid(raw, len(raw)))
    _check_trap(handle)
    return rc == 1


def _decode_epoch_output(raw_out: bytes, buf_len: int, rc: int, expr: str) -> int:
    if rc < 1 or rc > buf_len:
        raise BloodCroniterError(
            f"blood-croniter returned out-of-range length {rc} (buffer size {buf_len}) for {expr!r}"
        )
    if not all(48 <= b <= 57 for b in raw_out):
        raise BloodCroniterError(
            f"blood-croniter returned non-numeric output {raw_out!r} for {expr!r}"
        )
    try:
        return int(raw_out.decode("ascii"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise BloodCroniterError(
            f"blood-croniter returned invalid ASCII timestamp {raw_out!r} for {expr!r}"
        ) from exc


def _call_step(fn_name: str, expr: str, base_epoch: int, lib: Optional[ctypes.CDLL]) -> int:
    if isinstance(base_epoch, bool) or not isinstance(base_epoch, int):
        raise TypeError(f"base_epoch must be int, got {type(base_epoch).__name__}")
    if base_epoch < 0 or base_epoch > _MAX_EPOCH:
        raise InvalidEpochError(_ERROR_MESSAGES[-4])
    try:
        raw = _encode_expr(expr)
    except UnicodeEncodeError as exc:
        raise InvalidCronError(f"{_ERROR_MESSAGES[-1]} (must be ASCII): {expr!r}") from exc
    handle = lib if lib is not None else load_library()
    buf = ctypes.create_string_buffer(32)
    fn = getattr(handle, fn_name)
    rc = int(fn(raw, len(raw), base_epoch, buf, len(buf)))
    _check_trap(handle)
    if rc < 0:
        _raise_for_code(rc, expr)
    return _decode_epoch_output(buf.raw[:rc], len(buf), rc, expr)


def next(expr: str, base_epoch: int, *, lib: Optional[ctypes.CDLL] = None) -> int:  # noqa: A001
    """Return the next matching UTC epoch second strictly after ``base_epoch``."""
    return _call_step("cron_next", expr, base_epoch, lib)


def prev(expr: str, base_epoch: int, *, lib: Optional[ctypes.CDLL] = None) -> int:
    """Return the previous matching UTC epoch second strictly before ``base_epoch``."""
    return _call_step("cron_prev", expr, base_epoch, lib)
