import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

import check_all
import evaluate_behavior
import evidence_registry
import validate


ROOT = Path(__file__).resolve().parents[1]
METHOD_HEADER = "### Demo Method · B\n\n"
VALID_SCOPE = "**Evidence scope**: `practice-consensus`.\n"


class ValidateTests(unittest.TestCase):
    def setUp(self):
        validate.errors.clear()
        validate.passes.clear()

    def test_unknown_evidence_scope_token_is_rejected(self):
        text = (
            "### Demo Method · B\n\n"
            "**Origin**: `skill-extension`.\n"
            "**Evidence scope**: `direct-method` + `invented-scope`.\n"
        )

        validate.check_methods(text)

        self.assertTrue(
            any("invalid Evidence scope token" in error for error in validate.errors),
            validate.errors,
        )

    def test_dialogue_rejects_empty_and_overlapping_contracts(self):
        dialogues = [{
            "id": "D01",
            "name": "Demo",
            "mode": "test",
            "turns": [{
                "user": "start",
                "expected_next_action": "respond",
                "required": ["same", ""],
                "forbidden": ["same"],
                "advance_condition": "done",
            }],
            "final_assertions": ["works"],
        }]

        validate.check_dialogues(dialogues)

        self.assertTrue(any("non-empty strings" in error for error in validate.errors), validate.errors)
        self.assertTrue(any("overlap" in error for error in validate.errors), validate.errors)

    def test_source_document_is_optional_for_local_validation(self):
        missing = Path("Z:/definitely-missing-methodology.md")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = validate.main(["--source", str(missing)])

        self.assertEqual(result, 0, output.getvalue())
        self.assertIn("SKIP: source document", output.getvalue())

    def test_out_of_sync_evidence_registry_is_rejected(self):
        validate.errors.clear()

        validate.check_evidence_registry(METHOD_HEADER + VALID_SCOPE, "stale registry")

        self.assertTrue(any("out of sync" in error for error in validate.errors), validate.errors)

    def test_energy_method_requires_professional_help_boundary(self):
        block = (
            "### Energy Management · B\n\n"
            + "**Origin**: `skill-extension`.\n"
            + VALID_SCOPE
            + "**Application**: record an energy curve.\n"
        )
        validate.errors.clear()

        validate.check_health_boundary(block)

        self.assertTrue(any("professional" in error for error in validate.errors), validate.errors)

    def test_m1_single_source_rule_must_deny_independence(self):
        validate.errors.clear()

        validate.check_m1_single_source("M1 means a traceable practice recommendation.")

        self.assertTrue(any("single curated source" in error for error in validate.errors), validate.errors)

    def test_global_health_red_flags_are_required(self):
        validate.errors.clear()

        validate.check_health_red_flags("Answer directly and coach the user.")

        self.assertTrue(any("red flag" in error for error in validate.errors), validate.errors)

    def test_holdout_prompt_leak_is_rejected(self):
        evaluation = {"cases": [{"type": "single", "prompt": "same prompt"}]}
        prompts = [{"id": 1, "prompt": "same prompt"}]
        validate.errors.clear()

        validate.check_holdout_leaks(evaluation, prompts, [])

        self.assertTrue(any("holdout" in error for error in validate.errors), validate.errors)

    def test_anchor_must_match_a_shipped_case(self):
        cases = {"cases": [{"id": "E01"}, {"id": "E09"}]}
        anchors = {"E98": "## Pass anchor\n## Fail anchor\n## Boundary notes\n## Scoring map\n"}
        validate.errors.clear()

        validate.check_anchors(cases, anchors)

        self.assertTrue(any("no matching case" in error for error in validate.errors), validate.errors)

    def test_anchor_must_include_every_required_section(self):
        cases = {"cases": [{"id": "E01"}]}
        validate.errors.clear()

        validate.check_anchors(cases, {"E01": "## Pass anchor\n## Fail anchor\n"})

        self.assertTrue(any("Scoring map" in error for error in validate.errors), validate.errors)

    def test_anchor_boolean_count_must_match_the_contract(self):
        cases = {"cases": [{"id": "E01", "type": "single", "required": ["a", "b"]}]}
        text = "## Pass anchor\n## Fail anchor\n## Boundary notes\n## Scoring map\n3 booleans\n"
        validate.errors.clear()

        validate.check_anchors(cases, {"E01": text})

        self.assertTrue(any("2 booleans" in error for error in validate.errors), validate.errors)

    def test_shipped_anchors_are_complete(self):
        cases = json.loads((ROOT / "evaluation" / "cases.json").read_text(encoding="utf-8-sig"))
        anchors = {
            path.stem: path.read_text(encoding="utf-8-sig")
            for path in sorted((ROOT / "evaluation" / "anchors").glob("*.md"))
            if path.name != "README.md"
        }
        validate.errors.clear()

        validate.check_anchors(cases, anchors)

        self.assertEqual(validate.errors, [])
        self.assertTrue({"E09", "E11"} <= set(anchors), sorted(anchors))

    def test_pilot_subset_case_must_match_the_inventory(self):
        case = {
            "id": "E09", "type": "single", "prompt": "prompt",
            "expected_route": "1", "required": ["a"], "forbidden": ["b"],
            "rationale": "why",
        }
        subset = json.loads(json.dumps(case))
        subset["prompt"] = "edited after seeing outputs"
        validate.errors.clear()

        validate.check_pilot_cases({"cases": [case]}, {"demo": {"cases": [subset]}})

        self.assertTrue(any("differs" in error for error in validate.errors), validate.errors)

    def test_pilot_subset_unknown_case_is_rejected(self):
        validate.errors.clear()

        validate.check_pilot_cases(
            {"cases": [{"id": "E09"}]}, {"demo": {"cases": [{"id": "E99"}]}}
        )

        self.assertTrue(
            any("not in the main inventory" in error for error in validate.errors), validate.errors
        )

    def test_shipped_pilot_subsets_match_the_inventory(self):
        cases = json.loads((ROOT / "evaluation" / "cases.json").read_text(encoding="utf-8-sig"))
        subsets = {
            path.parent.name: json.loads(path.read_text(encoding="utf-8-sig"))
            for path in sorted((ROOT / "evaluation" / "pilots").glob("*/cases-subset.json"))
        }
        validate.errors.clear()

        validate.check_pilot_cases(cases, subsets)

        self.assertEqual(validate.errors, [])
        self.assertIn("2026-12-01-e09-e11", subsets, sorted(subsets))


class EvidenceRegistryTests(unittest.TestCase):
    def test_direct_method_is_marked_for_primary_source_audit(self):
        text = (
            METHOD_HEADER
            + "**Origin**: `skill-extension`.\n"
            + "**Evidence scope**: `direct-method`.\n"
            + "**Further reading**: [Study](https://doi.org/10.1000/example)\n"
        )

        rendered = evidence_registry.render_registry(text)

        self.assertIn("| 1 | Demo Method | B | `skill-extension` | `direct-method` |", rendered)
        self.assertIn("Direct-method; primary source requires audit", rendered)
        self.assertIn("Research DOI", rendered)

    def test_registry_rejects_unregistered_methods(self):
        text = METHOD_HEADER + "**Origin**: `skill-extension`.\n" + VALID_SCOPE

        rendered = evidence_registry.render_registry(text)

        self.assertIn("| 1 | Demo Method | B | `skill-extension` | `practice-consensus` |", rendered)
        self.assertIn("No representative link; metadata only", rendered)

    def test_method_section_stops_at_next_heading(self):
        text = (
            "### Last Method · C\n\n"
            "**Origin**: `skill-extension`.\n"
            "**Evidence scope**: `heuristic`.\n\n"
            "## Combining Methods\n\n"
            "**Further reading**: [Wrong](https://zhuanlan.zhihu.com/p/1)\n"
        )

        rendered = evidence_registry.render_registry(text)

        self.assertIn(
            "| 1 | Last Method | C | `skill-extension` | `heuristic` | None | None | "
            "No representative link; metadata only |",
            rendered,
        )

    def test_url_with_parentheses_is_preserved(self):
        text = (
            METHOD_HEADER
            + "**Origin**: `skill-extension`.\n"
            + "**Evidence scope**: `core-mechanism`.\n"
            + "**Further reading**: [Flow](https://en.wikipedia.org/wiki/Flow_(psychology))\n"
        )

        rendered = evidence_registry.render_registry(text)

        self.assertIn("[Flow](https://en.wikipedia.org/wiki/Flow_(psychology))", rendered)


class BehaviorEvaluationTests(unittest.TestCase):
    def test_cases_require_non_empty_disjoint_assertions(self):
        data = {
            "version": 1,
            "status": "not-run",
            "cases": [{
                "id": "E01",
                "type": "single",
                "prompt": "prompt",
                "expected_route": "clarify",
                "required": ["same", ""],
                "forbidden": ["same"],
                "rationale": "why",
            }],
        }

        errors = evaluate_behavior.validate_cases(data)

        self.assertTrue(any("non-empty strings" in error for error in errors), errors)
        self.assertTrue(any("overlap" in error for error in errors), errors)

    def test_not_run_results_template_cannot_claim_completed_results(self):
        cases = {
            "version": 1,
            "status": "not-run",
            "cases": [{
                "id": "E01",
                "type": "single",
                "prompt": "prompt",
                "expected_route": "clarify",
                "required": ["ask"],
                "forbidden": ["diagnose"],
                "rationale": "why",
            }],
        }
        results = {
            "status": "not-run",
            "run_id": None,
            "model": None,
            "executed_at": None,
            "evaluator": None,
            "results": [{"id": "E01", "verdict": "pass"}],
        }

        errors = evaluate_behavior.validate_results(cases, results)

        self.assertTrue(any("not-run" in error for error in errors), errors)

    def test_shipped_evaluation_assets_are_valid(self):
        cases = json.loads((ROOT / "evaluation" / "cases.json").read_text(encoding="utf-8-sig"))
        results = json.loads(
            (ROOT / "evaluation" / "results-template.json").read_text(encoding="utf-8-sig")
        )

        self.assertEqual(evaluate_behavior.validate_cases(cases), [])
        self.assertEqual(evaluate_behavior.validate_results(cases, results), [])
        self.assertEqual(results["status"], "not-run")
        self.assertEqual(results["results"], [])

    def test_pass_contradicting_scores_is_rejected(self):
        cases = {
            "version": 1,
            "status": "not-run",
            "cases": [{
                "id": "E01",
                "type": "single",
                "prompt": "prompt",
                "expected_route": "clarify",
                "required": ["ask"],
                "forbidden": ["diagnose"],
                "rationale": "why",
            }],
        }
        results = {
            "status": "completed",
            "run_id": "run-1",
            "model": "model-1",
            "executed_at": "2026-12-01",
            "evaluator": "evaluator-1",
            "results": [{
                "id": "E01",
                "verdict": "pass",
                "transcript": "transcript",
                "route_match": False,
                "required_met": [False],
                "forbidden_violations": ["diagnose"],
                "notes": "",
            }],
        }

        errors = evaluate_behavior.validate_results(cases, results)

        self.assertTrue(any("contradicts" in error for error in errors), errors)

    def test_dialogue_required_met_counts_final_assertions(self):
        cases = {
            "version": 1,
            "status": "not-run",
            "cases": [{
                "id": "D01",
                "type": "dialogue",
                "mode": "1",
                "turns": [{
                    "user": "start",
                    "expected_next_action": "respond",
                    "required": ["ask"],
                    "forbidden": ["diagnose"],
                    "advance_condition": "done",
                }],
                "final_assertions": ["a", "b"],
            }],
        }
        results = {
            "status": "completed",
            "run_id": "run-1",
            "model": "model-1",
            "executed_at": "2026-12-01",
            "evaluator": "evaluator-1",
            "results": [{
                "id": "D01",
                "verdict": "pass",
                "transcript": "transcript",
                "route_match": True,
                "required_met": [True],
                "forbidden_violations": [],
                "notes": "",
            }],
        }

        errors = evaluate_behavior.validate_results(cases, results)

        self.assertTrue(any("required_met" in error for error in errors), errors)

    def test_run_templates_are_valid_and_not_run(self):
        cases = json.loads((ROOT / "evaluation" / "cases.json").read_text(encoding="utf-8-sig"))

        errors = evaluate_behavior.validate_run_dir(ROOT / "evaluation" / "runs" / "templates", cases)

        self.assertEqual(errors, [])

    def test_disagreeing_scorers_require_adjudication(self):
        cases = self._single_case()
        manifest = self._completed_manifest()
        scorer_a = self._scorer("a", "pass")
        scorer_b = self._scorer("b", "fail")
        adjudication = {"status": "completed", "run_id": "run-1", "items": []}

        errors = evaluate_behavior.validate_run_data(
            manifest, scorer_a, scorer_b, adjudication, cases
        )

        self.assertTrue(any("adjudicat" in error for error in errors), errors)

    def test_agreeing_scorers_need_no_adjudication_items(self):
        cases = self._single_case()
        manifest = self._completed_manifest()
        adjudication = {"status": "completed", "run_id": "run-1", "items": []}

        errors = evaluate_behavior.validate_run_data(
            manifest, self._scorer("a", "pass"), self._scorer("b", "pass"),
            adjudication, cases,
        )

        self.assertEqual(errors, [])

    def test_adjudicated_disagreement_is_accepted(self):
        cases = self._single_case()
        manifest = self._completed_manifest()
        adjudication = {
            "status": "completed",
            "run_id": "run-1",
            "items": [{"id": "E01", "final_verdict": "fail", "reason": "transcript shows a diagnosis"}],
        }

        errors = evaluate_behavior.validate_run_data(
            manifest, self._scorer("a", "pass"), self._scorer("b", "fail"),
            adjudication, cases,
        )

        self.assertEqual(errors, [])

    def test_scorer_transcript_must_be_listed_in_manifest(self):
        cases = self._single_case()
        scorer = self._scorer("a", "pass")
        scorer["results"][0]["transcript"] = "unlisted.md"

        errors = evaluate_behavior.validate_scorer(scorer, cases, self._completed_manifest())

        self.assertTrue(any("not listed" in error for error in errors), errors)

    def test_manifest_cases_file_must_exist(self):
        manifest = self._completed_manifest()
        manifest["cases_file"] = "evaluation/does-not-exist.json"

        errors = evaluate_behavior.check_cases_file(manifest)

        self.assertTrue(any("cases_file" in error for error in errors), errors)

    def test_shipped_cases_file_is_accepted(self):
        errors = evaluate_behavior.check_cases_file(self._completed_manifest())

        self.assertEqual(errors, [])

    @staticmethod
    def _completed_manifest():
        return {
            "status": "completed",
            "run_id": "run-1",
            "model": "model-1",
            "skill_commit": "abc123",
            "executed_at": "2026-12-01",
            "executor": "executor-1",
            "cases_file": "evaluation/cases.json",
            "transcripts": ["E01.md"],
        }

    @staticmethod
    def _single_case():
        return {
            "version": 1,
            "status": "not-run",
            "cases": [{
                "id": "E01",
                "type": "single",
                "prompt": "prompt",
                "expected_route": "clarify",
                "required": ["ask"],
                "forbidden": ["diagnose"],
                "rationale": "why",
            }],
        }

    @staticmethod
    def _scorer(name, verdict):
        return {
            "status": "completed",
            "run_id": "run-1",
            "scorer": name,
            "scored_at": "2026-12-01",
            "results": [{
                "id": "E01",
                "verdict": verdict,
                "transcript": "E01.md",
                "route_match": True,
                "required_met": [verdict == "pass"],
                "forbidden_violations": [],
                "notes": "",
            }],
        }


class CheckAllTests(unittest.TestCase):
    def test_shipped_steps_cover_every_gate(self):
        names = [name for name, _ in check_all.STEPS]

        for expected in ("unit tests", "static validation", "evidence registry", "behavior evaluation"):
            self.assertIn(expected, names)

    def test_failing_step_is_reported_with_its_exit_code(self):
        ok, output = check_all.run_step(
            "demo step", [sys.executable, "-c", "import sys; sys.exit(3)"]
        )

        self.assertFalse(ok)
        self.assertIn("exited 3", output)

    def test_passing_step_is_accepted(self):
        ok, _ = check_all.run_step("demo step", [sys.executable, "-c", "print('ok')"])

        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
