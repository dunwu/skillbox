# Coaching Playbooks

> This file is the execution template for Mode ② "Guided Coaching". Each script defines: applicable scenario, entry question, turn-by-turn steps (coach action + user input + advance condition), completion criteria, and common failure modes.
>
> Universal rules: present only the current step each turn; when user input doesn't meet the advance condition, stay and fill the gap, don't skip; method details follow the corresponding section of [methodology.md](methodology.md). Start with the minimal route in [combination-chains.md](combination-chains.md); optional tools and branches are enabled only by an observed bottleneck, never for completeness.

## Script 1: PDCA Loop Card

**Fits**: continuous-improvement goals (cut failure rate, boost efficiency, quality governance) that need multiple spiral rounds. For single-event closeout, use Script 2.

**Entry question**: "What do you want to improve? What's the current baseline number?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| Plan | Guide analyzing the current state, finding the main cause, setting measures; validate the goal with SMART | Baseline data, main cause, measures | A measurable goal + a measure list produced |
| Do | Confirm the execution plan; remind process supervision to keep actions undistorted | Execution records | Measures executed with process records |
| Check | Require comparing results against goals with data, listing each gap | Result data | Gaps vs. goals quantified; **no data, no advance** |
| Act | Guide separating what worked from what failed; carry leftovers into the next round | Effective/ineffective list | A standard document or a next-round list produced |

**Completion criteria**: Act produces either a "solidified standard" or a "next-round list"; otherwise the loop isn't closed.

**Common failure**: skipping the data-driven Check, collapsing the loop into "Plan-Do-Plan again"; on spotting this, return to the Check turn and backfill data.

## Script 2: AAR Four Questions

**Fits**: closing a single event or project (incident, release, campaign, interview). For ongoing loop improvement, use Script 1.

**Entry question**: "Which event are we reviewing? First send me the expected goal at the time and the actual result data."

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 1 Expect | Probe the original goal; fill fuzziness with SMART | Expected goal | Expectation is judgeable (has a standard or number) |
| 2 Actual | Accept only facts and data; strip adjectives and guesses | What actually happened | Facts uncontested; disputes first need evidence |
| 3 Diff | Guide cause attribution, issue not person; if facts unaligned, return to turn 2 | Reasons for the difference | Each reason backed by a fact |
| 4 Change | Require each conclusion to land on action + owner + deadline | Change list | Each change has all three elements |

**Completion criteria**: every change has an action, owner, and deadline; conclusions should feed PDCA to solidify into standards and roll into the next cycle.

**Common failure**: starting the review before facts align, degrading into blame arguments or a witch hunt — the coach calls a halt at the first sign of argument and returns to turn 2 to align data; stating only conclusions without owners and changes is the same as no review.

## Script 3: Learning Loop Plan

**Fits**: learning a new field, exam prep, systematic skill-building. Output is an executable weekly schedule.

**Entry question**: "What are you learning? What's the goal (exam / output / capability)? How many hours per week, and what feedback or self-test standard exists?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 0 Set goal | Rewrite the fuzzy wish with SMART; add "step one this week" | Goal, deadline, weekly hours | Goal verifiable, first step clear |
| 1 Study & check | Start with Active Recall on prior or just-studied material, then check corrective Feedback. Add Feynman only when explanation exposes misunderstanding; create selective flashcards only for facts requiring retention | Study unit, self-test and feedback source | Recall, correction and any optional branch have distinct jobs |
| 2 Practice weak points | Practice the weak sub-skill exposed by feedback. Add Interleaving only after foundations stabilize; schedule mock tests at checkpoints suited to the exam or feedback cycle | Practice resources and observed weak point | Practice target, feedback and checkpoint are clear |
| 3 Schedule | Put the minimal chain into available time; schedule Spaced Repetition only if the memory branch is used, and set a frequency/risk-based recheck | Available time slots | A weekly schedule and recheck trigger are produced |

**Completion criteria**: the weekly schedule contains goal, recall-and-feedback structure, weak-point practice and review timing. Optional tools are included only when their bottleneck exists.

**Key handoff**: Active Recall exposes the gap, Feedback corrects it and targeted practice changes performance. Feynman addresses explanation gaps; Spaced Repetition protects required fact retention; Interleaving supports discrimination after foundations stabilize. Component evidence does not validate the whole chain.

**Common failure**: copying whole passages onto flashcards; interleaving before foundations stabilize; adding every learning method before the first self-test; input only, no retrieval, feedback or application.

**Extension**: if the goal isn't passing an exam but curating a reusable knowledge asset (article / talk / course), add Zettelkasten and output-driven input, and switch to Script 6.

## Script 4: Decision Chain

**Fits**: complex project kickoff, multi-option comparison, major decisions. Output is the chosen option + proportionate risk treatment + execution handoff.

**Entry question**: "What are you deciding? Are there genuine candidate options? What constraints and criteria matter?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 1 Define | Use 5W2H to clarify the assignment and constraints; Why first (worth doing?) | Topic, constraints and relevant answers | Decision scope and Why are clear |
| 2 Compare & select | Compare genuine candidates before risk rehearsal. Use a Decision Matrix only when weighted comparison helps; fix weights before scoring and run a sensitivity check | Options, criteria, selection rationale | One option is selected with a traceable rationale; skip the matrix if only one viable option exists |
| 3 Rehearse selected option | For a costly or uncertain selected option, run a Pre-mortem: assume it failed, list causes, rank them, assign countermeasures and signals | Selected-option failure causes | Material risks have countermeasures, signals and owners; low-risk cases may record why this turn is skipped |
| 4 Handoff | Connect the selected option and risks to the minimal daily-execution chain; add SMART or review only for a demonstrated gap | Execution arrangement | Owners and next actions are clear; risks are wired into execution |

**Completion criteria**: candidate comparison, if applicable, precedes selection; any Pre-mortem applies only to the selected option; material risks have owners and monitoring; execution has a next action.

**Common failure**: forcing a Decision Matrix when no genuine alternatives exist; adjusting weights to flatter a preset conclusion; running a Pre-mortem before selection or treating it as an option-comparison tool; attaching the full daily flow when only a next action is needed.

## Script 5: Deep Output

**Fits**: high-cognition tasks needing a protected focus block (writing proposals / code / research), symptom "busy all day, nothing produced".

**Entry question**: "What do you need to produce? When could you tentatively protect one block? What currently interrupts you?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 0 Choose a tentative peak | Use an existing energy record if available; otherwise choose a tentative window and run one trial. Add longer energy logging only if the trial shows timing is the bottleneck | Tentative window or energy record | One trial window and deliverable are clear |
| 1 Protect one block | Time-block one focus session first. Duration and buffer are adjustable defaults, not quotas; add more blocks only after the first works | Trial calendar entry | The block has one deliverable, duration and boundary |
| 2 Clear interruptions | Clear the observed interruption sources; add an entry or shutdown ritual only if it addresses a demonstrated resumability problem | Interruption-clearance plan | Each observed interruption has a proportionate handling |
| 3 Execute & record | Single-task in-block; record deliverable units, interruptions and a breakpoint/next step | Execution record | Output and interruption data are captured |
| 4 Close | KISS review: **Keep / Improve / Stop / Start**, landing on verifiable next actions | Four KISS lines | Each applicable line has a verifiable action or an explicit "none" |

**Completion criteria**: at least one deep block has run, output and interruptions are recorded, and KISS produces the next adjustment. A week-long energy curve is not a prerequisite.

**Common failure**: demanding a measurement project before the first trial; overpacking the schedule; keeping rituals that do not improve resumability; simplifying energy management to "sleep early, rise early" while ignoring observed individual differences.

## Script 6: Knowledge Curation

**Fits**: turning what you've read into a reusable knowledge asset and output (article / talk / course), symptom "read a lot but can't write anything".

**Entry question**: "What topic do you want to curate? What's the deliverable and audience? Do you also need long-term retention of specific facts?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 0 Fix topic & deliverable | Output-driven input: fix the deliverable first, then work backward to the gaps | Topic + deliverable + deadline | Deliverable has a real audience and acceptance standard |
| 1 Input | Choose Syntopical Reading for cross-source comparison or SQ3R for structured material; do not force both | Material and question list | Input answers the deliverable's questions rather than accumulating notes |
| 2 Curate | Zettelkasten: write reusable atomic notes in one's own words with sources | Atomic notes | Notes are atomic, sourced and reusable in output |
| 3 Optional memory branch | Only when long-term retention is independently required, use Active Recall to expose gaps and Spaced Repetition for facts that must remain available | Retention requirement, self-test gaps and selective cards | Required gaps are corrected; otherwise record "not needed" and proceed |
| 4 Output | Assemble the deliverable → publish/share → collect feedback → feed relevant changes back into notes | Finished piece + feedback | Feedback has produced an output or note revision |

**Completion criteria**: one deliverable is produced and feedback flows back into the work. Active Recall and Spaced Repetition are not completion requirements unless the user has a separate long-term memory goal.

**Common failure**: collecting without processing; turning cards into excerpts; forcing a memory workflow onto a pure output task; using collection volume instead of completed output and reuse as the success metric.

## Script 7: Habit Building

**Fits**: wanting to persist long-term but always quitting halfway (exercise / writing / study / review), symptom "know what to do but can't stick to it".

**Entry question**: "What habit do you want to build? Why isn't it sticking now — unclear cue, difficult start, weak reward, or a skill plateau?"

**Source model vs. coach route**: the four laws in *Atomic Habits* are **make it obvious, make it attractive, make it easy, make it satisfying**. The turns below are the coach's implementation route, not alternative names for those four laws. Identity, the two-minute starting action, deliberate practice and SOPs are separate implementation choices.

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 0 Fix direction | Clarify the desired behavior and, when useful, the identity it supports | Behavior and optional identity statement | The target behavior is observable |
| 1 Optional minimal action | Use a two-minute starting version when initiation is the bottleneck; otherwise record "not applicable" and continue | Minimal action or "not applicable" | Any needed first action is small and concrete, or the branch is explicitly skipped |
| 2 Cue & attraction | Attach to an existing cue, adjust the environment, and reduce friction; add an attraction strategy only if needed | Cue + environment change | The cue and environment support the behavior |
| 3 Immediate feedback/reward | Use a lightweight check-off or other immediate feedback; avoid streak worship and compensatory overwork | Feedback/reward mechanism | Completion gets immediate, sustainable feedback |
| 4 Optional skill breakthrough | Only for a capability plateau, add Deliberate Practice on the weakest sub-skill plus a feedback source | Practice task + feedback source | A stable feedback source exists; otherwise record "not a skill plateau" |
| 5 Optional solidify | Write a Personal SOP only after a practice is stable and effective; choose review timing from behavior frequency and risk | Stable practice + review trigger | Any SOP reflects observed practice; review is event- or cycle-based, not quarterly by default |

**Completion criteria**: the target behavior, cue, environment and feedback form an executable loop, with a frequency- and risk-based recheck. A minimal start is required only when initiation is the bottleneck; Deliberate Practice and SOPs are conditional branches, not mandatory completion items.

**Common failure**: calling the coach's route the source book's four laws; forcing deliberate practice onto a consistency-only problem; citing "21 days to build a habit" or promising any fixed formation time; treating the 1% compound-interest story as a guaranteed outcome.

## Script 8: Root Cause

**Fits**: recurring or costly problems that need evidence-based causal testing rather than another symptomatic fix.

**Entry question**: "What problem keeps recurring? What facts and data exist? What was tried before, and what happened?"

| Turn | Coach action | User input | Advance condition |
| --- | --- | --- | --- |
| 0 Define with facts | Define the observed problem and scope; use 5W2H only where it fills a real gap. If no baseline exists, record `TBD + 采集方法` rather than inventing a number | Facts, observations and collection gaps | The problem statement separates facts from guesses and has a measurement path |
| 1 Generate hypotheses | Generate testable causal hypotheses. Use MECE for coverage or a fishbone diagram for multiple cause families only when that structure helps | Hypotheses and supporting/contradicting evidence | At least one falsifiable hypothesis and a way to test it exist |
| 2 Test causes | Choose the cheapest discriminating observation or experiment. Use 5 Whys for a simple causal chain or Systems Thinking for loops/delays only when relevant | Test result and updated hypothesis | The leading explanation is supported by evidence and points to a changeable mechanism, not "people careless" |
| 3 Trial a countermeasure | Test one countermeasure at small scale. Compare genuine alternatives when needed; run a Pre-mortem only after selecting a risky or costly countermeasure | Small-scale trial, result and monitoring | The countermeasure has an outcome metric, observation window and stop rule |

**Completion criteria**: the causal claim has evidence, a countermeasure has been tested at small scale or has an explicit trial plan, and monitoring includes recurrence plus clear-negative-effect stopping.

**Common failure**: forcing MECE, 5 Whys, fishbone, Systems Thinking, Decision Matrix and Pre-mortem into every case; telling a causal story without discriminating evidence; reaching "people are bad / careless"; scaling an untested countermeasure.
