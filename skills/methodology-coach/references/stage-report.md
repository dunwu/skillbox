# Stage Report (Mode ④)

> Trigger: **one report per completed difficulty level** — not on a calendar cadence. A calendar
> says only that days passed; a completed level is the point where the learner's level actually
> changed.
>
> A report has two parts. The data part is produced by the script and pasted unchanged. The
> judgment part is written by the coach. Every number in the judgment part must be traceable to a
> row in the ledger. A percentage the ledger cannot support is a fabricated percentage.

## How to produce one

1. Read the data: `python scripts/training_ledger.py report progress.md`
2. Paste the data part into the report verbatim; never retype or round a number by hand
3. Write the four judgment sections below
4. Fill the four recheck-card fields
5. Save to `reports/YYYY-MM-DD-L<N>.md` and add one line to `plan.md` recording that the report
   for level N exists

## Data part (script-generated, fixed fields)

| Section | Contents |
| --- | --- |
| Progress summary | rounds recorded, whether the sample is sufficient, real applications recorded |
| Sub-skill accuracy | per sub-skill: attempts / right / partial / wrong / accuracy |
| Level status | per level: rounds, whether every required sub-skill scored right, which ones are missing |

**Insufficient sample rule**: when any sub-skill has fewer than 5 attempts the script marks
**insufficient sample**. In that case the report states insufficiency and draws no percentage
conclusion. Turning two or three answers into a correct-rate and then changing the plan is
treating noise as a trend.

## Judgment part (written by the coach)

### 1. Sub-skill attribution

Which sub-skill is the current bottleneck, and on what evidence. Accuracy alone is not enough —
pair it with the error types from the ledger's note column.

### 2. Error-pattern distribution

Classify the ledger notes against the six learner failure patterns in
[training-guide.md](training-guide.md) §9 (Jump-to-solution / Abstract landing / Method stacking /
Fabricated method / Vague boundary / Recheck-as-method). When one pattern recurs two or more
times, the next round teaches that pattern directly instead of advancing new content.

### 3. Real application

How many real uses this week, which method, and what happened. **When real applications are 0,
the report says plainly that there is only drill accuracy and no real-world evidence** — reporting
drill scores alone misrepresents progress.

### 4. Adjustment decision

One of keep / reduce / replace / stop, with the condition that would trigger it. New methods are
not stacked here: more simultaneous combinations make the next report unable to attribute change.

## Recheck card (all four fields, filled from this report's evidence)

**Recheck metric**: pick 1–2 observable metrics (sub-skill accuracy, real applications, cycle
time for the chosen task). Never "掌握程度".

**Baseline**: this report's data is the baseline. A first report with no history writes
`TBD + 采集方法`, never 0.

**Recheck window**: the next level completion; shortened immediately on a clear negative effect.

**Adjustment rule**: keep / reduce / replace / stop — one choice plus its trigger. Clear negative
effects trigger immediate stop or reduction, never an additional method.

## Boundary

This report aggregates data and records judgment. It **does not evaluate the exit rule** (a Level
5 pass plus a real application that week), so it cannot announce that the program is finished or
that the capability is held. Treating a good report as proof of capability is the main way this
mechanism fails.

A report covers exactly one plan's ledger. It does not aggregate across plans, and it changes no
file other than itself and the one record line in `plan.md`.
