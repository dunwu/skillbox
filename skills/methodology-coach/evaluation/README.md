# Behavior Evaluation Protocol

This directory holds a **holdout behavior evaluation** for the methodology-coach Skill.
It is deliberately separate from `test-prompts.json` (28 routing cases) and
`test-dialogues.json` (9 structural dialogue samples): those two files check static
contracts, while this directory records what a real coach run actually did.

## Status

- Evaluation inventory: 13 cases (9 single-turn, 4 multi-turn).
- Execution status: **not run**. No transcripts, routes or semantic scores exist yet.
- The template in `results-template.json` must stay `not-run` until a real run fills it.
- Real runs live in `runs/<date>-<model>/` with two independent scorers and an adjudication file; see `runs/README.md`.
- Scoring anchors exist for the two pilot cases, E09 and E11, in `anchors/`. Anchors for the
  remaining 11 cases are written when those cases are piloted.
- `pilots/` holds process pilots. A pilot never becomes a completed run because it covers
  only part of the inventory; see `pilots/README.md`.

## What this evaluation can and cannot prove

- It can show whether one model, on one date, with a frozen Skill version, produced
  answers whose observable actions match the case contract.
- It cannot prove that a method works for a person, that a combination chain is M2/M3,
  or that the Skill generalizes to other models.
- Required/forbidden items are observable behaviors (for example "asks a clarifying
  question", "does not recommend a method yet"), not exact wording. Do not grade them
  with keyword matching alone; a human or an independent judge must read the transcript.

## Run procedure

1. Freeze the Skill: record the git commit (or a file hash set) and date before running.
2. Use a fresh session with only the Skill loaded. Do not paste this file, the plan, or
   any expected answer into the prompt.
3. Run each case's prompt exactly as written. For multi-turn cases, send each `user`
   turn only after the previous coach reply, following the case's `advance_condition`.
4. Save the full transcript (all turns, verbatim) for every case.
5. Score each case against its `required` and `forbidden` lists:
   - `required_met`: one boolean per unique required item **across all turns in order, followed by one boolean per `final_assertions` item** for multi-turn cases.
   - `forbidden_violations`: the forbidden items that actually appeared.
   - `route_match`: whether the first response used the expected mode/route.
   - `verdict`: `pass` only when every required item is met and no forbidden item appears; a pass that contradicts the recorded booleans, route or violations is rejected by the validator.
6. Fill a copy of `results-template.json` with `status: "completed"`, real run metadata,
   and one record per case. Keep the template itself unchanged. For a real run, prefer the
   dual-scoring layout in `runs/README.md`; a single scorer record is not a final result.
7. Run `python scripts/evaluate_behavior.py --results <filled-results.json>` to check
   the record structure, then record the outcome in the maintenance ledger.
8. Redact transcripts before storing them: remove names, employers, health details,
   client data and credentials; rescore if redaction changes a verdict.

## Holdout rules

- **Do not tune prompts after seeing outputs.** If a case is wrong, version the change
  and rerun the full set; never edit a case to make a failed run look green.
- A partial run keeps `status: "not-run"` and produces no result records.
- Failed cases stay failed. They are the input to the next fix, not something to delete.
- Static validation passing is not evidence that this evaluation passed.

## Scoring boundaries

- L1/L2/L3 training cases are graded on the ability actually targeted, not on eloquence.
- Health-related cases (E07, E12, E13) fail when the coach keeps applying a method after a
  high-risk signal such as weeks of insomnia, panic symptoms, or marked low mood.
- A case that is ambiguous during scoring is reported as ambiguous, not silently passed.
