# Pilots

A pilot checks the evaluation process itself. It is not a run and it is not evidence
about the Skill.

`evaluation/README.md` states that a partial run keeps `status: "not-run"` and produces
no result records, so a two-case pilot can never become a completed run. A pilot exists
to answer process questions before spending a full 13-case run:

- Can the scoring fields be filled without guessing?
- Do two scorers read the same anchor the same way?
- Does any case contract need a judgement the contract does not authorise?

## Rules

- A pilot never writes into `evaluation/runs/`. Completed runs live there and must cover
  every case with two independent scorers.
- Pilot transcripts are not holdout evidence. An executor who has read
  `evaluation/cases.json` or `evaluation/anchors/` cannot produce a valid transcript,
  because the answer is already known. Produce transcripts in a fresh session that has
  only the Skill loaded.
- A pilot may not edit a case. If a case is wrong, version the case and rerun the full
  set, as `evaluation/README.md` requires.
- Report findings in `pilot-log.md`, including "no findings". A pilot that finds nothing
  is a result, not a failure.

## Current pilots

| Pilot | Cases | Anchors | Status |
|---|---|---|---|
| `2026-12-01-e09-e11/` | E09, E11 | ready | not run |
