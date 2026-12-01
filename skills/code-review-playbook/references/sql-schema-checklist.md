# SQL / Schema Checklist

> **Positioning**: L1 tech-stack specific—quick reference for high-frequency traps in SQL / Schema changes
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Load together with [dimensions.md](dimensions.md) during SQL change review

Shared premise: **a released database can only move forward, never backward**; every schema change must be forward compatible.

| # | Check item | Correct practice |
| --- | --- | --- |
| S1 | Adding a `NOT NULL` column without DEFAULT to an existing table | Old rows have no value, so the ALTER fails or is silently backfilled; old code that INSERTs without the new column errors out → new columns must be nullable or have a DEFAULT; explicitly UPDATE old rows when they need a value |
| S2 | Dropping a column / table or renaming a column directly | Data loss; use the two-step expand-contract release: first release stops reads/writes, DROP in the next iteration |
| S3 | Shortening length / downgrading type (`varchar(255)→64`, `bigint→int`) | Truncation risk; only widen, never narrow |
| S4 | Reusing an enum value / redefining the meaning of an old value | Only append new values; freeze the semantics of old ones |
| S5 | Adding a UNIQUE index without confirming there are no duplicates | The ALTER fails outright; check for duplicates before creating it |
| S6 | Changing DEFAULT expecting old rows to be affected | DEFAULT only affects new rows; backfill old rows with an explicit UPDATE |
| S7 | Non-idempotent seed-data `INSERT` | `INSERT IGNORE` / `ON DUPLICATE KEY UPDATE`; repeated execution must not error |
| S8 | Full build script and incremental migration out of sync | The final state of both paths must be identical; update both sides when changing the schema |
| S9 | `select *` | Explicit column list; wide tables waste IO and are fragile to column changes |
| S10 | Deep pagination `limit 100000, 20` | Cursor-based (where id > last_id) or deferred join |
| S11 | Huge transactions (tens of millions of rows / long lock holds) | Batch + run during off-peak hours; assess the lock scope |
| S12 | Query conditions not matching indexes (composite index not leftmost-prefixed, columns wrapped in functions) | Design queries around indexes; verify with `explain` |
| S13 | Optimistic-lock update missing the version condition | `where id = ? and version = ?`; treat an affected-row count of 0 as a conflict |
| S14 | Soft-delete queries missing the `is_deleted` filter | Go through a query wrapper that includes the filter; avoid raw SQL |
