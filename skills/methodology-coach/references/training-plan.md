# Training Plan (Mode ④)

> Mode ③ is one round: present a scenario → the user answers → give feedback. Mode ④ strings
> those rounds into a program that spans weeks. It owns exactly three artifacts — a plan, a
> ledger, a stage report — and nothing else: it adds no methods, does not relax the §5 feedback
> format in [training-guide.md](training-guide.md), and does not promise mastery.
>
> A plan is a container, **not a promise of mastery** — a calendar proves only that days passed.

## When Mode ④ applies

| Request | Mode |
| --- | --- |
| One drill / "考我一道" / "出题" | ③ (a single round) |
| A long-term plan that must be followed up with progress records and stage reports | ④ |
| A one-off diagnosis with no plan | ① |

The dividing line is **whether the work must survive a session gap**. If it does not, Mode ④ only
adds a file to maintain. A single drill stays in Mode ③.

## Workspace

The plan does not live inside this skill's directory. It lives in the user's workspace:

```
<workspace>/.methodology-coach/<plan-name>/
  plan.md                    # the contract below
  progress.md                # append-only ledger; its first line names plan.md
  reports/YYYY-MM-DD-L<N>.md # one stage report per completed level
```

Create the ledger with the script, never by hand — the first line is the identity binding:

```
python scripts/training_ledger.py init plan.md progress.md
```

The ledger is **append-only**: a recorded row is never edited or removed. A mistake is corrected
by appending a new row whose note says "corrects round N". Deleting a row destroys the baseline
every later stage report is compared against.

## Plan document contract

Every `plan.md` states all of the following with the user's real values copied into the file.
A field that is left in the file as an example value is a plan defect, not a placeholder.

**Goal**: one SMART sentence naming the capability boundary to reach (for example "can
independently complete locate → select → land on a real work task and state the boundary").
"全面掌握方法论" is unverifiable and is not a goal.

**Acceptance bar**: two observable indicators, both required — ① every exercised sub-skill
reaches 80% accuracy; ② at least one real work application per week, with its outcome recorded.
Meeting only one of the two is not meeting the bar.

**Starting level**: the entry level L1–L5 from [training-guide.md](training-guide.md) §4. When
unsure, start at L1 and let one measured round place the user; never self-report L3 by feel.

**Weak sub-skill priority**: the current ordering of the five sub-skills (locate / select / land /
boundary / chain) by weakness, plus the evidence for that ordering — the last stage report's data
or the first round's measured result, not an impression.

**Daily slot**: the daily time block and its length, default 20–30 minutes and treated as a
ceiling rather than a quota. Two variants are allowed:

- **Calendar block** (preferred): one real block, e.g. 21:30–21:55. "抽空练" with no block is
  not a slot.
- **Window slot**: a bounded window (e.g. 14:00–16:00) from which 20–30 minutes are taken when no
  urgent work intervenes. A window slot is valid only together with a miss log — the plan carries
  a `## Miss log` section, one line per window that produced no round:
  `date — reason (urgent work / absent / other) — consecutive miss #`. Two consecutive misses keep
  the plan but drop the round to 15 minutes; three consecutive misses stop training and
  re-decide the slot with the user, rather than leaving the program idle.

A skipped day is recorded in the miss log and never compensated by doubling the next day: the
ceiling and the one-method-per-round rule both break under a catch-up stack. Inside a window slot
the user's own current tasks may supply the scenario and the real-application target, but the
round must not turn into a planning session for that day's work — working through today's
backlog is Mode ①, not a training round.

**Round definition**: one round = question type × difficulty × single primary method. One new
primary method per round, Chain rounds excepted. A standard three-question drill records three
rows (locate / select / land), one per scored part.

**Advance condition**: the condition from [training-guide.md](training-guide.md) §8 — one full
drill answered correctly (at most 2 retries per part) advances a level. Levels do not advance on
elapsed weeks.

**Real application**: at least one real work use per week, with which method and what happened
recorded. This is the only link between drill scores and reality; it is never replaced by drill
accuracy.

**Stage report trigger**: one report per completed difficulty level, produced with
[stage-report.md](stage-report.md). Not on a calendar cadence.

**Recheck window**: chosen from behaviour frequency and risk — "at each level completion" for
low-risk practice; any clear negative effect (practice makes things worse, applied results
degrade) shortens the window and triggers a recheck at the next round.

## Three design constraints

1. **Weeks are not evidence.** Writing "master it in 6 weeks" into a plan is a red-line
   violation; dates in a plan are scheduling containers only.
2. **The daily slot has a ceiling.** 20–30 minutes is an upper bound, not a quota to fill. A
   schedule with no buffer fails completely at the first missed day. A window slot is accountable
   through its miss log, never through recollection.
3. **One new primary method per round.** Stacking methods per round makes the next stage report
   unable to attribute the change to any single method.

## Cold-start resume protocol

Cold-start resume is the case that matters: days pass, the session changes, and recollection is
gone. On every return, run these five steps in order:

1. Read the data, not the memory: `python scripts/training_ledger.py report progress.md`
2. Compare against **Advance condition** in `plan.md`: is any level satisfied?
3. Satisfied → emit the stage report first ([stage-report.md](stage-report.md)), then decide
   whether to advance or to shore up a weak sub-skill
4. Not satisfied → take the lowest-accuracy sub-skill and use it to define this round's question
   type (one new primary method)
5. Log the round immediately with `log`; never batch a day's rows "for later"

The coach **cannot wake up** on its own: nothing on this side fires at a future date. If the user
does not come back, the plan stays where the ledger stopped. Any claim that the program will
check in automatically is a false promise.

## Completion

Finishing the program is not decided here: mastery needs a Level 5 pass **and** a recorded real
application that week ([training-guide.md](training-guide.md) §8). The ledger script computes
data only; it does not decide that the program is finished.
