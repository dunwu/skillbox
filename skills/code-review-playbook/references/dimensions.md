# Dimension Review Manual

> **Positioning**: L1 dimension reference—expanded definition, rationale (with source) and checkpoints for each review dimension
> **Dimension list**: the canonical name list and `category` enum are defined once in [prompt-core.md](prompt-core.md) §1.3 / §1.6; this manual expands them and never restates the list
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Load together with [prompt-core.md](prompt-core.md) during deep review; prompt-core.md already contains one-line core questions for the 12 dimensions, and this manual expands on each of them.

---

## Dimension 1: Correctness and Business Logic (正确性与业务逻辑)

**Definition**: Whether the code behavior matches the intent of the change and the business rules.

**Why it matters**: The primary duty of review. Design can be refactored later; a wrong merge into production is an incident. (Google, "How to do a code review": what reviewers should care about most is "does this CL do what it claims to do".)

**Checkpoints**:

- Boundary conditions: empty collections, null, 0, negative values, maximum values, first/last elements.
- Boolean and comparison logic: missed negation, short-circuit side effects, `==` vs `equals`.
- Numerics: int overflow, unboxing NPE on `Long`/`Integer`, direct floating-point comparison (money must use `BigDecimal`).
- Time: time zones, day/month boundary crossing, date-string parse format mismatch.
- Collections: modification during iteration, `subList` view semantics, fixed-size `Arrays.asList`.
- State machine: whether state transitions cover all legal/illegal paths; a missing state is a missing branch.
- Idempotency (幂等): whether duplicate submissions, retries or concurrent triggers produce duplicate side effects.
- Branch completeness: `else` fallback, `switch` missing `default`.
- Whether the implementation of business rules matches the commit message / requirement description (the "mismatch" that is easiest to miss).

## Dimension 2: Design and Architecture (设计与架构)

**Definition**: Whether the change lands in the right layer and module, and follows the system's existing architecture patterns.

**Why it matters**: One misplaced piece of code begets ten copycats. (Google: review should care about the CL's "big picture"—whether this code makes sense in the system.)

**Checkpoints**:

- Layering: the web layer only does protocol conversion, the service layer orchestrates, domain logic belongs to the engine/domain layer—no layer skipping.
- Single responsibility: a class/method does one thing; a method whose comment needs "and" to describe clearly is a signal to split.
- Dependency direction: no reverse dependencies (lower layers must not depend on upper layers), no reaching across modules (reuse via interfaces, not copying).
- Abstraction: reuse existing abstractions first; abstracting early for a single implementation is over-design (YAGNI).
- Open-closed: for changes solvable by extension, evaluate whether that is better; for hard-coding solvable by configuration, evaluate whether that is better.
- Module boundaries: whether the "zero code coupling" agreements explicitly defined in the repository (e.g. independent modules must not depend on each other) are violated.
- Change granularity: unrelated changes mixed into the same commit (refactoring + feature + formatting) should be split.

## Dimension 3: Security (安全)

**Definition**: Whether the change introduces an exploitable vulnerability or exposes sensitive information.

**Why it matters**: The cost of fixing a security defect grows exponentially once it is live, and a single leak is irreversible. (OWASP Top 10 is the industry baseline.)

**Checkpoints** (mapped to OWASP Top 10):

- Injection: SQL concatenation (`${}` vs `#{}`), command concatenation, LDAP / XPath injection.
- XSS: `v-html` / `innerHTML` rendering unsanitized content (including data of questionable trust from the backend).
- Sensitive information: hard-coded keys/passwords/tokens; passwords written to logs; credentials in exception messages; tokens passed in URL query strings.
- Authorization bypass (越权): horizontal (user A reads user B's data) and vertical (a low-privilege caller invokes a high-privilege API); whether new endpoints fall under the authorization system.
- Deserialization: fastjson autotype, native Java deserialization, JSON structures from untrusted sources.
- SSRF: server-side requests to user-controlled URLs.
- Cryptography: weak hashes for passwords, hard-coded salt/IV, insecure randomness (`Random` vs `SecureRandom`).
- Configuration: relaxed CORS, CSRF protection bypassed, debug endpoints exposed.
- File upload: type validation, path traversal, size limits.

## Dimension 4: Performance (性能)

**Definition**: Whether the change introduces a perceptible performance regression (latency, throughput, resource usage).

**Why it matters**: Performance problems are hard to trace and attribute after merge; major companies front-load performance red lines into the review stage.

**Checkpoints**:

- N+1: DB queries / external service calls / per-row DML inside loops.
- Full loading: filtering in memory after `selectList(null)` (conditions should be pushed down to SQL).
- Complexity: nested loops O(n²), nested Streams, multiple traversals of large collections.
- Caching: hot data missing a cache, invalidation strategy, penetration/avalanche protection.
- Pagination: deep-pagination offset degradation (switch to cursors or deferred joins).
- Lock granularity: long transactions holding locks, `synchronized` wrapping IO.
- Memory: loading large files at once / unbounded queues / unbounded collection growth.
- Frontend: first-screen bundle size, unnecessary re-renders, long lists without virtualization.

## Dimension 5: Concurrency and Thread Safety (并发与线程安全)

**Definition**: Correctness under multi-threaded / multi-instance deployment.

**Why it matters**: Concurrency defects are hard to reproduce, hard to locate, and sporadic in production—one of the highest-risk defect categories. (The Alibaba Java manual ranks concurrency handling as the chapter with the highest density of mandatory clauses.)

**Checkpoints**:

- Shared mutable state: `static SimpleDateFormat`, non-thread-safe collections (`HashMap`) used as caches.
- Thread pools: the `Executors` convenience methods are forbidden (unbounded queues → OOM risk); use explicit `ThreadPoolExecutor` with a rejection policy; pool lifecycle (shutdown).
- ThreadLocal: missing `remove` in thread-pool scenarios causes data bleed between tasks.
- Locks: choice of lock object, the four deadlock conditions, `volatile` in double-checked locking.
- Async: `CompletableFuture` exception propagation, side effects the main flow does not wait for.
- Distributed: shared-data races under multi-instance deployment (needs distributed locks / DB optimistic locks / unique-key constraints as a fallback).
- The semantic trap of `InheritableThreadLocal` with thread pools (thread reuse leads to stale inheritance).

## Dimension 6: Error Handling and Fault Tolerance (错误处理与容错)

**Definition**: Whether failure-path behavior is explicit, observable and recoverable.

**Why it matters**: A system's reliability is defined by its behavior under exceptions; a swallowed exception = an unattributable failure.

**Checkpoints**:

- Swallowed exceptions: empty catch blocks, logging one line and continuing, `e.printStackTrace()`.
- Catch scope: `catch (Exception)` too broad, masking specific exceptions; catch ordering.
- Exception information: whether the message contains locating context (primary key, parameters); whether the original cause is preserved (`throw new X(msg, e)`).
- Log levels: ERROR abuse (logging ignorable warnings as ERROR pollutes the alerting system), WARN/INFO semantics.
- Resource cleanup: IO/connections with `try-with-resources`; throwing again from `finally`.
- Timeouts and retries: external calls without timeouts, unbounded retries, retry storms, the idempotency precondition for retries.
- Degradation and circuit breaking (降级与熔断): failure of weak dependencies must not drag down the main path; whether fallback values are reasonable.
- Transaction rollback: `rollbackFor` configuration, exception types matching rollback semantics.

## Dimension 7: Data and Storage (数据与存储)

**Definition**: Correctness and evolution compatibility of the data model and data access.

**Why it matters**: Schema is the hardest change to roll back—a released database can only move forward.

**Checkpoints**:

- Forward compatibility (red-line level): new columns must be nullable or have a DEFAULT (never add NOT NULL without a default to an existing table); no dropping columns, no renaming columns; types may only be widened, never narrowed; enum values may only be appended, never reused with new meanings.
- expand-contract: when a column really must be dropped, do it in two steps—first release stops reads/writes, then DROP in the next iteration.
- Seed data: idempotent (`INSERT IGNORE` / `ON DUPLICATE KEY UPDATE`).
- Dual-track sync: the final structure produced by the full build script and by the incremental migration must be identical.
- Indexes: query conditions matching indexes, leftmost prefix of composite indexes, selectivity, confirming no duplicate data before adding UNIQUE.
- Queries: no `select *`, deep pagination, huge transactions, batch writes as per-row loops.
- Optimistic locking: version-conditioned updates to prevent concurrent overwrite.
- Soft delete: queries missing the `is_deleted` filter.
- Large-table changes: risk assessment of ALTER table locks and execution during off-peak hours.

## Dimension 8: Test Quality (测试质量)

**Definition**: Whether the change has sufficient and effective test coverage.

**Why it matters**: Untested code = unfinished code; tests are regression insurance and documentation of intent. (Google: treat tests on equal footing with code.)

**Checkpoints**:

- Coverage: core branches (including exception branches), whether the state-transition matrix is covered; whether new public methods have direct tests.
- Assertion quality: asserting only "does not throw" is not a test; assert concrete values instead of notNull.
- Isolation: no dependence on execution order or real external state; mock boundaries (mock IO, do not mock domain logic).
- Negative cases: illegal input, permission denial, concurrent-conflict scenarios.
- Data construction: test data carries business meaning (realistic), not filler.
- Regression protection: whether existing tests were deleted / commented out / had assertions loosened—deleting tests is more alarming than missing tests.
- Contracts: whether caller adaptations are verified when an interface changes.

## Dimension 9: Readability and Maintainability (可读性与可维护性)

**Definition**: Whether a maintainer six months from now can quickly understand this code.

**Why it matters**: Code is read far more often than it is written; maintainability dominates long-term cost.

**Checkpoints**:

- Naming: names convey meaning; domain terminology is consistent (one concept, one word).
- Length and complexity: single method recommended ≤80 lines, cyclomatic complexity recommended ≤10, nesting ≤3 levels.
- Magic values (魔法值): must be named constants or enums (Alibaba manual 【强制】).
- Duplication: blocks copy-pasted beyond 10 lines should be extracted.
- Comments: complex logic comments explain why, not what; public APIs have contract documentation; a comment inconsistent with the code is worse than none.
- Expression density: a line doing too much (nested ternaries, assignment + condition + side effect).

## Dimension 10: Convention and Consistency (规范与一致性)

**Definition**: Consistency with the codebase's existing conventions.

**Why it matters**: Consistency lowers cognitive load—conventions are a collective contract, not personal taste. (Google: consistency with the codebase's overall style takes priority over personal preference.)

**Checkpoints**:

- Existing wrappers: whether response wrappers (e.g. unified Result/R), business exception hierarchies (e.g. BizException + global handler), entity base classes, etc. are followed rather than bypassed.
- Naming style: consistent with existing repository naming; no new styles introduced (mixing camelCase/snake_case).
- Directory placement: files placed in the right package / module / layer directory.
- Enums and constants: reuse existing definitions; do not duplicate synonymous constants.
- Configuration: names and grouping follow the existing prefix convention, with defaults and descriptions.
- i18n and copy: conventions for error messages and log text.

## Dimension 11: Dependencies and Build (依赖与构建)

**Definition**: Correctness of dependency changes and build configuration.

**Why it matters**: Dependencies are global—a version change anywhere takes effect everywhere; transitive dependency conflicts are the classic "works locally, blows up in production".

**Checkpoints**:

- Version source: versions should be managed centrally by BOM / dependencyManagement; submodules hard-coding versions bypass that control.
- Scope: test dependencies leaking into compile; missing provided causing fat-jar bloat.
- Transitive conflicts: newly added dependencies forcing down versions required by existing libraries (verify with the dependency tree first; compilation passing is not enough).
- Overlapping functionality: a second library for the same capability (two JSON libraries, two HTTP clients).
- Size: pulling a heavyweight dependency in for a tiny feature.
- SNAPSHOT: production builds containing SNAPSHOT dependencies (non-reproducible builds).
- Frontend: lockfile updated together with source; build artifacts consistent with source before committing.

## Dimension 12: Observability and Documentation (可观测性与文档)

**Definition**: Whether you can see it after launch, locate it when something goes wrong, and whether consumers can understand it.

**Why it matters**: Launch is the beginning of operations, not the end (the idea behind Amazon's Operational Readiness Review, ORR).

**Checkpoints**:

- Logs: critical paths log with context (traceId / business primary key); scan/batch jobs log start, end and counts.
- Metrics: core business metrics exposed (success rate, latency, backlog).
- Alerting: failures are alertable and thresholds are reasonable.
- Documentation: public API Javadoc / OpenAPI kept in sync; configuration descriptions; architecture docs updated.
- Interface comments: documentation updated when behavior changes (comments inconsistent with code are a negative asset).
