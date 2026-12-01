# Workflow Details

> On-demand reference for `java-backend-dev-guide`. Load it when a project declares a project-level extension Skill, when an SDD stage is blocked, or when deciding which reference to load at a given stage.
>
> Routing and red lines in `SKILL.md` remain authoritative. If this file conflicts with `SKILL.md`, `SKILL.md` wins.

## 1. Project-level Extension Skill Detection

> When a project declares a project-level extension Skill, MUST check whether it is available:

| Project characteristic | Detection method | Extension Skill | Behavior when unavailable |
|----------------------|-----------------|----------------|--------------------------|
| Project declares an extension Skill | Extension Skill declared in project config, or a distinctive base package / BOM module indicates a project-level extension | Corresponding extension Skill | Notify user of missing Skill, ask whether to install; use base default parameters as fallback to continue |

**Fallback rules**: When extension Skill is unavailable, MUST use base default parameters to complete the current task, MUST NOT silently skip without notifying the user.

## 2. SDD Workflow Failure Mode Fallback

> **If-then three-stage fallback**: When SDD stages encounter blockers, handle according to the following paths.

| Trigger condition | First-line fix | Still failing fallback |
|------------------|---------------|----------------------|
| Requirements analysis stage: user cannot confirm open questions (business side absent / decision delayed) | Record as "pending confirmation", annotate assumptions in spec.md, continue advancing | Degrade to quick path, implement minimum viable product (MVP) first, supplement in subsequent iterations |
| HLD stage: cannot find ≥ 2 feasible solutions (technical constraints too strong) | Record single-solution ADR, explain why no other choices, annotate risk points | Invite the architecture group to step in and review, pause current task until guidance is received |
| LLD stage: task decomposition still > 4h (high complexity) | Further decompose subtasks, identify parallelizable parts, annotate dependencies | Escalate to technical challenge, create Spike Task for dedicated research, not counted in normal development time |
| Coding stage: LSP keeps reporting errors and cause cannot be identified (dependency conflict / environment issue) | Clean Maven local repository (`mvn dependency:purge-local-repository`), rebuild | Fall back to last stable commit, create new branch to reapply changes, isolate the issue |
| Unit test coverage cannot reach 80% (legacy code / third-party dependencies hard to Mock) | Identify untestable code segments, request exemption (must state the reason when submitting for review) | Lower gate to 70%, but MUST supplement integration tests covering core paths |
| Cross-module dependency conflict (module A upgrading DTO causes module B compilation failure) | Revert module A's changes, uniformly coordinate versions at the BOM layer, notify module B Owner to sync upgrade | Create cross-module upgrade Epic, each module Owner adapts in parallel then unified integration verification |
| Third-party API integration failure (API docs missing / sandbox unavailable / auth timeout) | Define Anti-Corruption Layer interface, decouple third-party dependency with Mock implementation | Pause integration, create Spike Task to research alternatives, invite architecture group review |
| `references/` file loading failure (path does not exist / insufficient permissions) | Try loading other available guide on the same topic; if no alternative, continue with baseline knowledge but MUST annotate "⚠️ reference missing" | Notify user of reference file missing, record in spec.md risk items, pause coding on that topic |
| §4.1 routing table: all 8 scenario categories do not match (user Prompt characteristics cannot be classified) | Follow default path: load `references/java-guide.md` + corresponding storage guide to continue | Record unmatched Prompt characteristics in spec.md, suggest user supplement routing table |
| Coding stage: design defect discovered (tasks.md missed key scenarios, impact > 3 files) | 🔴 STOP coding, assess impact scope; if impact ≤ 3 files, supplement in current task and update tasks.md | Impact > 3 files → fall back to HLD stage, update plan.md, re-decompose tasks |

> For middleware-related fallback (MapStruct / Dubbo / Redis etc.), see `references/middleware-guide.md`.

**🔴 STOP — Fallback exhausted, escalate process**:

When any of the following conditions are met, MUST stop coding and escalate:
- Same issue fails fallback 2 consecutive times
- Blocker exceeds 1 working day with no progress
- Cross-team dependency involved (other module Owner unresponsive ≥ 2 days)

Escalation steps:
1. Record in `spec.md` or `tasks.md`: blocker cause + attempted fallbacks + impact scope
2. Notify technical lead (with link to above record)
3. Switch to other unblocked tasks, prohibit idle waiting

## 3. SDD Stage → Reference Loading Mapping

> Load corresponding references by SDD stage, avoid loading all at once.

| SDD Stage | Must load | Load as needed | Prohibited from loading |
|-----------|-----------|---------------|----------------------|
| Requirements analysis | `references/sdd-guide.md` | — | Coding detail docs (java-guide / storage guides) |
| HLD | `references/sdd-guide.md` + `references/api-guide.md` | Storage guides (based on technology selection decisions) | Coding detail docs |
| LLD | `references/sdd-guide.md` + `references/api-guide.md` | Storage guides + `references/quality-gate.md` | — |
| Coding | `references/java-guide.md` + the corresponding storage guide | `references/middleware-guide.md` (if middleware involved) | `references/sdd-guide.md` (design already completed) |
| Unit testing | `references/test-guide.md` | `references/quality-gate.md` (coverage gates) | Coding detail docs |
| Acceptance | `references/quality-gate.md` | `references/security-guide.md` (security-related changes) | — |
| Code review | Out of scope (this Skill owns no review reference) | — | — |
| Quick path | `references/java-guide.md` | The corresponding storage guide (if involved) | `references/sdd-guide.md` / `references/security-guide.md` / `references/concurrency-guide.md` |
