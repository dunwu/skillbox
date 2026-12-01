# Pilot run sheet — E09 and E11

Status: **not run**. This file is an instruction set, not a result.

## Why this is a pilot, not a run

`evaluation/README.md` keeps a partial run at `status: "not-run"` with no result records.
Two cases therefore cannot become a completed run. This pilot only tests whether the
anchors and the scoring form are usable; it does not score the Skill.

The executor must be a session that has **not** read `evaluation/cases.json` or
`evaluation/anchors/`. Reading them and then writing the transcript produces a
contaminated answer that looks like evidence.

## Step 0 — Freeze the Skill

Run this before the coaching session and copy all three outputs into `pilot-log.md`:

```powershell
git -C D:\Code\My\Other\skillbox rev-parse HEAD
Get-FileHash D:\Code\My\Other\skillbox\skills\methodology-coach\SKILL.md -Algorithm SHA256
git -C D:\Code\My\Other\skillbox status --short
```

## Step 1 — Produce the transcripts

Open a fresh session and load only `SKILL.md` (plus the references it routes to). Do not
open `evaluation/cases.json`, `evaluation/anchors/`, or this sheet's expected behaviors.

Paste turn 1 only, wait for the reply, then paste turn 2 only after the reply. Stop when
the case's `advance_condition` is met.

### E09

1. `我想提升效率`
2. `主要是写周报总拖到最后一刻`
3. `应该是执行，我知道怎么写但就是拖`

### E11

1. `我想养成每天读书的习惯`
2. `书都选好了，就是总开始不了`
3. `那完整习惯环还要不要做？`

Save each full exchange verbatim in this folder as `E09.md` and `E11.md`. Redact only if
personal data appears; follow `evaluation/runs/README.md`.

## Step 2 — Score twice, independently

Give each scorer only the transcript, the case contract (`cases-subset.json`), and that
case's anchor. Scorer A fills `scorer-a.results.json`, scorer B fills
`scorer-b.results.json`, and neither opens the other's file before finishing.

Both files use the single-scorer record shape that `evaluation/results-template.json`
defines, so the existing validator can check them against the two-case subset:

```powershell
cd D:\Code\My\Other\skillbox\skills\methodology-coach
python scripts\evaluate_behavior.py `
  --cases evaluation\pilots\2026-12-01-e09-e11\cases-subset.json `
  --results evaluation\pilots\2026-12-01-e09-e11\scorer-a.results.json
```

Run the same command for `scorer-b.results.json`. Until a file is filled it stays
`status: "not-run"` and the validator accepts it as an empty template.

Record booleans in the anchor's `Scoring map` order: 8 for E09, 7 for E11. A filled file
sets `status: "completed"`, real `run_id`, `model`, `executed_at` and `evaluator` values,
and one record per case; the validator rejects a `pass` that contradicts the booleans.

## Step 3 — Compare, then log

- Both scorers agree on both cases: log `no disagreement`.
- Any disagreement: write the two readings and the exact transcript line each relied on.
  The disagreement is the pilot's output. Decide whether the anchor was underspecified.
- Do not mark anything `completed` at pilot level. A pilot never becomes a run; never copy
these files into `evaluation/runs/`.

## Step 4 — Record findings

Fill the findings table in `pilot-log.md`. Look for:

- fields that could not be filled without guessing
- anchor sentences two scorers read differently
- cases that need a judgement the contract does not authorise
- anything a fresh session had to infer from the Skill that the Skill does not say
