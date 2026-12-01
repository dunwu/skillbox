# Vue / TypeScript Checklist

> **Positioning**: L1 tech-stack specific—quick reference for high-frequency traps in the Vue / TS stack
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Load together with [dimensions.md](dimensions.md) during frontend review

| # | Check item | Correct practice |
| --- | --- | --- |
| V1 | Rendering API responses or user input with `v-html` / `innerHTML` | A stored-XSS vector; use interpolation `{{ }}` for trusted content, and sanitize first when rich text is unavoidable (e.g. DOMPurify) |
| V2 | `setInterval` / `setTimeout` not cleared in `onUnmounted` | Still runs after component destruction (polling keeps running, memory leak); clear it + guard against re-entry |
| V3 | Event listeners (`window.addEventListener` / EventBus) not unbound | Pair add with remove; manage them uniformly with `AbortController` |
| V4 | Request races during search / fast switching | A stale response overwrites a newer result; cancel requests (`AbortController`) or use a sequence guard (accept only the latest sequence number's response) |
| V5 | Submit button without duplicate-submission protection | Disable via loading state + backend idempotency as a fallback |
| V6 | Destructuring props / reactive objects losing reactivity | `toRefs` / keep passing by reference |
| V7 | Mutating props directly | One-way data flow; the child `emit`s an event and the parent performs the change |
| V8 | `watch` missing immediate semantics / `deep` overuse / watchEffect with uncontrolled dependencies | Make the watch intent explicit; for large objects watched with deep, watch specific paths instead |
| V9 | `any` leakage (`ref<any>`, `as any`, untyped API responses) | Define DTO interfaces; every `as any` should be a finding |
| V10 | Async errors not caught | `try/catch` around `await`, or global error handling as a fallback |
| V11 | Side effects inside `computed` (requests / state mutation) | `computed` should only derive values; put side effects in `watch` |
| V12 | Route navigation without permission checks / missing page-level guards | Validate uniformly in route guards; wrap button-level permissions in a directive |
| V13 | Rendering long lists directly | Virtual scrolling / pagination |
| V14 | Sensitive credentials in frontend code | There are no secrets on the frontend; tokens should be short-lived with a refresh mechanism |
