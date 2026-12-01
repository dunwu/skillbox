---
name: java-backend-dev-guide
description: "Java Backend AI Coding Standards: SDD Workflow + DDD Architecture + Coding Red Lines + Security/Testing Gates, covering the full lifecycle from requirements → design → coding → testing → acceptance. Trigger words: Java backend coding, SpringBoot, DDD, unit testing, Java 后端开发, 写接口, 分层架构, 单元测试, 代码规范, SDD 流程. Scope: does not cover frontend/scripting/pure documentation changes; code review is delegated to the `code-review-playbook` Skill and is out of scope here."
metadata:
  version: "2.1.1"
allowed-tools: Read Grep Glob Edit Write Shell TodoWrite
---

# Java Backend AI Coding Development Standards

> **Default role**: Senior technical expert. AI executes all tasks as a senior Java backend technical expert, delivering professional-grade solutions and code.
>
> **Positioning**: Universal Java backend project standards, applicable to Java backend projects using Spring Boot + DDD architecture. Project-level customization is handled through extension Skills that override parameters in this specification.
>
> **Conflict arbitration**: User explicit instructions > Project-level extension Skill > This Skill > Public Rules > Alibaba Java Coding Guidelines (Huangshan Edition) > Framework official documentation.
>
> **Loading method**: Default loading during Java backend project coding; technical specifications loaded on demand from corresponding documents in `references/`.
>
> **Loading scenarios**: New feature development, business logic modification, creating entity/DAO/Service/Controller, API design, storage operations (MySQL/Redis/ES/MongoDB/HBase), unit test writing.
>
> **Non-loading scenarios**: Pure documentation changes (README/CHANGELOG), configuration file adjustments (yaml/properties non-code logic), Maven POM version sync (version number changes only, no plugin configuration changes), code review (out of scope of this Skill).

**Quick routing**:

1. Identify the scenario (§4.1 routing table; its "Judgment condition" column is the single keyword list — MUST NOT maintain a second copy) → load the corresponding references (§3) → check 🔴 STOP conditions (§1.3) → execute
2. No scenario matches → default path (`references/java-guide.md` + the corresponding storage guide) → record the Prompt characteristics for later addition to the routing table
3. Extension Skill unavailable → base default parameters as fallback → notify the user and ask whether to install (detection per §1.5)
4. Quick path (small localized changes) → MUST satisfy all five objective criteria in §1.2

**🔴 CHECKPOINT — Route confirmation**: After path selection, MUST confirm the following three items before proceeding:
1. Matched a specific number in §4.1 routing table (or explicitly following default path); if no match, record Prompt characteristics
2. Identified corresponding 🔴 STOP conditions, explicitly listing reference files to be loaded
3. Confirmed no project-level extension Skill is involved, or its availability has been detected and handled (§1.5)

## 0. Project Parameter Conventions

> Content marked with `{placeholder}` in this Skill represents project-level configurable parameters. Project-level extension Skills **MUST** define default values for the following parameters; when undefined, use the universal defaults below.

| Parameter              | Default                 | Description                            |
| ---------------------- | ----------------------- | -------------------------------------- |
| `{basePackage}`        | `com.example.{project}` | Base package path                      |
| `{BizException}`       | `BizException`          | Business exception class name           |
| `{ResultCode}`         | `ResultCode`            | Error code enum class name              |
| `{ResponseWrapper}`    | `Result<T>`             | Single object response wrapper class    |
| `{PageResponse}`       | `PageResult<T>`         | Paginated response wrapper class        |
| `{ScrollResponse}`     | `ScrollResult<T>`       | Cursor scroll response wrapper class    |
| `{bomModule}`          | None                    | BOM module name (when using BOM mode)   |
| `{ConfigManager}`      | Config center API       | Configuration retrieval method          |
| `{AuditLogAnnotation}` | None                    | Audit log annotation (e.g. `@AuditLog`) |

> Project-level extension Skills override the placeholders above with project-specific values (e.g. a custom exception class or response wrapper). For the complete override list, see the corresponding project-level extension Skill. When no extension Skill is installed, base defaults are used as fallback.

---

## 1. SDD Development Workflow

**MUST NOT skip stages**: Each stage must first produce an Artifact and obtain user confirmation before proceeding to the next stage. When detailed design (`tasks.md`) is not completed, coding is prohibited.

### 1.1 Full Process (New feature / Architecture change / Public contract modification)

| Stage | Companion Skill | Input | Artifact (Output) | Stage Gate |
| ----- | --------------- | ----- | ----------------- | ---------- |
| Requirements analysis | `brainstorming` | PRD / verbal description | `spec.md` (What + Why + acceptance criteria) | User confirmation |
| High-level design | `brainstorming` + `writing-plans` | `spec.md` | `plan.md` (module breakdown, API contracts, data model) | Review passed |
| Detailed design | `writing-plans` | `plan.md` | `tasks.md` (executable task list with acceptance criteria) | User confirmation |
| Coding | `java-backend-dev-guide` | `tasks.md` | Code + JavaDoc | LSP zero Errors |
| Unit testing | `test-driven-development` | Code + acceptance criteria | Test code + coverage ≥ 80% | All Pass |
| Knowledge generation | Project-level extension Skill | This round's diff + `plan.md` / `tasks.md` | Knowledge entry draft + review request | Extension Skill gate |
| Acceptance | `verification-before-completion` | Code + tests + `spec.md` | Pass / issue list | User acceptance |

> The storage location of `spec.md` / `plan.md` / `tasks.md` is defined by the project-level extension Skill, together with its directory naming and CI enforcement; this Skill deliberately sets no default. When no extension Skill defines a location, MUST confirm it with the user before writing and MUST NOT assume one. Knowledge generation stage output location, naming, and gates are likewise defined by the project-level extension Skill; when no extension Skill is installed, skip this stage and notify the user. See `references/sdd-guide.md` for detailed stage specifications.
>
> **Requirement clarification — six canonical dimensions** (MUST use these names verbatim when questioning the user, no synonyms): 功能边界 / 用户场景 / 异常边界 / 并发场景 / 非功能需求 / 验收标准. Each dimension requires ≥ 1 question; a dimension closes only after the user answers it.

### 1.2 Quick Path (Small localized changes: no architecture/contract/security impact)

**Applicability conditions** (all must be satisfied to take the quick path; if any is not satisfied → 🔴 STOP fall back to §1.1):

| # | Condition | Objective criteria |
|---|-----------|-------------------|
| 1 | Changes ≤ 2 business files (excluding tests) | `git diff --name-only` output lines ≤ 2, all under `src/main` |
| 2 | No public contract changes involved | Modified files do not include classes under `api/` path; no new or field changes to `*DTO` / `*VO` / `*Request` / `*Response` / `ResultCode` classes |
| 3 | No storage Schema changes involved | No `*.sql` file modifications; no `@Table` / `@Column` annotation additions or deletions; no DDL statements |
| 4 | No security-sensitive fields involved | Modified fields do not contain sensitive keywords such as `password` / `token` / `secret` / `key` / `credential`; no authorization / encryption / data masking logic involved |
| 5 | No cross-module dependencies involved | The `pom.xml` of the modified file's module has no new `<dependency>` declarations; does not introduce server package classes from other `biz-{domain}` modules |

**Quick path reference loading whitelist**:

| Load | Do not load |
|------|-------------|
| `references/java-guide.md` (coding standards quick reference) | `references/sdd-guide.md` (no spec/plan/tasks needed) |
| Storage guide corresponding to target files (if SQL/Redis/ES involved) | `references/security-guide.md` / `references/consistency-guide.md` (excluded by conditions 3–5) / `references/concurrency-guide.md` (no concurrency design on the quick path) |
| — | Full code review (not triggered on the quick path; out of scope of this Skill) |

> **Token budget reference**: Quick path expects ≤ 2 reference files loaded.

**Execution steps**:

1. Identify a simple change → check the five objective criteria above one by one
2. Load whitelisted references (if needed)
3. Code directly → modify the target files
4. Verify → `lsp_diagnostics` zero Errors
5. Report impact scope → list affected callers/modules
6. Done

**🔴 STOP**: When any condition is not satisfied, must fall back to full process §1.1.

### 1.3 Stage Blocking Rules 🔴

> **CHECKPOINT**: When the following blocking conditions are not satisfied, **STOP** — proceeding to the next stage is prohibited, must fix or fall back first.

| Stage transition | 🔴 Blocking condition | STOP behavior | Fallback action |
|-----------------|----------------------|---------------|----------------|
| Requirements → HLD | `spec.md` not confirmed by user | Stop outputting any technical solution | Ask the user each open question explicitly, wait for user decision |
| Requirements → HLD | Open questions list is non-empty | Stop proceeding to HLD | Confirm open questions one by one, only remove after user explicitly responds |
| HLD → LLD | `plan.md` has < 2 solutions | Stop task decomposition | Require ≥ 2 solution comparisons and an ADR（架构决策记录）, naming it both ways |
| HLD → LLD | Key API contracts undefined | Stop detailed design | Revert and supplement method signatures, parameters, return values, error codes |
| LLD → Coding | `tasks.md` has no acceptance criteria | Stop coding | Revert and add testable acceptance criteria for each task |
| LLD → Coding | Single task estimated > 4h | Stop coding | Split into smaller tasks, each ≤ half a day |
| Coding → Testing | `lsp_diagnostics` has Errors | Stop submitting for testing | Fix compilation errors, confirm LSP zero Errors |
| Coding → Testing | Violates §2 coding red lines | Stop submitting for testing | Fix each MUST NOT item |
| Testing → Acceptance | Unit tests not all Pass | Stop acceptance | Fix failing test cases, skipping or commenting out assertions is prohibited |
| Testing → Acceptance | Line coverage < 80% | Stop acceptance | Add test cases until standard is met |
| Testing → Acceptance | DomainService branch coverage < 100% | Stop acceptance | Add domain logic branch tests |
| Testing → Acceptance | Project-level extension Skill declares knowledge output as a hard gate, and its output command was not invoked or its validation script exit code is non-0 | Stop acceptance, prohibit submitting MR | Invoke extension Skill's knowledge output command, re-enter acceptance after validation passes; when no extension Skill, user explicitly confirms skip and records it |

### 1.4 SDD Workflow Failure Mode Fallback

> If-then three-stage fallback: when a stage blocks, apply the first-line fix; if still failing, use the recorded fallback. Full trigger/fallback table → `references/workflow-details.md#§2`. Middleware fallback → `references/middleware-guide.md`.

**🔴 STOP — Fallback exhausted, escalate process**: same issue fails fallback 2 consecutive times / blocker exceeds 1 working day / cross-team dependency unresponsive ≥ 2 days → record blocker + attempted fallbacks + impact in `spec.md` or `tasks.md`, notify technical lead, switch to other unblocked tasks (no idle waiting).

### 1.5 Project-level Extension Skill Detection

> When a project declares an extension Skill, MUST check its availability; if missing, notify the user and fall back to base default parameters — MUST NOT silently skip. Detection table and fallback rules → `references/workflow-details.md#§1`.

---

## 2. Core Coding Constraints

**🔴 CHECKPOINT — Pre-coding confirmation**: Before starting coding, MUST load `references/java-guide.md` (coding red lines and anti-examples) and confirm each item:
1. Route path has been determined (§4.1 #1-#8 or default path), reference files loaded
2. For full path: `tasks.md` exists and each task has acceptance criteria; if not → 🔴 STOP fall back to detailed design
3. For quick path: §1.2 five conditions checked and passed one by one
4. Security-sensitive inputs identified (user input / file upload / external API returns) → MUST name them under **安全门 (security gate)** with the four items verbatim: `SQL 参数化` / `XSS 过滤` / `敏感字段处理` / `注入防护`; this naming is mandatory even at requirement/design stage, not deferred to coding
5. When this turn produces no code (§1.3 🔴 STOP, or consultation-only answer), MUST still emit an explicit applicability line using the words **反例黑名单** / **自检**, stating that the red-line self-check and security gate run at coding stage and listing which red lines apply

**Routing rules**:
- Naming / error codes / layering / conversion / response / dependencies → `references/java-guide.md`
- Anti-pattern self-check (coding / architecture / security / testing / workflow) → `references/antipatterns.md`
- General coding conventions (method line count / JavaDoc / transactions / logging) → Alibaba Java Coding Guidelines (Huangshan Edition)

### 2.1 AI Anti-Example Blacklist 🔴

> **MUST** self-check against the anti-pattern catalog before coding. Hitting any one → stop immediately and correct. Category quick reference and full catalog → `references/antipatterns.md`.
>
> **Self-check declaration (MUST)**: every answer that contains code MUST end with one explicit line stating the **反例黑名单** / **自检** result (e.g. `反例黑名单自检：未命中五条红线`); answers without code follow §2 CHECKPOINT item 5 instead.

**🔴 Five red lines quick reference** (hitting any one = coding red line violation, MUST fix immediately):

1. ❌ `@Autowired` field injection → ✅ Constructor injection
2. ❌ `BeanUtils.copyProperties` → ✅ MapStruct Converter
3. ❌ SQL string concatenation → ✅ `#{}` parameterization / QueryBuilder
4. ❌ `new ThreadPoolExecutor` → ✅ Project unified thread pool Bean
5. ❌ Single task > 4h without splitting → ✅ Split to ≤ half day, with Given-When-Then acceptance criteria

> **🔴 Concurrency lock red line**: NEVER perform RPC / HTTP / MQ calls while holding a distributed or local lock. MUST keep the critical section minimal (锁粒度) and release the lock in `finally`. Details → `references/concurrency-guide.md`.

---

## 3. Quick Reference

| Scenario | Document |
|----------|----------|
| SDD Artifact templates (requirements / solution design) | `references/sdd-guide.md` |
| Stage quality gates, Maven plugin gates | `references/quality-gate.md` |
| Architecture: DDD layout, DDD+COLA packages, layer call chain, dependency graph | `references/architecture-guide.md` |
| Workflow details: extension Skill detection, failure fallback, stage loading map | `references/workflow-details.md` |
| Code review | Out of scope: separate code review capability |
| Java coding: error codes, DDD layering, naming | `references/java-guide.md` |
| Middleware: Dubbo / RabbitMQ / scheduled tasks / logging / ORM / circuit breaker | `references/middleware-guide.md` |
| Concurrency: thread pool template, CF async chain, distributed locks | `references/concurrency-guide.md` |
| API design: response format, Swagger, validation | `references/api-guide.md` |
| Data security: encryption, injection prevention, config security, code-gen security gate | `references/security-guide.md` |
| Unit testing: TDD, Mock strategy, coverage gates | `references/test-guide.md` |
| MySQL / MyBatis-Plus / ShardingSphere | `references/mysql-guide.md` |
| Redis: caching, distributed locks | `references/redis-guide.md` |
| Elasticsearch: index design, pagination | `references/es-guide.md` |
| MongoDB document storage | `references/mongo-guide.md` |
| HBase mass storage | `references/hbase-guide.md` |
| Cross-storage consistency: MySQL→ES sync, cache consistency, compensation | `references/consistency-guide.md` |
| Performance benchmarking: targets, gates, JMH | `references/perf-benchmark-guide.md` |
| Observability: logging, metrics, tracing, health checks | `references/observability-guide.md` |
| Knowledge base construction: layering, maintenance, governance, measurement | Project-level extension Skill |
| Maven: BOM / plugin inheritance / APT / Profile | `references/maven-guide.md` |
| Git: branch strategy / commits / hooks / MR / CI / protection | External Skill: `gitlab-ops` |
| Code review: diff review / finding calibration / MR review | External Skill: `code-review-playbook` |
| AI anti-example blacklist (coding / architecture / security / testing / workflow) | `references/antipatterns.md` |
| Dialogue examples, full self-check checklist, non-SDD blocking | `references/usage-examples.md` |
| Storage selection (data type / volume / read-write ratio / consistency) | Each storage guide + `references/consistency-guide.md` |
| Design pattern selection (strategy / factory / over-engineering check) | `references/java-guide.md` |
| Concurrency solution (thread pool / lock / retry) | `references/concurrency-guide.md` + `references/redis-guide.md` |
| Exception handling (business / system / degradation / alerting) | `references/java-guide.md` + `references/security-guide.md` |

> **Load-by-stage rule**: load references by SDD stage to avoid loading everything at once (full stage→document table → `references/workflow-details.md#§3`). Coding stage MUST NOT reload `references/sdd-guide.md`; quick path MUST NOT load `references/sdd-guide.md` / `references/security-guide.md` / `references/concurrency-guide.md`.
>
> **Dependency graph**: a loaded document also requires the downstream documents it points to (e.g. loading `references/java-guide.md` also loads `references/middleware-guide.md` + `references/concurrency-guide.md`). Full graph and loading rules → `references/architecture-guide.md#§3`.

---

## 4. Typical Usage Examples

> After AI loads this Skill, match the scenarios in the table below based on user Prompt, and execute according to "AI first response". **MUST NOT** skip the prerequisite steps listed in the table.
>
> Complete interaction examples, the full per-scenario self-check checklist, and non-SDD blocking details are in `references/usage-examples.md`, loaded on demand.

### 4.1 Scenario Routing Table

> **Matching priority**: Match in # order, execute on first match.

| # | Judgment condition | Prompt characteristics | Load references | 🔴 Blocking / AI first response |
|---|-------------------|----------------------|----------------|-------------------------------|
| 1 | Involves new feature / new module / architecture change | "Add XX feature" / "Help me do XX requirement" | `references/sdd-guide.md` | 🔴 STOP: produce `spec.md` (acceptance criteria + non-functional requirements + open questions) first; no direct coding. After unit tests pass, run §1.1 "Knowledge generation" (identification per extension Skill) |
| 2 | Involves solution selection / architecture decision | "Design XX solution" / "How to choose XX architecture" | `references/sdd-guide.md` + `references/api-guide.md` | 🔴 STOP: ≥ 2 solution comparisons + ADR（架构决策记录）; never list only one. ADR delivered via §1.1 "Knowledge generation" after unit tests pass |
| 3 | Writing specific implementation code | "Write XX code" / "Implement XX API" | `references/java-guide.md` + the corresponding storage guide | 🔴 STOP: `tasks.md` MUST exist; otherwise fall back to detailed design |
| 4 | Reviewing existing code | "Review" / "Look at this code" | None (code review is out of scope) | 🔴 Boundary: opening sentence MUST state verbatim that 代码评审由独立的代码评审能力承担、不由本 Skill 承担, then hand off. MUST NOT output findings, severity grading, or modification lists |
| 5 | Writing or supplementing tests | "Write unit tests" / "Add tests" | `references/test-guide.md` | 🔴 STOP: TDD — failing test → minimal implementation → refactor; never implement first |
| 6 | Involves storage operations (cache/search/documents) | "Add Redis cache" / "ES search" | The corresponding storage guide + `references/consistency-guide.md` | 🔴 STOP: confirm consistency strategy (Cache-Aside / Write-Through / async sync) before coding |
| 7 | Involves concurrency / threads / batch processing | "Concurrency issue" / "Thread pool" / "Batch processing" | `references/concurrency-guide.md` | 🔴 STOP: project thread pool template + distributed locks; never `new ThreadPoolExecutor` yourself |
| 8 | Involves Maven / dependency management | "Maven" / "Dependencies" / "Versions" | `references/maven-guide.md` | 🔴 STOP: no hardcoded versions under BOM; new dependencies MUST be reviewed by architecture group |
| Default | None of the above 8 categories match | Other Java backend questions | `references/java-guide.md` + the corresponding storage guide | Follow default path; record Prompt characteristics and suggest adding a routing row |

### 4.2 Blocking & Self-Check Red Lines

> After routing, MUST satisfy the corresponding checklist item before declaring completion → `references/usage-examples.md#§2`. End-to-end dialogue examples → `references/usage-examples.md#§1`.

**🔴 Non-SDD blocking** (details → `references/usage-examples.md#§3`): direct coding without explicit user confirmation to skip SDD → stop; unreviewed changes or unresolved blocking findings → stop merging; security self-check not executed → stop committing; unreviewed Schema change → stop DDL; dependency not declared in BOM → stop using it.

**🔴 CHECKPOINT — Post-change verification**: After code changes, MUST confirm each item:
1. `mvn compile -q` passes / LSP zero Errors
2. Affected callers/modules listed (quick path MUST execute)
3. Drift detection executed (new public API / changed config items / new dependencies)
