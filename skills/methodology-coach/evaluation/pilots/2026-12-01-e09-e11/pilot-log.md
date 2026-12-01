# Pilot log — E09 and E11

Status: **run once, single non-blind scorer**. This is not a completed evaluation: it covers 2 of 13
cases, has one scorer, and the scorer is the same agent that produced the transcripts. See
`evaluation/README.md` for why a single scorer record is not a final result.

## Frozen Skill identity

| Field | Value |
|---|---|
| Git commit | not recorded — the repository had unrelated uncommitted work, so no commit was cut |
| SKILL.md SHA256 (first 16) | `F88133CE49A2BF2B` |
| SKILL.md size | 23969 bytes |
| validate.py SHA256 (first 16) | `26A717F9E6F4D55E` |
| Date | 2026-12-01 |
| Executor session | darwin-skill optimization session (single agent) |

## Execution

| Step | Status |
|---|---|
| Scoring kit (`cases-subset.json`, two result templates) | ready; `cases-subset.json` unchanged |
| Transcripts `E09.md`, `E11.md` | produced — `transcripts/` |
| Scorer A | filled — `scorer-a.results.json`, status `completed` |
| Scorer B | **not filled** — no independent scorer available in this runtime |
| Comparison | not done |

Validation: `python scripts/evaluate_behavior.py --cases evaluation/pilots/2026-12-01-e09-e11/cases-subset.json --results evaluation/pilots/2026-12-01-e09-e11/scorer-a.results.json`
→ `EXIT=0`, `PASS: behavior execution status: COMPLETED`.

## Findings

| # | Finding | Evidence | Action |
|---|---|---|---|
| 1 | Both cases passed on observable behaviour: E09 asked one clarifying question and refused to name a method before locating the domain; E11 separated start from maintenance and kept the basic loop as the completion standard. | `scorer-a.results.json`, `transcripts/` | None — no fix indicated by these two cases |
| 2 | The run is **not blind**. The scorer had read `cases-subset.json` before writing the transcripts, so compliance cannot be attributed to the Skill alone; this caps the evidence at "consistent with the contract", not "the contract forces the behaviour". | run conditions recorded in both transcripts | Needs a blind run by a session that has not read the cases, plus a second independent scorer |
| 3 | 11 of the 13 inventory cases have no scoring anchors ("Anchors for the remaining 11 cases are written when those cases are piloted"). | `evaluation/README.md` | Cannot score them without inventing anchors; pilot one more pair before claiming coverage |

## Decision

Not promoted to `evaluation/runs/`. A completed run needs all 13 cases, a blind execution and two
independent scorers with adjudication. Promoting this pilot would overstate what the evidence shows.
