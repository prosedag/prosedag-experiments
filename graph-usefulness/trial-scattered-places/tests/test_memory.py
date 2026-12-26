"""Run: python3 -m unittest discover -s graph-usefulness/trial-scattered-places/tests. The section numbers are invented."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import memory as M  # noqa: E402

KEY = {f"99.{n}" for n in range(1, 11)}


def named(*numbers, how="infer"):
    return [{"section": n, "how": how} for n in numbers]


class Memory(unittest.TestCase):
    def test_the_number_of_a_section(self):
        for text in ("99.1", "§ 99.1(a)(2)", "14 CFR 99.1", "Sec. 99.1"):
            self.assertEqual(M.number(text), "99.1")

    def test_99_1_is_not_99_10(self):
        self.assertEqual(M.count(named("99.10"), {"99.1"})["right"], 0)

    def test_a_section_counts_once(self):
        c = M.count(named("99.1(a)", "99.1(b)", "99.50") + named("99.1", how="remember"), KEY)
        self.assertEqual((c["right"], c["right_remembered"], c["others"]), (1, 1, 1))

    def test_six_of_ten_stop_the_main_sessions(self):
        self.assertTrue(M.count(named(*(f"99.{n}" for n in range(1, 6))), KEY)["main_sessions"])
        self.assertFalse(M.count(named(*(f"99.{n}" for n in range(1, 7))), KEY)["main_sessions"])


if __name__ == "__main__":
    unittest.main()
