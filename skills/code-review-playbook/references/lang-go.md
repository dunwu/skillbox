# Go Language-Level Review Rules

> **Positioning**: L1 language-level reference—Go-specific error handling, concurrency and resource-lifecycle traps
> **Source**: [SKILL.md](../SKILL.md) | Based on the open-code-review go rule doc
> **When to load**: Load together with [prompt-core.md](prompt-core.md) + [dimensions.md](dimensions.md) during Go review
> **Principle**: Precision over recall—report only defects provable from the diff; security and correctness are blocking, style suggestions are non-blocking

---

## Error Handling and API Contracts

- A returned error is ignored, overwritten, or converted into a success default value, hiding a failed operation
- error wrapping loses the original cause: `fmt.Errorf("...: %v", err)` should use `%w` to preserve the `errors.Is`/`errors.As` chain
- `panic`, `log.Fatal`, `os.Exit` or must-style functions used in request/worker/library/cleanup paths—these places should return recoverable errors
- Deferred cleanup overwrites the primary error, discards meaningful `Close`/`Commit`/`Rollback` errors, or returns success even though cleanup invalidated the result

## Nil Semantics and Value Types

- typed nil: a typed nil pointer/map/slice/function/channel/error stored in a non-nil interface is treated as "present" but is actually empty
- Writing to a nil map panics; a nil channel blocks forever; a nil pointer is dereferenced on paths where inputs or constructors can produce it
- Value copies of non-copyable synchronization primitives: `sync.Mutex`, `sync.RWMutex`, `sync.Once`, `sync.Pool`, `atomic` state—copied via value receivers, assignments, returns, append, map values or serialization
- A value-receiver method modifies only the copy while the caller expects shared state to be modified (especially structs containing map/slice/pointer/lock)
- `sync.Once` used for work that needs retries: `Once.Do` considers the `func()` done even if it panicked, so errors inside the closure never cause the next `Do` to retry

## Context, Goroutine and Cancellation

- Request-scoped work uses `context.Background()`/`TODO()` instead of inheriting the caller's deadline/cancellation/values/tracing
- `context.Context` stored in a struct, or a custom context interface replacing it—it should be passed explicitly as the first parameter
- The cancel function from `WithCancel`/`WithTimeout`/`WithDeadline` is not called when the derived context is no longer needed
- Blocking I/O, waits, retries, selects or loops on request/worker paths lack cancellation or deadlines
- Goroutines may outlive their owner: waiting forever on a channel/lock/I/O, missing shutdown mechanism, errors/completion never observable
- Fire-and-forget goroutines: capturing request-scoped mutable data, writing the response after the handler returns, panicking without recover, racing with cleanup
- Loop variables / external mutable variables captured by reference in goroutine/callback closures—loop variables were shared before Go 1.22

## Channel, Lock and Shared State

> Report races or deadlocks only where there is evidence of concurrent access to the state; do not flag immutable data, per-goroutine locals, or synchronization guaranteed by ownership

- Concurrent reads and writes of map/slice/pointer/counter/cache/compound state without synchronization; interleavable "check-then-act" sequences
- Blocking I/O, channel operations, callbacks, network/database calls or long CPU work performed while holding a lock
- `RLock` used to modify protected data; unlocked modification of a field inconsistent with its peers' locking; mixing atomic and non-atomic access to the same state
- send/receive may block forever: the peer may stop, the buffer may fill up, shutdown/cancellation is not selected
- Multiple potential channel closers; send-on-closed-channel risk; double-close
- A `select` default causing busy-spinning, dropping necessary work, or bypassing cancellation; unbounded retries without backoff/cancellation
- WaitGroup `Add` racing with `Wait`, missing `Done`, copied after first use, or the counter never reaching zero

## Resource Lifecycle

- timers/tickers still running after the work is done, possibly firing, keeping reachable state alive, or keeping associated work alive
- `time.After` used inside a repeated select loop—before Go 1.23 each iteration creates a new timer, which may leak memory
- Closable resources such as `http.Response.Body`, `sql.Rows`, files, sockets, compression readers/writers, transactions and locks not closed on all paths after acquisition
- `defer` inside a loop: when the enclosing function may run many or unbounded iterations, resources are released only when the function returns
- `sql.Rows` iterated without checking `rows.Err()` afterwards; rows not closed when iteration may stop early
- Outbound HTTP calls missing body cleanup, request context or timeout; transaction paths missing rollback/commit after `Begin`

## Collections, Slices, Bytes and Numeric Boundaries

- Returning/caching/passing a slice/map/byte buffer whose underlying storage is later reused or modified, changing the data observed by another owner
- `append` to a slice aliasing the caller's/shared backing array, letting the modification escape
- Reachable index/slice/length arithmetic/capacity assumptions going out of bounds on empty/boundary inputs
- Integer conversions, narrowing, signed/unsigned comparisons, size computations, allocations or offset arithmetic that may overflow, truncate, wrap, or turn a negative input into a huge positive value

## Security Boundaries

> Before reporting, confirm the attacker controls the input or the trust boundary; prefer giving a concrete exploit path and a fix

- SQL/shell commands/URLs/paths/headers/templates/regex/serialized data assembled from untrusted input without parameterization/validation/escaping/allowlisting
- Path traversal, symlink following, unsafe archive extraction, unsafe temporary files
- `html/template` replaced by `text/template` for HTML output; trusted-template types constructed from untrusted content
- SSRF or credential leakage: untrusted target URLs, missing allowlists, redirects to internal services, sensitive headers forwarded cross-origin
- Keys/credentials/tokens/authorization headers/private keys/sensitive personal data written to logs, error messages, or embedded in source/config
- `math/rand` used for security-sensitive keys/tokens/session IDs/reset codes/nonces/salts—use `crypto/rand` instead
- `reflect`/`unsafe`/cgo/unsafe pointer conversions/manual memory-layout assumptions/custom cryptography—missing narrow documented invariants and boundary/lifecycle checks
