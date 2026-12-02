#!/usr/bin/env python3
"""Per-engine time controls (time-odds matches) in the fastchess command."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

SPRT = Path(__file__).resolve().parents[1] / "sprt"
_loader = importlib.machinery.SourceFileLoader("sprt_tool", str(SPRT))
_spec = importlib.util.spec_from_loader("sprt_tool", _loader)
sprt = importlib.util.module_from_spec(_spec)
_loader.exec_module(sprt)


def command(*extra: str) -> list[str]:
    argv = ["sprt", "--candidate", "/bin/cand", "--reference", "/bin/ref", "--book", "b.epd",
            "--fastchess", "/bin/sh", "--no-ntfy", *extra]
    with mock.patch.object(sys, "argv", argv):
        args = sprt.parse_args()
    return sprt.build_command(args, Path("out.pgn")), args


def engine_block(cmd: list[str], name: str) -> list[str]:
    start = cmd.index(f"name={name}")
    end = next((i for i in range(start, len(cmd)) if cmd[i].startswith("-")), len(cmd))
    return cmd[start:end]


class TimeOddsTests(unittest.TestCase):
    def test_equal_clocks_use_each(self) -> None:
        cmd, _args = command("--tc", "10+0.1")
        self.assertEqual(cmd[cmd.index("-each") + 1], "tc=10+0.1")
        self.assertFalse(any(item.startswith("tc=") for item in engine_block(cmd, "candidate")))

    def test_each_engine_gets_its_own_clock(self) -> None:
        cmd, args = command("--tc", "10+0.1", "--candidate-tc", "60+0.6")
        self.assertIn("tc=60+0.6", engine_block(cmd, "candidate"))
        # The reference keeps --tc.
        self.assertIn("tc=10+0.1", engine_block(cmd, "reference"))
        self.assertNotIn("-each", cmd)
        self.assertEqual(sprt.limit_label(args), "tc=60+0.6 vs tc=10+0.1")

    def test_time_odds_are_part_of_the_resume_identity(self) -> None:
        _cmd, odds = command("--candidate-tc", "60+0.6")
        _cmd, even = command()
        self.assertEqual(sprt.resume_params(odds)["candidate_tc"], "60+0.6")
        self.assertNotIn("candidate_tc", sprt.resume_params(even))

    def test_time_odds_and_fixed_limits_do_not_mix(self) -> None:
        with self.assertRaises(SystemExit):
            command("--candidate-tc", "60+0.6", "--nodes", "25000")


if __name__ == "__main__":
    unittest.main()
