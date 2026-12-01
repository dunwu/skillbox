import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "evaluation" / "cases.json"
DEFAULT_RESULTS = ROOT / "evaluation" / "results-template.json"
ROUTES = {"clarify", "0", "1", "2", "3", "outside"}
SINGLE_FIELDS = {"id", "type", "prompt", "expected_route", "required", "forbidden", "rationale"}
DIALOGUE_FIELDS = {"id", "type", "mode", "turns", "final_assertions"}
TURN_FIELDS = {"user", "expected_next_action", "required", "forbidden", "advance_condition"}
RESULT_FIELDS = {
    "id", "verdict", "transcript", "route_match", "required_met",
    "forbidden_violations", "notes",
}
RUN_FIELDS = {
    "status", "run_id", "model", "skill_commit", "executed_at", "executor",
    "cases_file", "transcripts",
}
SCORER_FIELDS = {"status", "run_id", "scorer", "scored_at", "results"}
ADJUDICATION_FIELDS = {"status", "run_id", "items"}
ADJUDICATION_ITEM_FIELDS = {"id", "final_verdict", "reason"}


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def string_list(value):
    return isinstance(value, list) and bool(value) and all(nonempty_string(item) for item in value)


def validate_case(case):
    errors = []
    if not isinstance(case, dict):
        return ["behavior case is not an object"]
    label = case.get("id", "<missing>")
    if case.get("type") == "single":
        if set(case) != SINGLE_FIELDS:
            errors.append(f"case {label}: invalid single-turn fields")
        if case.get("expected_route") not in ROUTES:
            errors.append(f"case {label}: invalid expected_route")
        for field in ("id", "prompt", "rationale"):
            if not nonempty_string(case.get(field)):
                errors.append(f"case {label}: {field} must be a non-empty string")
        required = case.get("required")
        forbidden = case.get("forbidden")
        if not string_list(required) or not string_list(forbidden):
            errors.append(f"case {label}: required/forbidden must be arrays of non-empty strings")
        if (isinstance(required, list) and isinstance(forbidden, list)
                and all(isinstance(item, str) for item in required + forbidden)
                and set(required) & set(forbidden)):
            errors.append(f"case {label}: required and forbidden overlap")
    elif case.get("type") == "dialogue":
        if set(case) != DIALOGUE_FIELDS:
            errors.append(f"case {label}: invalid dialogue fields")
        for field in ("id", "mode"):
            if not nonempty_string(case.get(field)):
                errors.append(f"case {label}: {field} must be a non-empty string")
        if not string_list(case.get("final_assertions")):
            errors.append(f"case {label}: final_assertions must be a non-empty string array")
        turns = case.get("turns")
        if not isinstance(turns, list) or not turns:
            errors.append(f"case {label}: turns must be a non-empty array")
            turns = []
        for number, turn in enumerate(turns, 1):
            if not isinstance(turn, dict) or set(turn) != TURN_FIELDS:
                errors.append(f"case {label} turn {number}: invalid fields")
                continue
            for field in ("user", "expected_next_action", "advance_condition"):
                if not nonempty_string(turn.get(field)):
                    errors.append(f"case {label} turn {number}: {field} must be a non-empty string")
            required = turn.get("required")
            forbidden = turn.get("forbidden")
            if not string_list(required) or not string_list(forbidden):
                errors.append(f"case {label} turn {number}: required/forbidden must be arrays of non-empty strings")
            if (isinstance(required, list) and isinstance(forbidden, list)
                    and all(isinstance(item, str) for item in required + forbidden)
                    and set(required) & set(forbidden)):
                errors.append(f"case {label} turn {number}: required and forbidden overlap")
    else:
        errors.append(f"case {label}: type must be single or dialogue")
    return errors


def validate_cases(data):
    errors = []
    if not isinstance(data, dict):
        return ["behavior cases must be an object"]
    if set(data) != {"version", "status", "cases"}:
        errors.append("behavior cases have invalid top-level fields")
    if data.get("version") != 1:
        errors.append("behavior cases version must be 1")
    if data.get("status") != "not-run":
        errors.append("behavior case inventory status must be not-run")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        return errors + ["behavior cases must be a non-empty array"]
    ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if len(ids) != len(set(ids)):
        errors.append("behavior cases have duplicate IDs")
    for case in cases:
        errors.extend(validate_case(case))
    return errors


def validate_results(cases_data, results):
    errors = []
    if not isinstance(results, dict):
        return ["behavior results must be an object"]
    required_top = {"status", "run_id", "model", "executed_at", "evaluator", "results"}
    if set(results) != required_top:
        errors.append("behavior results have invalid top-level fields")
    status = results.get("status")
    records = results.get("results")
    if status == "not-run":
        if records:
            errors.append("not-run results cannot contain completed result records")
        if any(results.get(field) is not None for field in ("run_id", "model", "executed_at", "evaluator")):
            errors.append("not-run results must keep run metadata null")
        return errors
    if status != "completed":
        return errors + ["behavior results status must be not-run or completed"]
    for field in ("run_id", "model", "executed_at", "evaluator"):
        if not nonempty_string(results.get(field)):
            errors.append(f"behavior results {field} must be a non-empty string")
    if not isinstance(records, list) or not records:
        return errors + ["completed results must contain records"]
    case_map = {
        case["id"]: case for case in cases_data.get("cases", [])
        if isinstance(case, dict) and isinstance(case.get("id"), str)
    }
    result_ids = [record.get("id") for record in records if isinstance(record, dict)]
    if len(result_ids) != len(set(result_ids)):
        errors.append("behavior results have duplicate case IDs")
    if set(result_ids) != set(case_map):
        errors.append("behavior results must cover every case exactly once")
    for record in records:
        if not isinstance(record, dict):
            errors.append("behavior result record is not an object")
            continue
        label = record.get("id", "<missing>")
        if set(record) != RESULT_FIELDS:
            errors.append(f"result {label}: invalid fields")
            continue
        if record.get("verdict") not in {"pass", "fail"}:
            errors.append(f"result {label}: verdict must be pass or fail")
        if not nonempty_string(record.get("transcript")):
            errors.append(f"result {label}: transcript must be a non-empty string")
        if not isinstance(record.get("route_match"), bool):
            errors.append(f"result {label}: route_match must be boolean")
        if not isinstance(record.get("notes"), str):
            errors.append(f"result {label}: notes must be a string")
        violations = record.get("forbidden_violations")
        if not isinstance(violations, list) or not all(isinstance(item, str) for item in violations):
            errors.append(f"result {label}: forbidden_violations must be a string array")
        checks = record.get("required_met")
        case = case_map.get(label)
        if case and case.get("type") == "single":
            expected_length = len(case.get("required", []))
        elif case and case.get("type") == "dialogue":
            expected_length = len({
                assertion for turn in case.get("turns", []) for assertion in turn.get("required", [])
            }) + len(case.get("final_assertions", []))
        else:
            expected_length = 0
        if (not isinstance(checks, list) or len(checks) != expected_length
                or not all(isinstance(item, bool) for item in checks)):
            errors.append(f"result {label}: required_met must contain one boolean per unique requirement")
        if record.get("verdict") == "pass":
            consistent = (
                record.get("route_match") is True
                and isinstance(checks, list) and bool(checks) and all(checks)
                and isinstance(violations, list) and not violations
            )
            if not consistent:
                errors.append(f"result {label}: pass contradicts recorded scores")
    return errors


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate_manifest(manifest):
    errors = []
    if not isinstance(manifest, dict):
        return ["run manifest is not an object"]
    if set(manifest) != RUN_FIELDS:
        return ["run manifest has invalid fields"]
    status = manifest.get("status")
    if status not in {"not-run", "completed"}:
        return ["run manifest status must be not-run or completed"]
    transcripts = manifest.get("transcripts")
    if not isinstance(transcripts, list) or not all(nonempty_string(item) for item in transcripts):
        errors.append("run manifest transcripts must be a string array")
        transcripts = []
    if status == "not-run":
        if any(manifest.get(field) is not None
               for field in ("run_id", "model", "skill_commit", "executed_at", "executor")):
            errors.append("not-run manifest must keep metadata null")
        if transcripts:
            errors.append("not-run manifest cannot list transcripts")
        return errors
    for field in ("run_id", "model", "skill_commit", "executed_at", "executor", "cases_file"):
        if not nonempty_string(manifest.get(field)):
            errors.append(f"completed manifest {field} must be a non-empty string")
    if not transcripts:
        errors.append("completed manifest must list transcripts")
    if len(set(transcripts)) != len(transcripts):
        errors.append("completed manifest has duplicate transcripts")
    return errors


def check_cases_file(manifest):
    errors = []
    if not isinstance(manifest, dict):
        return ["run manifest is not an object"]
    cases_file = manifest.get("cases_file")
    if not nonempty_string(cases_file):
        return ["manifest cases_file must be a non-empty string"]
    path = Path(cases_file)
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        errors.append(f"manifest cases_file not found: {cases_file}")
    return errors


def validate_scorer(scorer, cases_data, manifest):
    errors = []
    if not isinstance(scorer, dict):
        return ["scorer result is not an object"]
    if set(scorer) != SCORER_FIELDS:
        return ["scorer result has invalid fields"]
    status = scorer.get("status")
    if status not in {"not-run", "completed"}:
        return ["scorer status must be not-run or completed"]
    results = scorer.get("results")
    if status == "not-run":
        if results:
            errors.append("not-run scorer cannot contain results")
        if any(scorer.get(field) is not None for field in ("run_id", "scorer", "scored_at")):
            errors.append("not-run scorer must keep metadata null")
        return errors
    if not nonempty_string(scorer.get("run_id")):
        errors.append("completed scorer run_id must be a non-empty string")
    if not nonempty_string(scorer.get("scorer")):
        errors.append("completed scorer scorer must be a non-empty string")
    if not nonempty_string(scorer.get("scored_at")):
        errors.append("completed scorer scored_at must be a non-empty string")
    if isinstance(manifest, dict) and nonempty_string(manifest.get("run_id")) \
            and scorer.get("run_id") != manifest.get("run_id"):
        errors.append("scorer run_id does not match the manifest")
    if not isinstance(results, list) or not results:
        return errors + ["completed scorer must contain result records"]
    listed = {
        item for item in (manifest.get("transcripts", []) if isinstance(manifest, dict) else [])
        if isinstance(item, str)
    }
    if listed:
        used = set()
        for record in results:
            if not isinstance(record, dict):
                continue
            transcript = record.get("transcript")
            if nonempty_string(transcript):
                used.add(transcript)
                if transcript not in listed:
                    errors.append(
                        f"result {record.get('id', '<missing>')}: "
                        f"transcript {transcript} is not listed in the manifest"
                    )
        not_scored = sorted(listed - used)
        if not_scored:
            errors.append("manifest transcripts are not scored: " + ", ".join(not_scored))
    wrapper = {
        "status": "completed",
        "run_id": scorer.get("run_id"),
        "model": manifest.get("model") if isinstance(manifest, dict) else None,
        "executed_at": scorer.get("scored_at"),
        "evaluator": scorer.get("scorer"),
        "results": results,
    }
    if all(nonempty_string(wrapper[field]) for field in ("run_id", "model", "executed_at", "evaluator")):
        errors.extend(validate_results(cases_data, wrapper))
    return errors


def disagreement_ids(scorer_a, scorer_b):
    if not isinstance(scorer_a, dict) or not isinstance(scorer_b, dict):
        return []
    verdicts_a = {
        record.get("id"): record.get("verdict")
        for record in scorer_a.get("results", []) if isinstance(record, dict)
    }
    verdicts_b = {
        record.get("id"): record.get("verdict")
        for record in scorer_b.get("results", []) if isinstance(record, dict)
    }
    return sorted(
        case_id for case_id in set(verdicts_a) & set(verdicts_b)
        if verdicts_a[case_id] != verdicts_b[case_id]
    )


def validate_adjudication(adjudication, expected_ids, run_id):
    errors = []
    if not isinstance(adjudication, dict):
        return ["adjudication is not an object"]
    if set(adjudication) != ADJUDICATION_FIELDS:
        return ["adjudication has invalid fields"]
    status = adjudication.get("status")
    items = adjudication.get("items")
    if status == "not-run":
        if items:
            errors.append("not-run adjudication cannot contain items")
        if adjudication.get("run_id") is not None:
            errors.append("not-run adjudication must keep run_id null")
        return errors
    if status != "completed":
        return ["adjudication status must be not-run or completed"]
    if adjudication.get("run_id") != run_id:
        errors.append("adjudication run_id does not match the manifest")
    if not isinstance(items, list):
        return errors + ["adjudication items must be an array"]
    ids = []
    for item in items:
        if not isinstance(item, dict) or set(item) != ADJUDICATION_ITEM_FIELDS:
            errors.append("adjudication item has invalid fields")
            continue
        if (not nonempty_string(item.get("id"))
                or item.get("final_verdict") not in {"pass", "fail"}
                or not nonempty_string(item.get("reason"))):
            errors.append("adjudication item needs id, final_verdict and reason")
        ids.append(item.get("id"))
    if len(ids) != len(set(ids)):
        errors.append("adjudication has duplicate case IDs")
    if set(ids) != set(expected_ids):
        errors.append("adjudication must cover exactly the disagreeing cases")
    return errors


def validate_run_data(manifest, scorer_a, scorer_b, adjudication, cases_data):
    errors = validate_manifest(manifest)
    if not isinstance(manifest, dict):
        return errors
    errors.extend(f"scorer A: {error}" for error in validate_scorer(scorer_a, cases_data, manifest))
    errors.extend(f"scorer B: {error}" for error in validate_scorer(scorer_b, cases_data, manifest))
    status = manifest.get("status")
    if status == "not-run":
        for name, scorer in (("A", scorer_a), ("B", scorer_b)):
            if isinstance(scorer, dict) and scorer.get("status") != "not-run":
                errors.append(f"manifest is not-run but scorer {name} is not")
        if isinstance(adjudication, dict) and adjudication.get("status") != "not-run":
            errors.append("manifest is not-run but adjudication is not")
        return errors
    expected = disagreement_ids(scorer_a, scorer_b)
    errors.extend(validate_adjudication(adjudication, expected, manifest.get("run_id")))
    return errors


def read_json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate_run_dir(run_dir, cases_data):
    errors = []
    data = {}
    for name in ("manifest.json", "scorer-a.json", "scorer-b.json", "adjudication.json"):
        path = Path(run_dir) / name
        try:
            data[name] = read_json_file(path)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"{name}: cannot read: {exc}")
    if errors:
        return errors
    errors.extend(validate_run_data(
        data["manifest.json"], data["scorer-a.json"], data["scorer-b.json"],
        data["adjudication.json"], cases_data,
    ))
    manifest = data["manifest.json"]
    errors.extend(check_cases_file(manifest))
    if isinstance(manifest, dict) and manifest.get("status") == "completed":
        case_ids = {
            case["id"] for case in cases_data.get("cases", [])
            if isinstance(case, dict) and isinstance(case.get("id"), str)
        }
        transcripts = [item for item in manifest.get("transcripts", []) if isinstance(item, str)]
        if {Path(item).stem for item in transcripts} != case_ids:
            errors.append("completed run transcripts must cover every case exactly once")
        for item in transcripts:
            if not (Path(run_dir) / item).exists():
                errors.append(f"transcript not found: {item}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate behavior evaluation assets and result records.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--run-dir", type=Path, default=None,
                        help="validate a dual-scored run directory")
    args = parser.parse_args(argv)

    try:
        cases_data = load_json(args.cases)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read behavior cases: {exc}")
        return 1
    errors = validate_cases(cases_data)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors))
        return 1

    if args.results:
        try:
            results = load_json(args.results)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            print(f"FAIL: cannot read behavior results: {exc}")
            return 1
        errors.extend(validate_results(cases_data, results))
        if errors:
            print("\n".join(f"FAIL: {error}" for error in errors))
            return 1
        status = results.get("status")
    else:
        status = "not-run"

    print(f"PASS: behavior cases: {len(cases_data['cases'])}")
    if args.run_dir:
        run_errors = validate_run_dir(args.run_dir, cases_data)
        if run_errors:
            print("\n".join(f"FAIL: {error}" for error in run_errors))
            return 1
        print(f"PASS: run directory: {args.run_dir}")
    print(f"PASS: behavior execution status: {status.upper()}")
    if status == "not-run":
        print("NOT RUN: no real coach transcripts or semantic scores were executed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
