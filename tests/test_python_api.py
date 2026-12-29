"""Unit tests for the blood-croniter Python wrapper, reference semantics, and optional live ABI."""

from __future__ import annotations

import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import blood_croniter  # noqa: E402


class _FakeLib:
    """Minimal mock of the blood-croniter C-ABI surface for offline wrapper tests."""

    def __init__(self, trap: int = 0, mode: str = "normal") -> None:
        self._trap = trap
        self._mode = mode

    def blood_last_trap_code(self) -> int:
        return self._trap

    def cron_is_valid(self, expr: bytes, length: int) -> int:
        text = expr[:length].decode("ascii")
        return 1 if len(text.split()) == 5 else 0

    def cron_next(self, expr: bytes, length: int, base_epoch: int, out, out_len: int) -> int:
        if self._mode == "zero_rc":
            return 0
        if self._mode == "big_rc":
            return out_len + 1
        if self._mode == "non_digit":
            out.value = b"123abc"
            return 6
        text = expr[:length].decode("ascii")
        if text == "BAD":
            return -1
        if text == "SMALL":
            return -2
        if text == "NOMATCH":
            return -3
        if base_epoch < 0:
            return -4
        result = str(base_epoch + 60).encode("ascii")
        out.value = result
        return len(result)

    def cron_prev(self, expr: bytes, length: int, base_epoch: int, out, out_len: int) -> int:
        text = expr[:length].decode("ascii")
        if text == "BAD":
            return -1
        result = str(base_epoch - 60).encode("ascii")
        out.value = result
        return len(result)


def _vixie_day_matches(dom_field: str, dow_field: str, day: int, cron_dow: int) -> bool:
    """Reference Vixie/croniter DOM+DOW rule (OR when both are restricted)."""
    dom_wild = dom_field == "*"
    dow_wild = dow_field == "*"
    dom_ok = dom_wild or (str(day) == dom_field)
    dow_ok = dow_wild or (str(cron_dow) == dow_field)
    if dom_wild and dow_wild:
        return True
    if dom_wild:
        return dow_ok
    if dow_wild:
        return dom_ok
    return dom_ok or dow_ok


class TestPythonApi(unittest.TestCase):
    def test_missing_library_raises_clear_hint(self) -> None:
        with mock.patch.dict(os.environ, {"BLOOD_CRONITER_LIB": ""}, clear=False):
            with mock.patch.object(blood_croniter, "_CACHED_LIB", None):
                with self.assertRaises(blood_croniter.LibraryNotFoundError) as ctx:
                    blood_croniter.load_library("/nonexistent/libcroniter.so")
        self.assertIn("blood build croniter", str(ctx.exception))

    def test_missing_env_lib_fails_fast(self) -> None:
        missing = "/nonexistent/from-env/libcroniter.so"
        with mock.patch.dict(os.environ, {"BLOOD_CRONITER_LIB": missing}, clear=False):
            with mock.patch.object(blood_croniter, "_CACHED_LIB", None):
                with self.assertRaises(blood_croniter.LibraryNotFoundError) as ctx:
                    blood_croniter.load_library()
        self.assertIn("BLOOD_CRONITER_LIB", str(ctx.exception))
        self.assertIn(missing, str(ctx.exception))

    def test_is_valid_with_mock_lib(self) -> None:
        fake = _FakeLib()
        self.assertTrue(blood_croniter.is_valid("*/5 * * * *", lib=fake))  # type: ignore[arg-type]
        self.assertFalse(blood_croniter.is_valid("invalid", lib=fake))  # type: ignore[arg-type]

    def test_non_ascii_expr_safety(self) -> None:
        fake = _FakeLib()
        self.assertFalse(blood_croniter.is_valid("*/5 * * * é", lib=fake))  # type: ignore[arg-type]
        with self.assertRaises(blood_croniter.InvalidCronError):
            blood_croniter.next("*/5 * * * é", 1700000000, lib=fake)  # type: ignore[arg-type]

    def test_next_and_prev_with_mock_lib(self) -> None:
        fake = _FakeLib()
        base = 1700000000
        self.assertEqual(
            blood_croniter.next("* * * * *", base, lib=fake),  # type: ignore[arg-type]
            base + 60,
        )
        self.assertEqual(
            blood_croniter.prev("* * * * *", base, lib=fake),  # type: ignore[arg-type]
            base - 60,
        )

    def test_error_code_mapping(self) -> None:
        fake = _FakeLib()
        with self.assertRaises(blood_croniter.InvalidCronError):
            blood_croniter.next("BAD", 1700000000, lib=fake)  # type: ignore[arg-type]
        with self.assertRaises(blood_croniter.BufferTooSmallError):
            blood_croniter.next("SMALL", 1700000000, lib=fake)  # type: ignore[arg-type]
        with self.assertRaises(blood_croniter.NoMatchError):
            blood_croniter.next("NOMATCH", 1700000000, lib=fake)  # type: ignore[arg-type]
        with self.assertRaises(blood_croniter.InvalidEpochError):
            blood_croniter.next("* * * * *", -1, lib=fake)  # type: ignore[arg-type]

    def test_epoch_overflow_rejected(self) -> None:
        fake = _FakeLib()
        max_ok = (2**63 - 1) - 126230460
        for bad_epoch in (max_ok + 1, 2**63, 2**64):
            with self.subTest(bad_epoch=bad_epoch):
                with self.assertRaises(blood_croniter.InvalidEpochError):
                    blood_croniter.next("* * * * *", bad_epoch, lib=fake)  # type: ignore[arg-type]
                with self.assertRaises(blood_croniter.InvalidEpochError):
                    blood_croniter.prev("* * * * *", bad_epoch, lib=fake)  # type: ignore[arg-type]

    def test_rc_bounds_and_non_digit_output_raise_error(self) -> None:
        for mode in ("zero_rc", "big_rc", "non_digit"):
            with self.subTest(mode=mode):
                fake = _FakeLib(mode=mode)
                with self.assertRaises(blood_croniter.BloodCroniterError) as ctx:
                    blood_croniter.next("* * * * *", 1700000000, lib=fake)  # type: ignore[arg-type]
                self.assertNotIsInstance(ctx.exception, ValueError)

    def test_trap_code_raises(self) -> None:
        trapped = _FakeLib(trap=7)
        with self.assertRaises(blood_croniter.BloodCroniterError) as ctx:
            blood_croniter.is_valid("* * * * *", lib=trapped)  # type: ignore[arg-type]
        self.assertIn("trap code 7", str(ctx.exception))

    def test_type_validation(self) -> None:
        fake = _FakeLib()
        with self.assertRaises(TypeError):
            blood_croniter.is_valid(123, lib=fake)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            blood_croniter.next("* * * * *", True, lib=fake)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            blood_croniter.next("* * * * *", 1700000000.5, lib=fake)  # type: ignore[arg-type]

    def test_reference_cron_epoch_expectations(self) -> None:
        # 2023-11-14T22:13:20Z -> 1700000000
        base = dt.datetime.fromtimestamp(1700000000, tz=dt.timezone.utc)
        self.assertEqual((base.year, base.month, base.day, base.hour, base.minute), (2023, 11, 14, 22, 13))
        # Next "*/5 * * * *" is 22:15:00Z -> 1700000100
        expected_next = int(dt.datetime(2023, 11, 14, 22, 15, tzinfo=dt.timezone.utc).timestamp())
        self.assertEqual(expected_next, 1700000100)
        # Prev "0 * * * *" is 22:00:00Z -> 1699999200
        expected_prev = int(dt.datetime(2023, 11, 14, 22, 0, tzinfo=dt.timezone.utc).timestamp())
        self.assertEqual(expected_prev, 1699999200)

    def test_dom_dow_or_semantics_reference(self) -> None:
        # Expression "0 0 15 * 1": 15th of month OR Monday (dow=1 in cron, 0=Sunday).
        # 2023-11-13 is Monday (matches DOW only)
        # 2023-11-14 is Tuesday (matches neither)
        # 2023-11-15 is Wednesday (matches DOM only)
        self.assertTrue(_vixie_day_matches("15", "1", day=13, cron_dow=1))
        self.assertFalse(_vixie_day_matches("15", "1", day=14, cron_dow=2))
        self.assertTrue(_vixie_day_matches("15", "1", day=15, cron_dow=3))


@unittest.skipUnless(
    os.environ.get("BLOOD_CRONITER_LIB"),
    "BLOOD_CRONITER_LIB not set; skipping live native C-ABI integration test",
)
class TestLiveNativeAbi(unittest.TestCase):
    def test_live_round_trip(self) -> None:
        lib = blood_croniter.load_library()
        self.assertTrue(blood_croniter.is_valid("*/5 * * * *", lib=lib))
        self.assertFalse(blood_croniter.is_valid("61 * * * *", lib=lib))
        self.assertEqual(blood_croniter.next("*/5 * * * *", 1700000000, lib=lib), 1700000100)
        self.assertEqual(blood_croniter.prev("0 * * * *", 1700000000, lib=lib), 1699999200)
        # DOM+DOW OR semantics: from 2023-11-12T00:00:00Z, "0 0 15 * 1" hits Monday 2023-11-13T00:00:00Z
        start = int(dt.datetime(2023, 11, 12, 0, 0, tzinfo=dt.timezone.utc).timestamp())
        expected_mon = int(dt.datetime(2023, 11, 13, 0, 0, tzinfo=dt.timezone.utc).timestamp())
        self.assertEqual(blood_croniter.next("0 0 15 * 1", start, lib=lib), expected_mon)

        # Edge cases: empty/invalid/step-0, leap day, no-match, epoch 0
        self.assertFalse(blood_croniter.is_valid("", lib=lib))
        self.assertFalse(blood_croniter.is_valid("*/0 * * * *", lib=lib))
        self.assertFalse(blood_croniter.is_valid("* * * * 7", lib=lib))
        leap_base = int(dt.datetime(2024, 2, 28, 23, 59, tzinfo=dt.timezone.utc).timestamp())
        leap_exp = int(dt.datetime(2024, 2, 29, 0, 0, tzinfo=dt.timezone.utc).timestamp())
        self.assertEqual(blood_croniter.next("0 0 29 2 *", leap_base, lib=lib), leap_exp)
        with self.assertRaises(blood_croniter.NoMatchError):
            blood_croniter.next("0 0 31 2 *", 1700000000, lib=lib)
        with self.assertRaises(blood_croniter.NoMatchError):
            blood_croniter.prev("* * * * *", 0, lib=lib)
        with self.assertRaises(blood_croniter.InvalidCronError):
            blood_croniter.next("bad", 1700000000, lib=lib)


if __name__ == "__main__":
    unittest.main()
