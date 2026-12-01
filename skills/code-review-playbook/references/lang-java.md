# Java Language-Level Review Rules

> **Positioning**: L1 language-level reference—Java-specific bug patterns, concurrency traps, performance anti-patterns
> **Source**: [SKILL.md](../SKILL.md) | Based on the open-code-review java rule doc
> **When to load**: Load together with [prompt-core.md](prompt-core.md) + [dimensions.md](dimensions.md) + [java-spring-checklist.md](java-spring-checklist.md) during Java review
> **Division of labor with java-spring-checklist.md**: This file focuses on the Java language layer (NPE, concurrency, collections, logic errors); java-spring-checklist.md focuses on the Spring framework layer (J1-J24)

---

## Logic Errors

- Conditional logic errors: an if-branch condition inverted relative to intent, short-circuit side effects, boolean operator precedence changing execution order away from intent
- Boundary conditions: array/collection index out of bounds, off-by-one loop termination, taking the first element of an empty collection
- Null pointer (NPE): a method returns null without the caller checking; a null link in a chained call; `Optional.get()` without a presence check; NPE when unboxing a null `Long`/`Integer`
- `switch` missing `break` causing fall-through; intentional fall-through without an explanatory comment
- Missing parentheses making the evaluation order of a logical expression differ from intent
- Dead code: branches that never execute (always-false conditions, statements after `return`); variables declared but never read; large commented-out blocks

## Serious Performance Issues

- Executing a database query inside a loop (N+1 problem)—should be changed to a batch query
- Loading a large dataset entirely into memory without pagination
- Inefficient algorithms in nested loops (O(n^2) or worse where a better solution exists)
- String concatenation with `+=` inside a loop; use `StringBuilder` instead

## Thread Safety

**Report only in these cases:**

- **Race condition (竞态条件)**: a "check-then-act" pattern where the intermediate state may be modified by another thread
- **Non-atomic compound operations**: multi-step operations that require atomicity but lack synchronization (e.g. `if (!map.containsKey(k)) map.put(k, v)`)
- **Unsafe lazy initialization**: flawed DCL (double-checked locking) in singletons; races in cache implementations
- **Concurrent writes to non-thread-safe collections**: modifying `ArrayList`, `HashMap`, `HashSet` and similar in a multi-threaded environment

**Do not report:**

- Local variables inside a method (each thread has its own copy, inherently thread-safe)
- Scenarios with no evidence of multi-threaded calls
- Read-only operations (even on non-thread-safe data structures)
- Immutable objects (a final reference to an immutable object)
- Correct synchronization already in place (synchronized, Lock, Atomic classes)
- Components designed for single-threaded use (builder phase, temporary DTOs, etc.)

## Resource Management

- `InputStream`/`OutputStream`/`Connection` etc. not using try-with-resources, potentially leaking on exception paths
- `defer`-style resources opened inside a loop (e.g. opening a file each iteration without closing), released only when the method returns
- `ResultSet` iterated without checking `wasNull()` or without closing

## Numerics and Types

- int overflow: `int a * int b` truncates once the result exceeds the Integer range
- Direct floating-point comparison: `double`/`float` instead of `BigDecimal` in money/precision-sensitive scenarios
- Mixed use of `equals` and `==`: comparing strings/wrappers with `==` compares references, not values
- Generic type erasure: `instanceof List<String>` does not compile; `List<?>` cannot be added to directly
