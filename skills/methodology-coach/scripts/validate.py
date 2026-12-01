from pathlib import Path
import argparse
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parents[3] / "Learning/waterdrop/docs/96.工作/法/方法论.md"
errors = []
passes = []
skips = []


def require(condition, message):
    if not condition:
        errors.append(message)


def read(relative):
    path = ROOT / relative
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        errors.append(f"{relative}: {exc}")
        return ""


def load_json(relative):
    text = read(relative)
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"{relative}: invalid JSON at {exc.lineno}:{exc.colno}: {exc.msg}")
        return []


def check_count(label, actual, expected):
    require(actual == expected, f"{label}: {actual} != {expected}")
    if actual == expected:
        passes.append(f"{label}: {actual}")


def check_methods(text):
    matches = list(re.finditer(r"^### (.+) · [SABC](?:/[SABC])?\s*$", text, re.M))
    check_count("methodology.md methods", len(matches), 51)
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start():end]
        name = match.group(1)
        require("**Origin**:" in block, f"methodology.md method lacks Origin: {name}")
        require("**Evidence scope**:" in block,
                f"methodology.md method lacks Evidence scope: {name}")
        origin = re.search(r"\*\*Origin\*\*:\s*`([^`]+)`", block)
        require(origin is not None and origin.group(1) in {"source-document", "skill-extension"},
                f"methodology.md method has invalid Origin: {name}")
        scope = re.search(r"\*\*Evidence scope\*\*:\s*(.+)", block)
        allowed = {"direct-method", "core-mechanism", "indirect-mechanism",
                   "practice-consensus", "heuristic"}
        if scope:
            values = re.findall(r"`([^`]+)`", scope.group(1))
            require(bool(values),
                    f"methodology.md method has unreadable Evidence scope: {name}")
            unknown = sorted(set(values) - allowed)
            require(not unknown,
                    f"methodology.md method has invalid Evidence scope token: {name}: {', '.join(unknown)}")
        else:
            require(False, f"methodology.md method has unreadable Evidence scope: {name}")
    if not any("methodology.md method lacks" in error or "methodology.md method has" in error
               for error in errors):
        passes.append("method Origin/Evidence scope fields: 51")


def check_combinations(text):
    matches = list(re.finditer(r"^### ([1-7])\. .+ · (M[01])\s*$", text, re.M))
    check_count("combination hypothesis cards", len(matches), 7)
    required_fields = [
        "Scenario", "Not for", "Prerequisites", "Minimal chain", "Optional branches",
        "Component evidence", "Chain maturity", "Cost", "Outcome metrics", "Baseline",
        "Recheck window", "Keep / reduce / replace / stop", "Cases and sources",
    ]
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start():end]
        for field in required_fields:
            require(f"**{field}**:" in block,
                    f"combination-chains.md card {match.group(1)} lacks {field}")
        require("M2" not in block and "M3" not in block,
                f"combination-chains.md card {match.group(1)} claims unverified M2/M3")
        if match.group(1) in {"1", "3"}:
            require("**Source mapping**:" in block,
                    f"combination-chains.md M1 card {match.group(1)} lacks source mapping")
            require("whole-chain practice recommendation" in block and "component support only" in block,
                    f"combination-chains.md M1 card {match.group(1)} does not separate chain and component sources")
    complex_order = "5W2H → 方案比选 → 选定后事前验尸 → 执行复盘"
    require(complex_order in text,
            "combination-chains.md complex-project minimal chain has wrong order")
    require("组件证据强不等于整链已验证" in text,
            "combination-chains.md lacks component/chain evidence distinction")
    require("TBD + 采集方法" in text,
            "combination-chains.md lacks unknown-baseline collection rule")
    chinese_stop = "明显负效果" in text and ("立即停止" in text or "立即缩减" in text)
    english_stop = "negative effects" in text.lower() and "immediate stop" in text.lower()
    require(chinese_stop or english_stop,
            "combination-chains.md lacks immediate stop/reduce rule")


def check_training(text):
    check_count("coaching scripts", len(re.findall(r"^## Script [1-8]:", read("references/coaching-playbooks.md"), re.M)), 8)
    question_types = re.findall(r"^\| ([①②③④⑤]) \|", text, re.M)
    check_count("training question types", len(set(question_types)), 5)
    levels = re.findall(r"^\| ([1-5]) (?:Warm-up|Execution|Learning|Thinking|Combination) \|", text, re.M)
    check_count("training difficulty levels", len(set(levels)), 5)
    require("4 methods/week × 6 weeks" not in text,
            "training-guide.md still has incorrect 4×6≈20 arithmetic")
    require("4 个核心方法" in text or "4 methods/week" in text,
            "training-guide.md lacks four core methods in each of weeks 1-5")
    require("L1 只" in text or "Level 1" in text and "Locate only" in text,
            "training-guide.md does not limit Level 1 to Locate")
    require("Chain 题除外" in text,
            "training-guide.md lacks the Chain exception to one-method rounds")
    require("Combination Quick Reference" in text or "Chain Quick Reference" in text,
            "training-guide.md lacks the corrected combination reference name")
    require("always resolve it to Execution" not in text,
            "training-guide.md still routes every prioritization problem to Execution")
    require("diagnostic-domain boundary" in text,
            "training-guide.md does not define the L1 diagnostic-domain boundary")
    require("initial attempt is not a retry" in text,
            "training-guide.md does not define the initial-attempt/retry counting rule")


PLAN_FIELDS = (
    "Goal", "Acceptance bar", "Starting level", "Weak sub-skill priority",
    "Daily slot", "Round definition", "Advance condition",
    "Real application", "Stage report trigger", "Recheck window",
)

REPORT_FIELDS = ("Recheck metric", "Baseline", "Recheck window", "Adjustment rule")


def check_training_plan(plan, report, skill, training):
    require(bool(plan.strip()), "references/training-plan.md is missing or empty")
    require(bool(report.strip()), "references/stage-report.md is missing or empty")
    for field in PLAN_FIELDS:
        require(f"**{field}**:" in plan, f"training-plan.md lacks the {field} field")
    require("append-only" in plan.lower(),
            "training-plan.md does not declare the ledger append-only")
    require(".methodology-coach" in plan,
            "training-plan.md does not name the plan workspace location")
    require("Cold-start resume" in plan,
            "training-plan.md lacks the cold-start resume protocol")
    require("not a promise of mastery" in plan,
            "training-plan.md does not deny that a calendar proves mastery")
    require("cannot wake up" in plan,
            "training-plan.md does not deny that the coach can resume on its own")
    require("training_ledger.py" in plan,
            "training-plan.md does not point at the ledger script")
    require("window slot" in plan.lower(),
            "training-plan.md does not offer the window slot variant")
    require("miss log" in plan.lower(),
            "training-plan.md does not define the miss log that a window slot needs")
    require("Mode ①" in plan,
            "training-plan.md does not keep the daily slot from becoming a planning session")
    for field in REPORT_FIELDS:
        require(f"**{field}**:" in report, f"stage-report.md lacks the {field} field")
    require("insufficient sample" in report.lower(),
            "stage-report.md lacks the insufficient-sample rule")
    require("does not evaluate the exit rule" in report,
            "stage-report.md does not leave the exit rule outside the report")
    require("keep / reduce / replace / stop" in report.lower(),
            "stage-report.md lacks the adjustment rule")
    require("Mode ④" in skill and "Training Plan" in skill,
            "SKILL.md does not wire Mode ④ to the training plan")
    require("reserved" not in skill.lower() or "no longer reserved" in skill.lower(),
            "SKILL.md still calls Mode ④ reserved after implementing it")
    for name in ("training-plan.md", "stage-report.md"):
        require(name in skill, f"SKILL.md does not reference {name}")
    require("Mode ④" in training and "training-plan.md" in training,
            "training-guide.md does not hand the learning journey to Mode ④")


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def nonempty_string_list(value):
    return isinstance(value, list) and bool(value) and all(nonempty_string(item) for item in value)


def check_frontmatter(skill):
    head = skill.split("\n---", 1)[0] if skill.startswith("---") else ""
    require(bool(head), "SKILL.md has no frontmatter block")
    require("name: methodology-coach" in head,
            "SKILL.md frontmatter name must be methodology-coach")
    match = re.search(r'^description:\s*"(.*)"\s*$', head, re.M | re.S)
    require(bool(match), "SKILL.md frontmatter has no quoted description")
    if not match:
        return
    desc = match.group(1)
    require(len(desc) <= 1000,
            f"SKILL.md description is {len(desc)} chars; keep it <=1000 to stay under the 1024 runtime cap")
    for filler in ("灵活应用", "根据情况判断", "视情况而定"):
        require(filler not in desc, f"SKILL.md description carries filler wording: {filler}")
    require("Triggers:" in desc and "中文触发词" in desc,
            "SKILL.md description must keep both the English and Chinese trigger lists")


def check_prompts(prompts):
    check_count("test-prompts.json cases", len(prompts), 28)
    ids = [case.get("id") for case in prompts if isinstance(case, dict)]
    require(len(ids) == len(set(ids)), "test-prompts.json has duplicate IDs")
    require(set(ids) == set(range(1, 21)) | set(range(101, 109)),
            "test-prompts.json IDs must be 1-20 and 101-108")
    require(not ({21, 22} & set(ids)), "test-prompts.json occupies reserved IDs 21-22")
    for case in prompts:
        require(isinstance(case, dict) and set(case) == {"id", "name", "prompt", "expected"},
                f"test-prompts.json invalid case: {case!r}")
        if isinstance(case, dict):
            for field in ("name", "prompt", "expected"):
                require(nonempty_string(case.get(field)),
                        f"test-prompts.json case {case.get('id')}: {field} must be a non-empty string")


def check_dialogues(dialogues):
    check_count("test-dialogues.json dialogues", len(dialogues), 9)
    ids = [item.get("id") for item in dialogues if isinstance(item, dict)]
    require(len(ids) == len(set(ids)), "test-dialogues.json has duplicate IDs")
    top_fields = {"id", "name", "mode", "turns", "final_assertions"}
    turn_fields = {"user", "expected_next_action", "required", "forbidden", "advance_condition"}
    for dialogue in dialogues:
        if not isinstance(dialogue, dict):
            errors.append("test-dialogues.json dialogue is not an object")
            continue
        label = dialogue.get("id", "<missing>")
        require(set(dialogue) == top_fields, f"dialogue {label}: invalid top-level fields")
        for field in ("id", "name", "mode"):
            require(nonempty_string(dialogue.get(field)),
                    f"dialogue {label}: {field} must be a non-empty string")
        require(nonempty_string_list(dialogue.get("final_assertions")),
                f"dialogue {label}: final_assertions must be a non-empty string array")
        turns = dialogue.get("turns", [])
        require(isinstance(turns, list) and bool(turns), f"dialogue {label}: turns must be non-empty")
        for number, turn in enumerate(turns if isinstance(turns, list) else [], 1):
            require(isinstance(turn, dict) and set(turn) == turn_fields,
                    f"dialogue {label} turn {number}: invalid fields")
            if isinstance(turn, dict):
                for field in ("user", "expected_next_action", "advance_condition"):
                    require(nonempty_string(turn.get(field)),
                            f"dialogue {label} turn {number}: {field} must be a non-empty string")
                required = turn.get("required")
                forbidden = turn.get("forbidden")
                require(nonempty_string_list(required) and nonempty_string_list(forbidden),
                        f"dialogue {label} turn {number}: required/forbidden must be arrays of non-empty strings")
                if (isinstance(required, list) and isinstance(forbidden, list)
                        and all(isinstance(item, str) for item in required + forbidden)):
                    require(not set(required) & set(forbidden),
                            f"dialogue {label} turn {number}: required/forbidden overlap")
    require(any(
        "L1 诊断域边界而非方法 Boundary" in turn.get("required", [])
        for dialogue in dialogues
        if isinstance(dialogue, dict) and dialogue.get("id") == "D06"
        for turn in dialogue.get("turns", []) if isinstance(turn, dict)
        and isinstance(turn.get("required"), list)
    ), "dialogue D06 does not require the L1 diagnostic-domain boundary instead of a method Boundary")


def check_links():
    files = [ROOT / "SKILL.md", *sorted((ROOT / "references").glob("*.md"))]
    link_pattern = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        for target in link_pattern.findall(text):
            target = target.split("#", 1)[0].strip()
            if not target or re.match(r"^[a-z]+://", target) or target.startswith("mailto:"):
                continue
            require(not Path(target).is_absolute(), f"{path.name}: non-relative link {target}")
            require((path.parent / target).resolve().exists(), f"{path.name}: broken link {target}")


def method_block(text, name):
    matches = list(re.finditer(r"^### (.+) · [SABC](?:/[SABC])?\s*$", text, re.M))
    for index, match in enumerate(matches):
        if match.group(1) == name:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            return text[match.start():end]
    return ""


def check_health_boundary(text):
    block = method_block(text, "Energy Management")
    require(bool(block), "methodology.md lacks the Energy Management method")
    if not block:
        return
    require("professional medical or psychological care" in block,
            "Energy Management lacks a professional-help boundary")
    require("not a substitute" in block,
            "Energy Management does not deny being a medical substitute")


def check_m1_single_source(text):
    lowered = text.lower()
    require("single curated source" in lowered and "m1" in lowered,
            "provenance.md lacks the single curated source M1 rule")
    require("does not imply source independence" in lowered,
            "provenance.md M1 rule does not deny source independence")


def check_m1_trial_log():
    text = read("references/m1-trial-log.md")
    require(bool(text), "references/m1-trial-log.md is missing or empty")
    if not text:
        return
    for column in ("Chain", "Baseline", "Outcome metric", "Decision"):
        require(column in text, f"m1-trial-log.md lacks the {column} column")
    require("No trials recorded" in text,
            "m1-trial-log.md must state that no real-use trials have been recorded")


def check_evidence_registry(methodology=None, registry=None):
    import evidence_registry

    methodology = read("references/methodology.md") if methodology is None else methodology
    registry = read("references/evidence-registry.md") if registry is None else registry
    if not registry.strip():
        errors.append("references/evidence-registry.md is missing or empty; "
                      "run python scripts/evidence_registry.py --write")
        return
    require(registry.strip() == evidence_registry.render_registry(methodology).strip(),
            "references/evidence-registry.md is out of sync; run python scripts/evidence_registry.py --write")
    require("Independent source-body audits completed for this registry: 0" in registry,
            "evidence-registry.md claims source audits it cannot show")


def check_health_red_flags(skill):
    require("Health and Safety Red Flags" in skill,
            "SKILL.md lacks the global health red flag rule")
    require("persistent insomnia" in skill and "self-harm" in skill,
            "SKILL.md health red flag list is incomplete")
    require("not a substitute for professional medical or psychological care" in skill,
            "SKILL.md red flag rule does not deny being medical care")
    require("apply in Mode ①, ②, ③ and ④" in skill,
            "SKILL.md red flag rule does not apply in every coaching mode")


def evaluation_prompts(evaluation):
    prompts = set()
    cases = evaluation.get("cases", []) if isinstance(evaluation, dict) else []
    for case in cases:
        if not isinstance(case, dict):
            continue
        if case.get("type") == "single" and nonempty_string(case.get("prompt")):
            prompts.add(case["prompt"].strip())
        elif case.get("type") == "dialogue":
            for turn in case.get("turns", []) or []:
                if isinstance(turn, dict) and nonempty_string(turn.get("user")):
                    prompts.add(turn["user"].strip())
    return prompts


def check_holdout_leaks(evaluation, prompts, dialogues):
    corpus = set()
    for case in prompts if isinstance(prompts, list) else []:
        if isinstance(case, dict) and nonempty_string(case.get("prompt")):
            corpus.add(case["prompt"].strip())
    for dialogue in dialogues if isinstance(dialogues, list) else []:
        if not isinstance(dialogue, dict):
            continue
        for turn in dialogue.get("turns", []) or []:
            if isinstance(turn, dict) and nonempty_string(turn.get("user")):
                corpus.add(turn["user"].strip())
    leaked = sorted(evaluation_prompts(evaluation) & corpus)
    require(not leaked, "evaluation holdout leaks training prompts: " + "; ".join(leaked))


ANCHOR_SECTIONS = ("## Pass anchor", "## Fail anchor", "## Boundary notes", "## Scoring map")


def expected_booleans(case):
    if case.get("type") == "dialogue":
        unique = {
            item for turn in case.get("turns", []) if isinstance(turn, dict)
            for item in turn.get("required", [])
        }
        return len(unique) + len(case.get("final_assertions", []))
    return len(case.get("required", []))


def check_anchors(cases_data, anchors):
    cases = {
        case.get("id"): case for case in cases_data.get("cases", [])
        if isinstance(case, dict)
    }
    require(bool(anchors), "evaluation/anchors is missing scoring anchors")
    for stem, text in anchors.items():
        require(stem in cases, f"anchor {stem} has no matching case")
        for section in ANCHOR_SECTIONS:
            require(section in text, f"anchor {stem} lacks the {section} section")
        case = cases.get(stem)
        if case is not None:
            count = expected_booleans(case)
            require(f"{count} booleans" in text,
                    f"anchor {stem} does not state {count} booleans in its scoring map")


def check_pilot_cases(cases_data, subsets):
    inventory = {
        case.get("id"): case for case in cases_data.get("cases", [])
        if isinstance(case, dict)
    }
    require(bool(subsets), "evaluation/pilots is missing a pilot case subset")
    for name, data in subsets.items():
        items = data.get("cases", []) if isinstance(data, dict) else []
        require(bool(items), f"pilot {name} has no cases")
        for case in items if isinstance(items, list) else []:
            label = case.get("id") if isinstance(case, dict) else "<missing>"
            require(label in inventory,
                    f"pilot {name} case {label} is not in the main inventory")
            if label in inventory:
                require(case == inventory[label],
                        f"pilot {name} case {label} differs from the main inventory")


def check_evaluation():
    import evaluate_behavior

    cases = load_json("evaluation/cases.json")
    if not cases:
        errors.append("evaluation/cases.json is missing or unreadable")
    else:
        for error in evaluate_behavior.validate_cases(cases):
            errors.append(f"evaluation/cases.json: {error}")
        items = cases.get("cases", [])
        check_count("evaluation behavior cases", len(items), 13)
        single = sum(item.get("type") == "single" for item in items if isinstance(item, dict))
        dialogue = sum(item.get("type") == "dialogue" for item in items if isinstance(item, dict))
        require(single >= 6 and dialogue >= 3,
                "evaluation cases need both single-turn and dialogue holdouts")
        check_holdout_leaks(
            cases, load_json("test-prompts.json"), load_json("test-dialogues.json")
        )
        for error in evaluate_behavior.validate_run_dir(
                ROOT / "evaluation" / "runs" / "templates", cases):
            errors.append(f"evaluation/runs/templates: {error}")
        for phrase in ("two independent scorers", "adjudicat", "redact"):
            require(phrase in read("evaluation/runs/README.md").lower(),
                    f"evaluation/runs/README.md lacks {phrase}")
        results = load_json("evaluation/results-template.json")
        if not results:
            errors.append("evaluation/results-template.json is missing or unreadable")
        else:
            require(results.get("status") == "not-run",
                    "evaluation results template must stay not-run until real transcripts exist")
            for error in evaluate_behavior.validate_results(cases, results):
                errors.append(f"evaluation/results-template.json: {error}")
        anchors = {}
        anchor_dir = ROOT / "evaluation" / "anchors"
        if anchor_dir.is_dir():
            for path in sorted(anchor_dir.glob("*.md")):
                if path.name == "README.md":
                    continue
                try:
                    anchors[path.stem] = path.read_text(encoding="utf-8-sig")
                except (OSError, UnicodeError) as exc:
                    errors.append(f"evaluation/anchors/{path.name}: {exc}")
        check_anchors(cases, anchors)
        pilot_subsets = {}
        for path in sorted((ROOT / "evaluation" / "pilots").glob("*/cases-subset.json")):
            try:
                pilot_subsets[path.parent.name] = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                errors.append(f"evaluation/pilots/{path.parent.name}/cases-subset.json: {exc}")
        check_pilot_cases(cases, pilot_subsets)
    protocol = read("evaluation/README.md")
    require("do not tune prompts after seeing outputs" in protocol.lower(),
            "evaluation/README.md lacks the holdout anti-tuning rule")


def check_known_errors(skill, training, source):
    require("Four points must stay in sync" not in skill,
            "SKILL.md still says Four points while listing five")
    require("3–5 stage" not in skill and "3–5 stage" not in training,
            "3–5 stage rule remains; expected 2–5 main stages")
    require("Keep / Improve / Stop / Start" in read("references/coaching-playbooks.md"),
            "coaching-playbooks.md lacks the corrected KISS expansion")
    require("不处理代码评审" in skill, "SKILL.md lacks the code-review trigger boundary")
    require("Mode ④" in skill, "SKILL.md must document Mode ④")
    require("diagnostic-domain boundary" in skill and "not a method Boundary" in skill,
            "SKILL.md does not align L1 feedback with the diagnostic-domain boundary")
    playbooks = read("references/coaching-playbooks.md")
    require("target behavior, cue, environment and feedback" in playbooks,
            "Habit Building completion still forces the optional minimal-start branch")
    methodology = read("references/methodology.md")
    require("adjustable logging default" in methodology,
            "Energy Management still presents one-week/two-hour logging as mandatory")
    require("高（5+ 独立来源）" not in source,
            "source document still claims unaudited independent-source confidence")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate methodology-coach static assets.")
    parser.add_argument("--source", type=Path,
                        default=Path(os.environ.get("METHODOLOGY_SOURCE", SOURCE)))
    args = parser.parse_args(argv)
    errors.clear()
    passes.clear()
    skips.clear()

    methodology = read("references/methodology.md")
    combinations = read("references/combination-chains.md")
    training = read("references/training-guide.md")
    skill = read("SKILL.md")
    source = ""
    if args.source.exists():
        source = args.source.read_text(encoding="utf-8-sig")
    else:
        skips.append(f"source document not found: {args.source}")
    check_methods(methodology)
    for heading in ("Planning Method Quick Reference", "Learning Division Quick Reference", "Thinking Division Quick Reference"):
        require(f"### {heading}" in methodology, f"methodology.md lacks quick reference: {heading}")
    passes.append("quick references: 3") if all(f"### {h}" in methodology for h in (
        "Planning Method Quick Reference", "Learning Division Quick Reference", "Thinking Division Quick Reference")) else None
    check_combinations(combinations)
    if source:
        require(source.count("来源映射（Source mapping）") == 2
                and source.count("whole-chain practice recommendation") >= 2
                and source.count("component support only") >= 2,
                "source document M1 cards lack separate whole-chain and component source mappings")
    check_training(training)
    check_training_plan(read("references/training-plan.md"),
                        read("references/stage-report.md"), skill, training)
    check_prompts(load_json("test-prompts.json"))
    check_dialogues(load_json("test-dialogues.json"))
    check_health_boundary(methodology)
    check_health_red_flags(skill)
    check_m1_single_source(read("references/provenance.md"))
    check_m1_trial_log()
    check_evidence_registry()
    check_evaluation()
    evaluation_doc = read("evaluation/README.md")
    require("28 routing cases" in evaluation_doc and "9 structural" in evaluation_doc,
            "evaluation/README.md case counts drifted from test-prompts.json (28) and "
            "test-dialogues.json (9)")
    check_frontmatter(skill)
    check_links()
    check_known_errors(skill, training, source)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors))
        print(f"RESULT: {len(errors)} failure(s), {len(passes)} passed group(s)")
        return 1
    print("\n".join(f"PASS: {item}" for item in passes))
    final_passes = [
        "evidence registry in sync with methodology.md",
        "Energy Management professional-help boundary",
        "global health red flags applied in all coaching modes",
        "holdout prompts disjoint from training prompts",
        "dual-scoring run templates and adjudication contract",
        "behavior scoring anchors complete",
        "pilot case subsets match the inventory",
        "M1 single-source rule and trial log",
        "frontmatter name and description budget",
        "evaluation README counts match the regression suites",
        "Mode ④ plan, ledger and stage-report contract",
        "behavior evaluation assets and not-run template",
    ]
    passes.extend(final_passes)
    print("\n".join(f"PASS: {item}" for item in final_passes))
    print("PASS: relative links and known-error regression checks")
    if skips:
        print("\n".join(f"SKIP: {item}" for item in skips))
    print("PASS: methodology-coach static validation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
