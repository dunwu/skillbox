# Provenance and Synchronization

## Upstream Source

- **Source document (maintenance metadata only)**: `D:\Code\My\Learning\waterdrop\docs\96.工作\法\方法论.md`
- **Last synchronized**: 2026-12-01.
- **Runtime rule**: the Skill is self-contained. Do not read the source document while answering a user; this path is used only during maintenance.
- **Scope of synchronization**: the upstream contributes 21 detailed methods, 3 original combination hypotheses and 3 cases. The Skill adds 30 methods, 4 combination hypotheses and 3 cases.

## Inherited Methods: 21

| Upstream method | Skill method |
| --- | --- |
| 时间管理-四象限原则 | Time Management — Eisenhower Matrix (Four Quadrants) |
| 时间管理-番茄工作法 | Pomodoro Technique |
| PDCA | PDCA |
| SMART 原则 | SMART Criteria |
| 二八原则 | Pareto Principle (80/20) |
| 事前验尸 | Pre-mortem |
| 决策矩阵 | Decision Matrix |
| 复盘 / AAR | After-Action Review (AAR) |
| 费曼学习法 | Feynman Technique |
| 间隔重复法 | Spaced Repetition |
| 主动回忆法 | Active Recall |
| 刻意练习 | Deliberate Practice |
| 交错练习 | Interleaved Practice |
| 反馈 | Feedback |
| 康奈尔笔记法 | Cornell Notes |
| 双编码记忆法 | Dual Coding |
| 主动学习金字塔 | Learning Pyramid |
| 5W2H | 5W2H |
| STAR | STAR |
| 思维导图法 | Mind Mapping |
| SWOT 分析法 | SWOT Analysis |

## Skill Extensions: 30

- **Execution (8)**: Time Blocking; Deep Work; Energy Management; GTD (Getting Things Done); Top-Three Tasks / Eat the Frog; Lyubishchev Time Tracking; Atomic Habits / Tiny Habits; Personal SOP.
- **Learning (10)**: SQ3R Reading Method; Syntopical Reading; Zettelkasten (Slip-box) Method; Output-Driven Input; Method of Loci (Memory Palace); Simon Method; Knowledge Tree / Networked Learning; Action Learning; Second Brain / PARA; Flow.
- **Thinking (12)**: Structured Thinking; Pyramid Principle; MECE; SCQA; 5 Whys; Systems Thinking; First Principles; Sky–Rain–Umbrella; Golden Circle (Why-How-What); Six Thinking Hats; Analysis Framework Library; Antifragility / Barbell Strategy.

## Combination Hypotheses

- **Inherited (3)**: Daily Execution; Learning a New Field; Complex Project.
- **Skill extensions (4)**: Deep Output; Knowledge Curation; Problem Solving; Long-Term Capability.
- The authoritative runtime cards are in [combination-chains.md](combination-chains.md). Component evidence and whole-chain maturity are maintained separately.
- **M1 single-source rule**: A single curated source can qualify a chain as M1, because M1 means only "traceable practice recommendation". A single curated source does not imply source independence and does not show that the chain works. Real-use trials are recorded in [m1-trial-log.md](m1-trial-log.md); with no recorded trial, every chain stays M0/M1.

## Intentional Differences

1. The Skill translates and reorganizes the upstream content for diagnosis, coaching and training; it is not a line-by-line copy.
2. The Skill adds quick-reference entries, evidence-scope fields, seven combination cards, six illustrative cases and eight coaching scripts.
3. Both versions use 2–5 main stages and put option comparison before a pre-mortem on the selected option.
4. The upstream remains a curated Chinese practice document; the Skill carries the operational routing, turn-by-turn gates and regression artifacts.
5. Research claims are not expanded during synchronization. A missing citation remains missing rather than being filled with a plausible-looking source.

## Synchronization Procedure

1. Read the upstream during maintenance and compare the 21-method and 3-chain mappings above.
2. Update the downstream method sections or combination cards without changing the totals silently.
3. Record intentional differences instead of forcing cosmetic identity.
4. Run `python scripts/validate.py` from the Skill directory.
5. Update the synchronization date only after the static checks pass; separately record any real-world evidence used to change chain maturity.
