"""The toggle runner must pass the two arguments OS_Eval.c requires."""

import importlib.util
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "course" / "course" / "run_toggle.py"


def load():
    spec = importlib.util.spec_from_file_location("run_toggle", str(MODULE))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RunToggleArgvTest(unittest.TestCase):
    def test_argv_matches_the_reduced_runner(self):
        toggle = load()
        self.assertEqual(
            toggle.benchmark_argv("/tmp/sweep_bench", "4.4.0-210-generic"),
            ["/tmp/sweep_bench", "0", "4.4.0-210-generic"],
        )

    def test_repo_root_finds_this_checkout(self):
        toggle = load()
        self.assertEqual(os.path.normcase(toggle.repo_root()), os.path.normcase(str(ROOT)))

    def test_kbest_parser_drops_the_trailing_comma(self):
        toggle = load()
        sample = ROOT / "results" / "toggles" / "cgroup-on" / "run1" / "output.4.4.0-210-generic.csv"
        parsed = toggle.parse_kbest(str(sample))
        self.assertGreater(len(parsed), 30)
        self.assertGreater(parsed["getpid"], 0)


if __name__ == "__main__":
    unittest.main()
