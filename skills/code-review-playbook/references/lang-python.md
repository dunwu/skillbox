# Python Language-Level Review Rules

> **Positioning**: L1 language-level reference—Python-specific mutable defaults, exception handling, GIL concurrency, dynamic-typing traps
> **Source**: [SKILL.md](../SKILL.md) | Based on the open-code-review python rule doc
> **When to load**: Load together with [prompt-core.md](prompt-core.md) + [dimensions.md](dimensions.md) during Python review

---

## Typos and Dead Code

- Misspelled variable, function, class or module names at their declaration site; do not report typos at reference sites (the declaration site decides)
- Code blocks that never execute (always-false branches, statements after `return`/`raise`/`break`/`continue`)
- Variables declared but never read, unused imports, unreferenced function parameters
- Large commented-out code blocks with no intent to keep them
- In `.pyi` stub files, unused imports, annotation-only declarations and unreferenced parameter names are normal (stubs declare interfaces and are not executed)

## Mutable Default Arguments and Shared State

- Mutable defaults such as `def f(x=[])` or `def f(x={})`—the default is created once at definition time and shared by all calls. Default to `None` and build the value inside the function
- Class-level mutable attributes accidentally shared across instances (where a per-instance value was intended)
- Module-level mutable globals (list, dict, cache) modified across requests or threads, retaining state in ways callers do not expect
- Closures capturing a loop variable by reference, so all closures end up seeing the same final value
- Do not report: the function never modifies the argument; or the shared default is an intentional, documented cache/sentinel

## Boundaries and Edge Conditions

- Assuming input is non-empty: direct indexing `xs[0]`, `max()`/`min()`, slicing, without first handling an empty `list`/`str`/`dict`/iterator
- Off-by-one and out-of-range access in indexing, range, slicing, especially at first/last elements
- `None` reaching code that assumes a value exists, where an upstream call or default can legitimately return `None`
- Exact floating-point comparison with `==`—use `math.isclose` or an explicit tolerance
- Integer/float division assumptions: `//` truncation behavior, `ZeroDivisionError` when the divisor is zero
- Collections mixing heterogeneous types such as `None`, numbers and strings while the code assumes uniform element types
- Accessing a dict with `d[k]` without handling a missing key (use `d.get(k)`); set/dict operations assuming the key always exists
- Do not report: boundaries already excluded by the caller or the type contract; branches that upstream validation makes impossible

## Exception Handling

- A bare `except:` swallowing everything, including `KeyboardInterrupt` and `SystemExit`; catch at least `except Exception`, preferring specific exception types
- `except Exception` still broader than the failures actually handled—narrow it to what the protected call really raises
- An exception caught and silently dropped (`pass`), neither logged nor re-raised
- Re-raising loses the original traceback; prefer `raise NewError(...) from err` to preserve the causal chain
- A `try` block wrapping far more code than the lines that can actually fail, obscuring the error source
- Using `assert` for runtime validation of external input—asserts are removed under `python -O`

## Identity and Equality Comparisons

- Comparing literals such as strings, numbers and tuples with `is`/`is not`—this relies on implementation-specific interning instead of value equality; use `==` (a genuine correctness risk)
- Comparing with `True`/`False` via `==` when truthy-but-not-`True` values (e.g. `1`, non-empty containers) would compare unequal; prefer truthiness checks
- `is` should be used only for identity checks against singletons/sentinels
- Comparing with `None` via `==`/`!=` instead of `is`/`is not` is a style preference; report as MINOR, not blocking

## Resource Management

- Files, sockets, locks and database connections opened without a `with` statement, possibly leaking on early return or exception
- Bypassing an available context manager with manual `open()`/`close()` pairs
- Resources acquired in `try` with missing or incomplete cleanup in `finally`
- Iterators or generators holding resources longer than necessary
- Do not report: short-lived scripts; or resources whose lifecycle is already managed by an enclosing `with` or the framework

## Performance

> Confirm the data scale and that the code is on a hot path before flagging

- String concatenation with `+=` inside a loop; collect into a list and use `"".join(...)` or f-strings instead
- Repeated membership tests on a `list` (O(n)) where a `set`/`dict` would make it O(1)
- Building a full list where a generator would avoid keeping everything in memory
- Recomputing loop invariants inside a loop (e.g. compiling a regex each iteration, attribute lookups on a hot path)
- Passing eagerly formatted f-strings to `logging` (e.g. `logging.info(f"...")`); use `logging.info("%s", value)` to benefit from lazy formatting

## Concurrency and Async

> Report concurrency issues only when there is evidence of multi-threaded/multi-process/async calls

- CPU-bound work parallelized with `threading` (limited by the GIL); use `multiprocessing` or a process pool—threads are the right tool only for I/O-bound work
- "Check-then-act" races on shared state, missing `Lock` protection, or compound operations assumed to be atomic
- Blocking calls inside `async def` (synchronous I/O, `time.sleep`, `requests`, CPU-heavy work) blocking the event loop; use async equivalents or move them to an executor
- `asyncio` tasks created but never awaited, exceptions swallowed, work possibly garbage-collected before completion
- Shared mutable state across threads or tasks without synchronization or thread-safe structures

**Do not report**: local variables (each thread has its own copy), read-only access to shared data, code with no evidence of concurrent use.

## Security

> Confirm the data source before flagging; verify the input is actually attacker-controlled rather than a trusted constant

- `eval`/`exec`/`compile` on untrusted input—equivalent to arbitrary code execution
- `subprocess` with `shell=True` and concatenated unsanitized input; pass an argument list to avoid the shell
- `pickle`/`marshal`/`yaml.load` (without `SafeLoader`) on untrusted data—deserialization can execute arbitrary code
- SQL built by string concatenation or f-strings instead of parameterized queries
- Keys, tokens, passwords, PII written to logs or committed to source
- Weak or misused cryptography (`hashlib.md5`/`sha1` for passwords, `random` for security tokens); use `secrets` and vetted libraries
- Untrusted file paths concatenated without validation, allowing path traversal
