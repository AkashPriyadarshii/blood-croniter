"""Offline unit tests for the blood-croniter Python wrapper and reference expectations."""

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

    def __init__(self, trap: int = 0) -> None:
        self._trap = trap

    def blood_last_trap_code(self) -> int:
        return self._trap

    def cron_is_valid(self, expr: bytes, length: int) -> int:
        text = expr[:length].decode("ascii")
        return 1 if len(text.split()) == 5 else 0

    def cron_next(self, expr: bytes, length: int, base_epoch: int, out, out_len: int) -> int:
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


class TestPythonApi(unittest.TestCase):
    def test_missing_library_raises_clear_hint(self) -> None:
        with mock.patch.dict(os.environ, {"BLOOD_CRONITER_LIB": ""}, clear=False):
            with mock.patch.object(blood_croniter, "_CACHED_LIB", None):
                with self.assertRaises(blood_croniter.LibraryNotFoundError) as ctx:
                    blood_croniter.load_library("/nonexistent/libcroniter.so")
        self.assertIn("blood build croniter", str(ctx.exception))

    def test_is_valid_with_mock_lib(self) -> None:
        fake = _FakeLib()
        self.assertTrue(blood_croniter.is_valid("*/5 * * * *", lib=fake))  # type: ignore[arg-type]
        self.assertFalse(blood_croniter.is_valid("invalid", lib=fake))  # type: ignore[arg-type]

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


if __name__ == "__main__":
    unittest.main()
