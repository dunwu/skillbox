# Architecture Guide

> On-demand reference for `java-backend-dev-guide`. Load it when designing module layout, DDD+COLA package structure, layer call chains, or when resolving which reference documents must be loaded together.
>
> The routing table and red lines in `SKILL.md` remain authoritative. If this file conflicts with `SKILL.md`, `SKILL.md` wins.

## 1. Engineering Architecture Overview

### 1.1 Universal DDD Layered Architecture

```
{project}/
├── {bomModule}         # Version management (all jar versions declared here; sub-modules MUST NOT hardcode versions)
├── {buildModule}       # Build resources package (checkstyle rule files, etc.)
├── {coreModule}        # Public contract layer (exceptions, DTOs, response models, constants)
├── {utilModule}        # Stateless utilities (reuse first, prohibit reinventing the wheel)
├── {dalModule}/        # Storage adaptation layer (mysql / redis / es / hbase / mongo, as needed)
├── {bootModule}/       # Startup auto-configuration (Spring Boot Starter)
├── {moduleDir}/        # Business modules (DDD+COLA domain implementation)
│   └── biz-{domain}/
│       ├── api/        # External API definitions + DTOs
│       ├── client/     # RPC client
│       └── server/     # Domain implementation (controller / service / domain / repository)
└── {appModule}         # SpringBoot application-layer service
```

> Project-level extension Skills **MUST** define concrete module naming. When undefined, follow the universal pattern above.

### 1.2 DDD+COLA Package Structure

> For package naming conventions, layer responsibilities, and suffix conventions, see `references/java-guide.md §1`.

Module design principle: Split modules by DDD domain (`biz-xxx/api`, `biz-xxx/server`), prohibit splitting by technical responsibility into traditional `web`, `service`, `dal`, `common` structures.

## 2. Architecture Design Standards

Call chain is strictly unidirectional, **MUST NOT** call across layers:

```
Controller → ApplicationService → DomainService → Repository (interface)
                                                          ↓
                                                 RepositoryImpl / DAO
```

> For layer responsibilities, package naming conventions, and complete DDD+COLA structure: `references/java-guide.md`

## 3. References Dependency Graph

> When loading by scenario, must also load associated documents pointed to by arrows in the graph. Avoid missing associated constraints.

```
sdd-guide ─────────────────────────────────────┐
  │                                            │
  ▼                                            ▼
quality-gate ←── java-guide ←── security-guide
  │                    │               │
  │                    ▼               ▼
  │            middleware-guide    mysql-guide
  │                │               redis-guide
  │                ▼               es-guide
  │          concurrency-guide     mongo-guide
  │                                hbase-guide
  │                                │
  │                                ▼
  │                          consistency-guide
  ▼                                │
test-guide ◄───────────────────────┘
  │
  ▼
api-guide → maven-guide

observability-guide (standalone, loaded on demand)
perf-benchmark-guide (standalone, loaded on demand)
```

**Loading rules**: When loading a document, **MUST** also load its downstream documents pointed to by arrows. Example: When loading `java-guide`, must also load `middleware-guide` + `concurrency-guide`.
