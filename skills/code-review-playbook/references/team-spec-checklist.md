# Team Specification Checklist

> **Positioning**: L1 team-specific—mandatory team binding items (团队强制绑定项) migrated from the team development spec and its project-level extension (`java-backend-dev-guide`), expressed as review-side checks
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: When reviewing repositories that have a mandatory team spec, load together with [dimensions.md](dimensions.md) and [java-spring-checklist.md](java-spring-checklist.md)

This checklist lists only **mandatory team binding items (团队强制绑定项)**. Universal Java traps are in java-spring-checklist.md (J1–J24); dimension definitions and universal checkpoints are in dimensions.md and are not repeated here. The spec's own documentation (java-guide / security-guide / test-guide / antipatterns) is the authority on interpretation; this checklist is the review-side cross-reference.

Once a hit is confirmed, map it to the corresponding dimension and grade it per the four-level severity in [prompt-core.md](prompt-core.md): team-spec violations fall under the "规范 (Convention)" dimension, and are escalated to BLOCKER / MAJOR according to the consequence when they cause financial loss (资损) / security issues / production unavailability.

---

## 1. Mandatory Checks

| # | Check item | Correct practice (team binding) | Dimension |
| --- | --- | --- | --- |
| T1 | Layer skipping: a Controller talks to a DAO directly, or an ApplicationService / DomainService depends directly on a DAO class | Call chain is one-way Controller → ApplicationService → DomainService → Repository interface; DAOs are injected only inside RepositoryImpl (anti-corruption layer) | 设计 (Design) |
| T2 | Controller exposes a DO | Convert DO → DTO → VO before returning | 设计 (Design) |
| T3 | Circular dependencies, or direct dependencies across storage modules | Isolate via interfaces; no reaching across modules | 设计 (Design) |
| T4 | Naming suffix not matching the team convention | DO / DTO / VO / CMD / QRY / Dao / Repository | 规范 (Convention) |
| T5 | Using `BeanUtils.copyProperties` for object conversion | MapStruct `@Mapper` + `INSTANCE` | 规范 (Convention) |
| T6 | Converter annotated with `@Mapper(componentModel = "spring")` | `@Mapper` + a static `INSTANCE` | 规范 (Convention) |
| T7 | Unit test `@Mock`s a Converter | Use the real `INSTANCE` | 测试 (Testing) |
| T8 | Returning a bare `Map` or a self-made response body | `DataResult<T>` / `PageResult<T>` / `ScrollResult<T>` | 规范 (Convention) |
| T9 | Error-code naming not following the all-uppercase `{DOMAIN}_{ACTION_RESULT}` format | Constants in the domain result-code interface, e.g. `ContentResultCode.ARTICLE_SAVE_FAILED` | 规范 (Convention) |
| T10 | Error codes defined privately inside a business module | Define them in the shared domain result-code interfaces of the platform core module (AuthorResultCode / ContentResultCode / SystemResultCode / CommonResultCode) | 规范 (Convention) |
| T11 | Silently swallowing exceptions after `catch` | Rethrow, or log + rethrow preserving the cause | 错误处理 (Error Handling) |
| T12 | Throwing bare `RuntimeException` | The unified business exception type `UnifiedException(ResultCode.XXX)`; with a cause, `UnifiedException(e, ResultCode.XXX)` (cause first) | 错误处理 (Error Handling) |
| T13 | `@Transactional` on layers other than Service | Annotate Service methods only | 数据 (Data) |
| T14 | RPC / HTTP calls inside a transaction | Move external calls outside the transaction boundary (same as J4) | 数据 (Data) |
| T15 | Huge transactions: non-core logic wrapped in a transaction | Move non-core logic out of the transaction | 数据 (Data) |
| T16 | Plaintext keys, tokens or passwords in source / config / logs | Centralized config/secret management + HSM; mask in logs | 安全 (Security) |
| T17 | Fields at security level S3 or above stored unencrypted | Encrypted storage via HSM | 安全 (Security) |
| T18 | mapper.xml concatenating user input with `${}` | `#{}` parameter binding (same as J16) | 安全 (Security) |
| T19 | Write-operation endpoints missing the audit annotation | `@ApiAccessLog` (may be omitted for internal non-HTTP entry points) | 可观测性 (Observability) |
| T20 | Core branches with no corresponding unit test | Add tests for core branches (including exception branches) | 测试 (Testing) |
| T21 | Assertions commented out, or failed cases skipped with `@Disabled` | Fix the root cause; skipping is forbidden | 测试 (Testing) |
| T22 | Mocking at too coarse a granularity: the ApplicationService / DomainService layer is mocked | Mock only external boundaries; test the domain layer with real logic | 测试 (Testing) |
| T23 | `@Autowired` field injection | Constructor injection | 规范 (Convention) |
| T24 | Business code creating its own thread pool without MDC propagation | Use the project's unified pool bean; call `setTaskDecorator(new MdcTaskDecorator())` before `initialize()` | 并发 (Concurrency) |

Storage / middleware-specific anti-patterns (the development spec's storage blacklist and the general anti-pattern blacklist) are defined in the development spec's `antipatterns.md`; cross-reference them on demand during review—they are not duplicated here.

---

## 2. Mandatory Human Checks (人工必查项)

The following dimensions depend on human business judgment; AI conclusions are for reference only, and an AI pass MUST NOT replace human confirmation:

| Dimension | What must be checked |
| --- | --- |
| Business logic correctness | Whether the implementation matches every acceptance criterion in `spec.md` |
| Boundary and exception scenarios | Whether empty input, concurrency, over-limit and third-party timeouts are handled |
| Data consistency | Whether multi-store writes have transactions or compensation; whether cache and DB may diverge |
| Performance risk | N+1 queries, IO inside loops, large-object serialization, full scans on unindexed large tables |
| Observability | Whether key operations are logged; whether exceptions are traceable; whether metrics are reported |
| Maintainability | Whether magic values (魔法值) are extracted into constants; whether complex logic has comments explaining intent |
