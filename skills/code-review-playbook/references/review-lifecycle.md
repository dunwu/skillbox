# Review Lifecycle and Feedback Handling

> **Positioning**: L1 process contract—when to trigger a review, how feedback is closed item by item, and how this hands off to the development-spec gate
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Before preparing an MR submission, when receiving review feedback, or for the pre-merge re-check

For severity definitions and the grading tree see [prompt-core.md](prompt-core.md) §1.4; this file only defines the disposition loop and does not introduce a separate severity scale.

---

## 1. Trigger Points

| Scenario | Action |
| --- | --- |
| Coding done, preparing to submit an MR | Trigger this Skill's review (companion process Skill: `requesting-code-review`), then submit after getting the verdict |
| Review feedback received, preparing to make changes | Handle item by item per §3 (companion process Skill: `receiving-code-review`) |
| Review passed, preparing to merge | Confirm there are no unfixed BLOCKER / MAJOR items and that the development-spec stage gate has passed |

🔴 Changes involving public contracts, storage schemas or security MUST NOT be merged without review.

Scenarios that do not require a full review are determined by the development spec's fast path; this Skill does not redefine those conditions.

---

## 2. Disposition Requirements

| Level | Disposition requirement |
| --- | --- |
| BLOCKER / MAJOR | Fix within this MR and re-review; no bypassing. The fix comment MUST include the fix commit hash |
| MINOR | Recommended to fix in this MR while you are at it; if not fixed, MUST reply with the reason—never close without a response |
| INFO | May be handled in a later iteration; if not handled, MUST state the reason |

---

## 3. Feedback Handling Rules

1. **Respond item by item**: MUST NOT close in bulk; every finding must get an explicit response.
2. **BLOCKER / MAJOR**: after fixing, include the fix commit hash in the comment.
3. **MINOR**: if accepted, change the code and reply; if declined, MUST give a technical reason—replying only "收到" is not acceptable.
4. **INFO**: reply "已处理" after handling; if you decide not to handle it, state the reason.
5. **Disputes**: discuss in the comment thread; MUST NOT go around the review process via private chat and merge directly.
6. **Re-review state**: a follow-up review MUST report every prior finding with `status` (`FIXED` / `STILL_OPEN` / `WAIVED`) matched by its stable `fingerprint` (prompt-core §1.6). `FIXED` needs the fix commit hash; `STILL_OPEN` follows §2; `WAIVED` requires a written technical reason and approver and is allowed only for MINOR / INFO. No prior fingerprint may silently disappear.

---

## 4. Hand-off with the Development-Spec Gate

Review capability belongs solely to this Skill. The stage gates in the development guide Skills (`java-backend-dev-guide` and its project-level extension) only reference this Skill's verdict and carry no review mechanism of their own:

| Hand-off point | Criterion |
| --- | --- |
| Coding → unit testing | Self-check against [team-spec-checklist.md](team-spec-checklist.md); MUST fix any hits before submitting for testing; self-check does not replace MR review |
| Acceptance → merge | `verdict` is not `REQUEST_CHANGES`, and all BLOCKER / MAJOR items are fixed and re-reviewed |
