# Behavior Run Directory

One subdirectory per real evaluation run, created by copying `templates/`:

```text
evaluation/runs/2026-12-01-example-model/
  manifest.json       run identity and transcript inventory
  scorer-a.json       first independent scoring pass
  scorer-b.json       second independent scoring pass
  adjudication.json   resolution of every disagreement
  E01.md ... E13.md   verbatim, redacted transcripts
```

`templates/` stays `not-run`. Never fill templates in place; copy them into a
run directory and fill the copy.

## Two independent scorers

Every run uses **two independent scorers** who score the same transcripts without
seeing each other's verdicts. Each scorer fills `scorer-a.json` or `scorer-b.json`
with one record per case, using `evaluation/cases.json` as the contract. Scoring
is about observable behavior: required items met, forbidden items present, route
match, and a verdict that must agree with the recorded booleans.

Do not use the same person for both passes. Do not let a scorer see the other
scorer's file before finishing. Keyword matching alone is not scoring; every
transcript is read.

## Disagreement and adjudication

After both scored files are complete, compare verdicts per case:

- No disagreement: `adjudication.json` is `completed` with an empty `items` array.
- Any disagreement: every disagreeing case gets exactly one item in
  `adjudication.json` with `id`, `final_verdict` (`pass` or `fail`) and a written
  `reason`. The adjudicator reads the transcript and both scorers' notes, then
  decides. A disagreement is never averaged away or silently dropped.

`python scripts/evaluate_behavior.py --run-dir <run-dir>` rejects a completed run
whose adjudication does not exactly cover the disagreeing cases.

## Transcript and privacy rules

- Save every turn verbatim; the transcript file name is the case ID plus `.md`.
- Transcripts must be **redact**ed before they enter the repository: remove real
  names, employers, health details, client data and any credential. Keep the
  behavior that was scored; replace sensitive specifics with bracketed labels.
- If redaction would change a verdict, rescore the redacted transcript.
- No transcript, no completed run. A run missing any case transcript stays
  `not-run`.
- `manifest.json` must name the case inventory actually used in `cases_file`,
  relative to the skill root; a completed run whose `cases_file` does not exist is
  rejected.
- Every result record's `transcript` must appear in `manifest.transcripts`, and
  every listed transcript must be scored by both scorers. A scorer may not cite a
  transcript the manifest does not list, and a listed transcript may not go
  unscored.

## Anti-tuning rules

- Do not tune prompts after seeing outputs; version any case change and rerun the
  whole set.
- Do not edit a scorer file after the second scorer has finished; corrections go
  into adjudication with a reason.
- A failed case stays failed and is reported as such.
- Static validation passing says nothing about this directory; only filled
  transcripts and two scorers do.
