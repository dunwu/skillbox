"""Unit tests for the Mode ④ training ledger and stage-report aggregation."""

import tempfile
import unittest
from pathlib import Path

import training_ledger

HEADER = ("| Round | Date | Level | Method | Result | Sub-skill | "
          "Real application | Note |")


class LedgerTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.plan = self.dir / "plan.md"
        self.plan.write_text("# Training plan\n", encoding="utf-8")
        self.ledger = self.dir / "progress.md"

    def log(self, **overrides):
        fields = dict(round=1, date="2026-12-01", level=1, method="-",
                      result="right", sub_skill="locate",
                      real_application="no", note="ok")
        fields.update(overrides)
        training_ledger.log(self.ledger, **fields)


class InitTests(LedgerTestCase):
    def test_init_writes_identity_line_and_header(self):
        training_ledger.init(self.plan, self.ledger)
        text = self.ledger.read_text(encoding="utf-8")
        self.assertEqual(text.splitlines()[0],
                         f"# Training ledger — plan: {self.plan}")
        self.assertIn(HEADER, text)

    def test_init_refuses_to_overwrite_an_existing_ledger(self):
        training_ledger.init(self.plan, self.ledger)
        with self.assertRaises(FileExistsError):
            training_ledger.init(self.plan, self.ledger)


class LogTests(LedgerTestCase):
    def setUp(self):
        super().setUp()
        training_ledger.init(self.plan, self.ledger)

    def test_log_appends_one_row(self):
        self.log()
        text = self.ledger.read_text(encoding="utf-8")
        self.assertIn("| 1 | 2026-12-01 | L1 | - | right | locate | no | ok |", text)

    def test_log_rejects_unknown_result(self):
        with self.assertRaises(ValueError):
            self.log(result="maybe")

    def test_log_rejects_unknown_sub_skill(self):
        with self.assertRaises(ValueError):
            self.log(sub_skill="vibes")

    def test_log_rejects_out_of_range_level(self):
        with self.assertRaises(ValueError):
            self.log(level=6)

    def test_log_rejects_non_iso_date(self):
        with self.assertRaises(ValueError):
            self.log(date="12/01/2026")

    def test_log_rejects_duplicate_round_and_sub_skill(self):
        self.log(round=2, sub_skill="locate")
        with self.assertRaises(ValueError):
            self.log(round=2, sub_skill="locate")

    def test_log_allows_same_round_with_a_different_sub_skill(self):
        self.log(round=2, sub_skill="locate")
        self.log(round=2, sub_skill="select")
        self.assertEqual(training_ledger.analyse(self.ledger)["rounds"], 1)

    def test_log_rejects_pipe_inside_a_field(self):
        with self.assertRaises(ValueError):
            self.log(note="locate | select")


class AnalyseTests(LedgerTestCase):
    def setUp(self):
        super().setUp()
        training_ledger.init(self.plan, self.ledger)

    def test_accuracy_weights_partial_as_half(self):
        self.log(round=1, result="right")
        self.log(round=2, result="right")
        self.log(round=3, result="partial")
        self.log(round=4, result="wrong")
        stats = training_ledger.analyse(self.ledger)["sub_skills"]["locate"]
        self.assertEqual(stats["attempts"], 4)
        self.assertAlmostEqual(stats["accuracy"], 0.625)

    def test_small_sample_is_flagged(self):
        self.log(round=1, result="right")
        report = training_ledger.analyse(self.ledger)
        self.assertTrue(report["insufficient_sample"])
        self.assertEqual(report["sample_threshold"], training_ledger.MIN_SAMPLE)

    def test_reaching_the_sample_threshold_clears_the_flag(self):
        for number in range(1, 6):
            self.log(round=number, result="right")
        report = training_ledger.analyse(self.ledger)
        self.assertFalse(report["insufficient_sample"])

    def test_levels_count_distinct_rounds_not_rows(self):
        self.log(round=1, level=2, sub_skill="locate")
        self.log(round=1, level=2, sub_skill="select")
        self.log(round=1, level=2, sub_skill="land")
        levels = training_ledger.analyse(self.ledger)["levels"]
        self.assertEqual(levels["L2"]["rounds"], 1)

    def test_level_pass_needs_every_required_sub_skill_right(self):
        self.log(round=1, level=2, sub_skill="locate", result="right")
        self.log(round=1, level=2, sub_skill="select", result="right")
        self.log(round=1, level=2, sub_skill="land", result="partial")
        level = training_ledger.analyse(self.ledger)["levels"]["L2"]
        self.assertFalse(level["required_skills_right"])
        self.assertEqual(level["missing"], ["land"])
        self.log(round=2, level=2, sub_skill="land", result="right")
        level = training_ledger.analyse(self.ledger)["levels"]["L2"]
        self.assertTrue(level["required_skills_right"])

    def test_real_applications_are_counted(self):
        self.log(round=1, real_application="yes")
        self.log(round=2, real_application="no")
        self.assertEqual(training_ledger.analyse(self.ledger)["real_applications"], 1)


class RenderTests(LedgerTestCase):
    def setUp(self):
        super().setUp()
        training_ledger.init(self.plan, self.ledger)

    def test_render_states_the_sample_size(self):
        self.log(round=1, result="right")
        text = training_ledger.render(training_ledger.analyse(self.ledger))
        self.assertIn("insufficient sample", text)
        self.assertIn("5", text)

    def test_render_carries_the_recheck_card_skeleton(self):
        self.log(round=1, result="right")
        text = training_ledger.render(training_ledger.analyse(self.ledger))
        for field in ("Recheck metric", "Baseline", "Recheck window",
                      "Adjustment rule"):
            self.assertIn(field, text)

    def test_render_refuses_to_declare_mastery(self):
        for number in range(1, 6):
            self.log(round=number, result="right", level=5, sub_skill="chain")
        text = training_ledger.render(training_ledger.analyse(self.ledger))
        self.assertIn("does not evaluate the exit rule", text)
        self.assertNotIn("mastered", text.lower())


if __name__ == "__main__":
    unittest.main()
