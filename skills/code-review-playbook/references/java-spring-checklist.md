# Java / Spring Boot Checklist

> **Positioning**: L1 tech-stack specific—quick reference for high-frequency traps in the Java stack
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Load together with [dimensions.md](dimensions.md) during Java backend review

Beyond the universal dimensions, this is a quick reference of high-frequency Java-stack traps. Each item is organized as "check item → correct practice"; for sources see [Appendix A of SKILL.md](../SKILL.md#appendix-a-source-index).

| # | Check item | Correct practice |
| --- | --- | --- |
| J1 | `@Transactional` self-invocation within the same class (`this.method()` bypasses the proxy and the annotation is void) | Split into another bean, inject the self proxy, or switch to programmatic transactions |
| J2 | `@Transactional` missing `rollbackFor` | Only `RuntimeException` rolls back by default; declare it explicitly when checked exceptions must roll back |
| J3 | `@Transactional` on a non-public method | The Spring AOP proxy does not apply; the transaction is effectively void |
| J4 | RPC / HTTP calls made inside a transactional method | Long transactions holding locks + external timeouts exhausting the connection pool; move external calls outside the transaction boundary |
| J5 | `Executors.newFixedThreadPool` / `newCachedThreadPool` | Unbounded queues carry OOM risk; use explicit `new ThreadPoolExecutor(...)` with a queue limit and rejection policy (Alibaba manual 【强制】) |
| J6 | Thread pool held in a `static` field with no `shutdown` | Define lifecycle ownership and a shutdown hook |
| J7 | `static SimpleDateFormat` | Not thread-safe; use `DateTimeFormatter` (thread-safe) or wrap in `ThreadLocal` |
| J8 | Money as `double` / `float`, or `new BigDecimal(0.1)` | Always use `BigDecimal` for money, constructed from a string (`new BigDecimal("0.1")`) |
| J9 | `BigDecimal` equality via `equals` | `equals` compares scale too (`1.0` ≠ `1.00`); use `compareTo == 0` |
| J10 | Comparing wrapper types with `==` | Use `equals` for `Integer` / `Long`; check for null before comparing with a literal (unboxing NPE) |
| J11 | `add` / `remove` after `Arrays.asList` | Returns a fixed-size view and throws `UnsupportedOperationException`; wrap it in `new ArrayList<>(...)` |
| J12 | IO / connections not closed | try-with-resources |
| J13 | Overriding `equals` without `hashCode` | Guaranteed to break `HashMap` / `HashSet`; override them as a pair |
| J14 | String concatenation in log statements | Use placeholders: `log.info("orderId: {}", id)`; the exception object goes last without a placeholder |
| J15 | MyBatis-Plus `selectList(null)` loading everything then filtering in memory | Push conditions down to SQL with a wrapper (`LambdaQueryWrapper`); select only the needed columns |
| J16 | MyBatis `${}` concatenating user input | SQL injection; always use `#{}` precompiled parameters for user input |
| J17 | Per-row `insert` / `update` inside a loop | Use batch APIs (`saveBatch` / `insertBatch` / foreach batch) |
| J18 | fastjson autotype / deserializing untrusted JSON | Disable autotype or use an explicit allowlist; use strongly typed DTOs for sensitive structures |
| J19 | `catch (Exception e)` followed only by `log`—no rethrow, no handling | Define the strategy explicitly: recover, retry, or rethrow; logs must carry context and stack trace |
| J20 | `@Async` self-invocation within the same class | Same as `@Transactional`: the proxy is bypassed |
| J21 | `@Value` injected into a static field | Does not take effect; use an instance field or setter injection |
| J22 | Returning a mutable static collection | Return `Collections.unmodifiableXxx` or `List.of` / `Map.of` |
| J23 | `Optional` used for fields / method parameters | Optional is for return-value semantics only |
| J24 | Nested Streams / `Collectors.toMap` without a merge function | A key collision throws `IllegalStateException`; declare the merge strategy explicitly |
