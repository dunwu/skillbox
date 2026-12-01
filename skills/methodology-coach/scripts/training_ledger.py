"""Append-only training ledger and stage-report aggregation for Mode ④.

Mode ④ needs progress records that survive a session gap, so the record lives
in a file rather than in conversation. The ledger is append-only: one row per
scored part, never rewritten. The stage report is computed from those rows, so
no percentage in a report can be invented by prose.
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

COLUMNS = ("Round", "Date", "Level", "Method", "Result", "Sub-skill",
           "Real application", "Note")
HEADER = "| " + " | ".join(COLUMNS) + " |"
SEPARATOR = "| " + " | ".join("---" for _ in COLUMNS) + " |"

RESULTS = ("right", "partial", "wrong")
SUB_SKILLS = ("locate", "select", "land", "boundary", "chain")
WEIGHTS = {"right": 1.0, "partial": 0.5, "wrong": 0.0}

# Per training-guide.md §8: what a level's pass condition requires.
LEVEL_SKILLS = {
    "L1": ("locate",),
    "L2": ("locate", "select", "land"),
    "L3": ("locate", "select", "land", "boundary"),
    "L4": ("locate", "select", "land", "boundary"),
    "L5": ("chain",),
}

MIN_SAMPLE = 5
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def configure_utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def init(plan_path, ledger_path):
    """Create a ledger whose first line names its plan. Never overwrite one."""
    ledger = Path(ledger_path)
    if ledger.exists():
        raise FileExistsError(
            f"ledger already exists: {ledger} — the ledger is append-only; "
            "start a new plan instead of resetting this one"
        )
    ledger.parent.mkdir(parents=True, exist_ok=True)
    identity = f"# Training ledger — plan: {Path(plan_path)}"
    ledger.write_text(f"{identity}\n\n{HEADER}\n{SEPARATOR}\n", encoding="utf-8")


def _require_clean(label, value):
    if "|" in str(value):
        raise ValueError(
            f"{label} contains a pipe ('|'), which breaks the markdown table: {value!r}"
        )


def _validate(round_number, date, level, method, result, sub_skill,
              real_application, note):
    if not isinstance(round_number, int) or round_number < 1:
        raise ValueError(f"round must be a positive integer, got {round_number!r}")
    if not DATE_PATTERN.match(str(date)):
        raise ValueError(f"date must be YYYY-MM-DD, got {date!r}")
    try:
        datetime.date.fromisoformat(str(date))
    except ValueError as exc:
        raise ValueError(f"date is not a real calendar date: {date!r}") from exc
    if not isinstance(level, int) or level not in range(1, 6):
        raise ValueError(f"level must be 1-5, got {level!r}")
    if result not in RESULTS:
        raise ValueError(f"result must be one of {RESULTS}, got {result!r}")
    if sub_skill not in SUB_SKILLS:
        raise ValueError(f"sub_skill must be one of {SUB_SKILLS}, got {sub_skill!r}")
    if real_application not in ("yes", "no"):
        raise ValueError(
            f"real_application must be 'yes' or 'no', got {real_application!r}"
        )
    for label, value in (("method", method), ("note", note)):
        _require_clean(label, value)


def rows(ledger_path):
    """Return the scored parts recorded in the ledger, oldest first."""
    ledger = Path(ledger_path)
    if not ledger.exists():
        raise FileNotFoundError(f"ledger not found: {ledger}")
    parsed = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) != len(COLUMNS) or cells[0] in ("Round", "---"):
            continue
        parsed.append({
            "round": int(cells[0]),
            "date": cells[1],
            "level": cells[2],
            "method": cells[3],
            "result": cells[4],
            "sub_skill": cells[5],
            "real_application": cells[6],
            "note": cells[7],
        })
    return parsed


def log(ledger_path, round, date, level, method, result, sub_skill,
        real_application, note):
    """Append one scored part. One round may carry several sub-skills."""
    _validate(round, date, level, method, result, sub_skill, real_application, note)
    ledger = Path(ledger_path)
    existing = rows(ledger)
    if any(row["round"] == round and row["sub_skill"] == sub_skill
           for row in existing):
        raise ValueError(
            f"round {round} already records sub-skill {sub_skill!r}; "
            "a scored part is recorded once"
        )
    line = (f"| {round} | {date} | L{level} | {method} | {result} | "
            f"{sub_skill} | {real_application} | {note} |\n")
    with ledger.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line)


def analyse(ledger_path):
    """Aggregate the ledger. Refuses to report a percentage from a tiny sample."""
    recorded = rows(ledger_path)

    sub_skills = {}
    for sub_skill in SUB_SKILLS:
        hits = [row for row in recorded if row["sub_skill"] == sub_skill]
        if not hits:
            continue
        counts = {result: sum(row["result"] == result for row in hits)
                  for result in RESULTS}
        sub_skills[sub_skill] = {
            "attempts": len(hits),
            "right": counts["right"],
            "partial": counts["partial"],
            "wrong": counts["wrong"],
            "accuracy": sum(WEIGHTS[row["result"]] for row in hits) / len(hits),
        }

    levels = {}
    for level, required in LEVEL_SKILLS.items():
        hits = [row for row in recorded if row["level"] == level]
        if not hits:
            continue
        missing = [sub_skill for sub_skill in required
                   if not any(row["sub_skill"] == sub_skill
                              and row["result"] == "right" for row in hits)]
        levels[level] = {
            "rounds": len({row["round"] for row in hits}),
            "required_skills_right": not missing,
            "missing": missing,
        }

    return {
        "rounds": len({row["round"] for row in recorded}),
        "sub_skills": sub_skills,
        "levels": levels,
        "real_applications": sum(row["real_application"] == "yes"
                                 for row in recorded),
        "insufficient_sample": (not sub_skills
                                or any(stats["attempts"] < MIN_SAMPLE
                                       for stats in sub_skills.values())),
        "sample_threshold": MIN_SAMPLE,
    }


def render(report):
    """Render the data part of a stage report. Judgment stays with the coach."""
    lines = ["## Progress summary", ""]
    lines.append(f"- Rounds recorded: {report['rounds']}")
    if report["insufficient_sample"]:
        lines.append(f"- Sample: insufficient sample — at least one sub-skill has "
                     f"fewer than {report['sample_threshold']} attempts; "
                     "state it as insufficient instead of quoting a percentage")
    else:
        lines.append(f"- Sample: sufficient sample — every exercised sub-skill has "
                     f"at least {report['sample_threshold']} attempts")
    lines.append(f"- Real applications recorded: {report['real_applications']}")

    lines += ["", "### Sub-skill accuracy", "",
              "| Sub-skill | Attempts | Right | Partial | Wrong | Accuracy |",
              "| --- | --- | --- | --- | --- | --- |"]
    for sub_skill, stats in report["sub_skills"].items():
        lines.append(
            f"| {sub_skill} | {stats['attempts']} | {stats['right']} | "
            f"{stats['partial']} | {stats['wrong']} | "
            f"{stats['accuracy'] * 100:.1f}% |"
        )
    if not report["sub_skills"]:
        lines.append("| (no scored parts yet) | 0 | 0 | 0 | 0 | — |")

    lines += ["", "### Level status", "",
              "| Level | Rounds | Required sub-skills right | Missing |",
              "| --- | --- | --- | --- |"]
    for level, status in report["levels"].items():
        missing = ", ".join(status["missing"]) if status["missing"] else "none"
        lines.append(f"| {level} | {status['rounds']} | "
                     f"{'yes' if status['required_skills_right'] else 'no'} | {missing} |")
    if not report["levels"]:
        lines.append("| (no levels recorded yet) | 0 | no | — |")

    lines += [
        "",
        "### Recheck card (fill from this evidence, not from memory)",
        "",
        "- Recheck metric:",
        "- Baseline:",
        "- Recheck window:",
        "- Adjustment rule (keep / reduce / replace / stop — do not stack):",
        "",
        "This report does not evaluate the exit rule (Level 5 plus a recorded "
        "real application); mastery is not declared by a computed report.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Append-only ledger and stage-report aggregation for Mode ④.")
    commands = parser.add_subparsers(dest="command", required=True)

    init_cmd = commands.add_parser("init", help="create a ledger bound to a plan file")
    init_cmd.add_argument("plan")
    init_cmd.add_argument("ledger")

    log_cmd = commands.add_parser("log", help="append one scored part")
    log_cmd.add_argument("ledger")
    log_cmd.add_argument("--round", type=int, required=True)
    log_cmd.add_argument("--date", required=True)
    log_cmd.add_argument("--level", type=int, required=True)
    log_cmd.add_argument("--method", default="-")
    log_cmd.add_argument("--result", required=True)
    log_cmd.add_argument("--sub-skill", required=True)
    log_cmd.add_argument("--real-application", default="no")
    log_cmd.add_argument("--note", default="-")

    report_cmd = commands.add_parser("report", help="print the stage-report data")
    report_cmd.add_argument("ledger")

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            init(args.plan, args.ledger)
        elif args.command == "log":
            log(args.ledger, args.round, args.date, args.level, args.method,
                args.result, args.sub_skill, args.real_application, args.note)
        else:
            sys.stdout.write(render(analyse(args.ledger)))
    except (ValueError, FileNotFoundError, FileExistsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
