# Combination Hypothesis Chains

A combination is a hypothesis, not a validated treatment. Component evidence does not propagate to the whole chain. Start with the minimal chain, add an optional branch only for an observed bottleneck, and record what was actually used.

## Maturity Model

| Level | Meaning | Promotion requirement |
| --- | --- | --- |
| M0 Mechanism-derived | Division of labor is plausible, but a traceable whole-chain recommendation or outcome data is missing | Obtain traceable practice recommendations or real trial data |
| M1 Practice-recommended | Traceable practice recommendations exist | Compare real use with a baseline; source independence and effectiveness remain unaudited |
| M2 Scenario-trialed | Real use has been compared with a baseline | Repeat with another person or a similar scenario |
| M3 Multi-scenario-reproduced | Positive results repeat across people or similar scenarios | Continue monitoring boundaries and costs |

No card in this version is M2/M3. Static validation cannot supply the missing real-world evidence.

## Chain Quick Reference

| Scenario | Minimal chain | Maturity |
| --- | --- | --- |
| Daily execution | Quadrant trade-off → protect time → record completion | M1 |
| Learning a new field | Active recall → check feedback → practice weak points | M0 |
| Complex project | 5W2H → compare options → pre-mortem selected option → review execution | M1 |
| Deep output | Tentative peak → one deep block → record output and interruptions | M0 |
| Knowledge curation | Define deliverable → focused input → atomic notes → output feedback | M0 |
| Problem solving | Definition and data → causal hypotheses and tests → small-scale countermeasure | M0 |
| Long-term capability | Define sub-skill → deliberate practice with feedback → habit protects frequency | M0 |

## Combination Principles

1. Use **2–5 main stages**; a stage may contain a small number of sub-actions. Add a main stage only for a demonstrated bottleneck.
2. Assign one primary method per stage. An auxiliary method with a different mechanism may coexist when its division of labor is explicit.
3. Give judgment and verification stages to S/A/B methods. C-grade methods may assist execution but cannot serve as the sole judgment or acceptance basis.
4. Recheck by behavior frequency and risk, not by a universal calendar. Stop or reduce immediately on clear negative effects.

### 1. Daily Execution · M1

**Scenario**: Goals are broadly clear, but mixed tasks crowd out important work.

**Not for**: Completely unclear direction or roles requiring continuous immediate response.

**Prerequisites**: A task inventory and a lightweight calendar or protected-time mechanism exist.

**Minimal chain**: Four Quadrants for trade-offs → Time Blocking for protection → record completed outcomes.

**Optional branches**: Add SMART only for vague goals; add AAR/PDCA only for a recurring improvement need; use Pomodoro only as a focus aid for an already-selected task.

**Component evidence**: Quadrants and Time Blocking are practice-consensus tools; AAR/PDCA are improvement processes; Pomodoro is heuristic.

**Chain maturity**: M1. Practice recommendations are traceable, but source independence and whole-chain effects are not audited.

**Source mapping**: **whole-chain practice recommendation** — the inherited upstream "组合假设卡一：日常执行" is the traceable curated recommendation mapped by [provenance.md](provenance.md#combination-hypotheses); it is one source, not independent validation. **component support only** — [GTD + Pomodoro + quadrants](https://zhuanlan.zhihu.com/p/21638555), [Life OS time blocking](https://sspai.com/post/93919), and [PDCA/AAR practice loop](https://docs.pingcode.com/insights/d02erqlc3fi1g715sbs3ocpp) support components or partial flows. Their texts were not re-audited in this pass as evidence for this exact minimal chain.

**Cost**: Daily selection and outcome recording; remove nonessential logging if maintenance outweighs value.

**Outcome metrics**: Key-task completion rate and protected-block fulfillment rate.

**Baseline**: If unavailable, use `TBD + 采集方法`: record planned and completed key tasks for one week before changing the chain.

**Recheck window**: Observe high-frequency daily work after 1–2 weeks; review high-risk scheduling at the relevant event.

**Keep / reduce / replace / stop**: Keep if outcomes improve; reduce logging or auxiliary branches first when cost is high; replace the primary method after persistent non-improvement; stop immediately on clear negative effects.

**Cases and sources**: Case 1 below; representative GTD, time-management and PDCA/AAR practice links in [methodology.md](methodology.md#further-reading).

### 2. Learning a New Field · M0

**Scenario**: Material and self-test opportunities exist, and the learner needs retention, correction and weak-point improvement.

**Not for**: A one-off lookup with no mastery requirement, or a topic with no usable material or feedback standard.

**Prerequisites**: Define a minimal learning unit and an answer, benchmark or reviewer for feedback.

**Minimal chain**: Active Recall → check corrective Feedback → practice the identified weak point.

**Optional branches**: Add Spaced Repetition only for facts requiring retention; add Interleaving only after foundations stabilize; add Feynman only when explanation exposes misunderstanding.

**Component evidence**: Retrieval, spacing, interleaving and feedback have direct research within their scopes. 组件证据强不等于整链已验证.

**Chain maturity**: M0. The chain is mechanism-derived; no traceable whole-chain recommendation map or real outcome data is currently attached.

**Cost**: Self-testing, correction and selective flashcards; never card every paragraph.

**Outcome metrics**: Delayed self-test accuracy and repeated-error rate for the same weak point.

**Baseline**: If unavailable, use `TBD + 采集方法`: run one closed-book test and record errors before changing study practice.

**Recheck window**: Use the next short test appropriate to study frequency; adjust immediately if anxiety or error reinforcement appears.

**Keep / reduce / replace / stop**: Keep measured gains; reduce flashcards first when burden rises; replace feedback or practice design after persistent non-improvement; stop harmful practice immediately.

**Cases and sources**: Case 2 below; component studies are listed in their [methodology.md](methodology.md#learning) sections, not as whole-chain validation.

### 3. Complex Project · M1

**Scenario**: A project needs explicit goals, constraints, option selection, risk ownership and learning.

**Not for**: A task completed in minutes or an emergency response with no time for upfront comparison.

**Prerequisites**: Basic facts, responsible owners and recognizable decision points exist.

**Minimal chain**: 5W2H → 方案比选 → 选定后事前验尸 → 执行复盘.

**Optional branches**: Skip the Decision Matrix when no genuine alternatives exist; retain Pre-mortem for costly or uncertain selected options; attach Daily Execution only when execution coordination is a demonstrated bottleneck.

**Component evidence**: 5W2H, Decision Matrix and AAR/PDCA are practice-consensus tools; Pre-mortem has core-mechanism research.

**Chain maturity**: M1. Practice recommendations exist, but neither source independence nor whole-chain effectiveness has been audited.

**Source mapping**: **whole-chain practice recommendation** — the inherited upstream "组合假设卡三：复杂项目" is the traceable curated recommendation mapped by [provenance.md](provenance.md#combination-hypotheses); it is one source, not independent validation. **component support only** — [Five Ws](https://en.wikipedia.org/wiki/Five_Ws), [Decision matrix](https://en.wikipedia.org/wiki/Decision_matrix), [Pre-mortem](https://en.wikipedia.org/wiki/Pre-mortem), and [PDCA](https://en.wikipedia.org/wiki/PDCA) support individual components only. Their texts were not re-audited in this pass as evidence for this exact chain or its outcomes.

**Cost**: Option discussion, weighting, risk ownership and closeout review; remove stages for simple projects.

**Outcome metrics**: Delivery cycle, rework count and realized high-impact risks.

**Baseline**: If unavailable, use `TBD + 采集方法`: collect cycle and rework data from the latest comparable project.

**Recheck window**: Review after option selection, at critical milestones and at closeout rather than waiting a fixed month.

**Keep / reduce / replace / stop**: Keep if rework falls; remove option comparison when no alternatives exist; return to assumption tests when weights are unstable; reduce immediately if process obstructs delivery.

**Cases and sources**: Case 3 below; project-loop practice links in [methodology.md](methodology.md#further-reading), with Pre-mortem evidence limited to its mechanism.

### 4. Deep Output · M0

**Scenario**: A cognitively intensive deliverable is stalled by fragmentation, and a trial focus window is feasible.

**Not for**: Roles requiring continuous responsiveness or work dominated by collaboration rather than individual cognition.

**Prerequisites**: One observable deliverable and permission to protect at least one trial block.

**Minimal chain**: Tentative energy peak → one Deep Work block → record output and interruptions.

**Optional branches**: Add Energy Management only when the tentative peak proves wrong; add a shutdown ritual for resumability; add KISS/PDCA only when repeated blocks expose an improvement need.

**Component evidence**: Deep Work and energy rhythms rest on practice consensus and indirect mechanisms; interruption-return time is not attention-residue duration.

**Chain maturity**: M0. The chain is derived from component division and lacks whole-chain outcome data.

**Cost**: Protected time and brief interruption/output logging; do not build a week-long measurement project before one trial.

**Outcome metrics**: Deliverable units completed and interruptions per block.

**Baseline**: If unavailable, use `TBD + 采集方法`: record output and interruptions for one comparable work session.

**Recheck window**: Review after the first block and after several repetitions; stop immediately if responsiveness or quality materially worsens.

**Keep / reduce / replace / stop**: Keep useful blocks; move the tentative peak based on records; remove rituals that add no resumability; stop on clear negative effects.

**Cases and sources**: Case 4 below; Deep Work, Energy Management and Time Blocking sections in [methodology.md](methodology.md#execution).

### 5. Knowledge Curation · M0

**Scenario**: Input is not becoming a reusable article, talk, design or other deliverable.

**Not for**: Simple reference lookup or a user with no output need.

**Prerequisites**: A real deliverable, audience and feedback channel can be named.

**Minimal chain**: Define deliverable → focused input → atomic notes in one's own words → output feedback.

**Optional branches**: Add Active Recall and Spaced Repetition only when long-term retention is independently required; use SQ3R or Syntopical Reading according to material structure and comparison needs, not both by default.

**Component evidence**: Atomic notes and output have indirect mechanisms and practice support; retrieval and spacing have direct evidence only when the memory branch is needed.

**Chain maturity**: M0. Strong components do not establish whole-chain effectiveness.

**Cost**: Note rewriting and delivery; avoid collection volume as a success metric.

**Outcome metrics**: Deliverables completed and reusable notes cited in output.

**Baseline**: If unavailable, use `TBD + 采集方法`: record the previous period's input volume, completed outputs and reused notes.

**Recheck window**: Review at the deliverable deadline; reduce immediately if note maintenance delays output.

**Keep / reduce / replace / stop**: Keep when outputs and reuse occur; remove the memory branch when retention is unnecessary; replace heavy input with a survey when cost dominates; stop collection without output.

**Cases and sources**: Case 5 below; Zettelkasten, Output-Driven Input and reading-method sections in [methodology.md](methodology.md#learning).

### 6. Problem Solving · M0

**Scenario**: A recurring or costly problem needs evidence-based causal testing rather than another symptomatic fix.

**Not for**: A known answer requiring immediate execution or an emergency mitigation that must precede diagnosis.

**Prerequisites**: A problem definition, observable data and a small-scale test path exist.

**Minimal chain**: Define problem and collect data → generate and test causal hypotheses → test a countermeasure at small scale.

**Optional branches**: Use MECE for decomposition coverage, 5 Whys for a simple causal chain, fishbone analysis for multiple cause families, Systems Thinking for loops/delays, Decision Matrix for genuine alternatives, and Pre-mortem only after selecting a countermeasure.

**Component evidence**: These are mostly practice-consensus tools; their presence does not verify a root cause or the full chain.

**Chain maturity**: M0. This is a mechanism-derived toolkit router, not a validated fixed sequence.

**Cost**: Data collection and hypothesis testing; do not force every tool into every incident.

**Outcome metrics**: Recurrence rate, time to verified cause and countermeasure rework.

**Baseline**: If unavailable, use `TBD + 采集方法`: record recent recurrence and prior fixes before the next intervention.

**Recheck window**: Review at each hypothesis test and countermeasure checkpoint; stop a countermeasure immediately on harm.

**Keep / reduce / replace / stop**: Keep verified causal tests; remove tools that do not change the next action; replace an unsupported hypothesis; stop on negative effects.

**Cases and sources**: No dedicated illustrative case; see 5 Whys, Systems Thinking, Decision Matrix and Pre-mortem in [methodology.md](methodology.md).

### 7. Long-Term Capability · M0

**Scenario**: A durable capability needs frequent practice and visible improvement over time.

**Not for**: One-off tasks or capabilities without an observable performance standard.

**Prerequisites**: A sub-skill, benchmark and feedback source can be identified.

**Minimal chain**: Define a sub-skill → Deliberate Practice with Feedback → a habit protects practice frequency.

**Optional branches**: Add Personal SOP only after a practice proves stable and effective; set AAR/PDCA frequency from the feedback cycle rather than a quarterly default.

**Component evidence**: Deliberate Practice and Feedback have direct/core evidence; habit design has core-mechanism and practice support; the complete chain is untested.

**Chain maturity**: M0. Component quality and chain maturity remain separate.

**Cost**: Repeated practice, feedback coordination and occasional standardization; do not SOP unstable work.

**Outcome metrics**: Performance against the sub-skill benchmark and completed practice sessions.

**Baseline**: If unavailable, use `TBD + 采集方法`: record one benchmark performance and current practice frequency.

**Recheck window**: Use the natural feedback cycle; shorten it for harmful or error-reinforcing practice.

**Keep / reduce / replace / stop**: Keep measured improvement; reduce habit tracking before reducing essential feedback; replace an ineffective practice task; stop error reinforcement immediately.

**Cases and sources**: Case 6 below; Deliberate Practice, Feedback, Atomic Habits and Personal SOP in [methodology.md](methodology.md).

## Real-World Validation Protocol

For each trial, record:

1. **Baseline**: the pre-change metric, or `TBD + 采集方法` with a concrete collection action and date.
2. **Actual chain**: stages actually executed, including skipped optional branches; never copy the intended card as if it were executed.
3. **Maintenance cost**: time, coordination burden and observed negative effects.
4. **Outcome**: the same metric definition and measurement basis as the baseline.
5. **Unused stages**: stages that did not affect the next action or outcome.
6. **Decision**: keep, reduce, replace or stop, with evidence. Do not add a method merely because the old one failed.

A recheck occurs when the user returns with data or an existing reminder fires; the coach cannot autonomously wake up on a future date. Clear negative effects trigger immediate stop or reduction.

## Illustrative Cases

These six cases demonstrate handoffs only. Their durations, counts and outcomes are illustrative or adjustable defaults, not real effect data.

### Case 1: Daily Execution Flow

A developer lists tasks, uses Quadrants to select, protects a small number of blocks and records outcomes. SMART is used only for vague cross-day goals; AAR/PDCA is added only for a recurring improvement need.

**Key handoff**: Quadrants decide what matters; Time Blocking decides when it is protected; Pomodoro, if used, serves only the selected task.

### Case 2: Learning a New Field

A certification learner starts with closed-book recall, checks answers and practices the weakest sub-skill. Flashcards are limited to facts; Feynman addresses explanation gaps; interleaving begins only after foundations stabilize.

**Key handoff**: Recall exposes the gap, feedback corrects it and targeted practice changes performance. The full chain remains M0.

### Case 3: Complex Project

For a system refactor, 5W2H defines the assignment; genuine alternatives are compared with weights fixed in advance; the selected option receives a Pre-mortem; execution and closeout use AAR/PDCA according to the feedback cycle.

**Key handoff**: option comparison precedes selection; Pre-mortem follows selection. With only one viable option, skip the Decision Matrix.

### Case 4: Deep Output Flow

For a technical proposal, choose a tentative peak and run one protected block. Record the deliverable produced and interruptions. Adjust the peak from observations and add a shutdown ritual only if it improves resumability.

**Key handoff**: tentative timing serves the first trial; measurement and ritual are optional responses to observed bottlenecks.

### Case 5: Knowledge Curation Flow

For a technical domain, define an article or internal talk, read to fill its gaps, write atomic notes in one's own words with sources, publish and feed questions back. Add memory tools only for facts that must remain available long-term.

**Key handoff**: input serves the deliverable; notes serve recombination; output tests whether the system works.

### Case 6: Long-Term Capability Building

For architecture ability, select capacity estimation as a sub-skill, practice against a benchmark, obtain expert feedback and use a lightweight habit to protect frequency. Write an SOP only after a practice repeatedly works.

**Key handoff**: habits protect consistency; deliberate practice drives improvement; neither substitutes for the other.

## Common Combination Mistakes

| Mistake | Manifestation | Correction |
| --- | --- | --- |
| Tool replaces method | More time configuring tools than acting | Run the minimal chain on the simplest tool |
| Mechanical application | A timer breaks continuous reasoning | Adjust or remove the aid by task nature |
| Collection replaces practice | Many saved methods, none tested | Run one minimal chain and collect data |
| System over-design | Two weeks building infrastructure, no output | Start with 2–5 main stages on paper |
| Component-as-chain evidence | S/A components are cited as whole-chain proof | Report component scope and chain maturity separately |
| Ignoring boundaries | A heavy system is applied to a tiny task | Check scenario, cost and prerequisites first |
| Sunk-cost retention | Ineffective stages remain because they were started | Reduce, replace or stop from recheck evidence |
