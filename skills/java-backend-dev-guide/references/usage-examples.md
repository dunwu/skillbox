# Usage Examples & Self-Check Reference

> On-demand reference for `java-backend-dev-guide`. Load it when the user asks for end-to-end dialogue examples, when verifying a response against the full per-scenario checklist, or when handling a non-SDD blocking case.
>
> Routing (`SKILL.md#§4.1`) and the red lines in `SKILL.md` remain authoritative. If this file conflicts with `SKILL.md`, `SKILL.md` wins.

## 1. Complete Interaction Examples

> The following examples show the **complete dialogue flow** for AI in each scenario. For specific coding rules, see the corresponding reference guide.

### 1.1 New feature development

```
用户：帮我新增文章收藏功能 (User: Help me add an article-favorites feature)

AI 首次响应： (AI first response:)
🔴 STOP → 加载 sdd-guide.md (load sdd-guide.md)
按六维度逐项澄清（功能边界 / 用户场景 / 异常边界 / 并发场景 / 非功能需求 / 验收标准） (Clarify item by item across six dimensions: feature scope / user scenarios / exception boundaries / concurrency scenarios / non-functional requirements / acceptance criteria)
输出 spec.md 框架，禁止写代码 (Output the spec.md skeleton; prohibit writing code)
```

### 1.2 Code review

```
用户：帮我 Review 这段代码 (User: Help me review this code)

AI 响应： (AI response:)
🔴 代码评审不由本 Skill 承担 → 交由独立的代码评审能力执行 (Code review is not owned by this Skill → hand off to a separate code review capability)
本 Skill 不输出评审发现，编码红线自检仍按 §4.1 执行 (This Skill produces no review findings; coding red line self-check still follows §4.1)
```

### 1.3 Quick path

```
用户：给 ArticleMapper.xml 加 is_deleted=0 (User: Add is_deleted=0 to ArticleMapper.xml)

AI 响应： (AI response:)
评估满足快速路径 5 项条件 → 直接修改 (Assess that the 5 quick-path conditions are satisfied → modify directly)
输出 diff（修改前/修改后） (Output diff — before / after modification blocks)
确认 LSP 零 Error → 列出受影响调用方 (Confirm LSP zero Errors → list affected callers)
```

### 1.4 Security scenario

```
用户：写创建评论接口，用户输入保存到 DB (User: Write a create-comment API that saves user input to the DB)

AI 首次响应： (AI first response:)
🔴 STOP → 加载 security-guide.md (load security-guide.md)
代码生成安全门 7 项逐条确认（SQL 参数化 / XSS 过滤 / ...） (Confirm the 7 code-generation security gate items one by one: SQL parameterization / XSS filtering / ...)
用户确认后再编码 (Code only after user confirmation)
```

### 1.5 Concurrency scenario

```
用户：批量处理 10000 条订单 (User: Batch-process 10000 orders)

AI 首次响应： (AI first response:)
🔴 STOP → 加载 concurrency-guide.md (load concurrency-guide.md)
确认线程池 / 幂等 / 重试 / 超时策略 (Confirm thread pool / idempotency / retry / timeout strategy)
使用项目线程池 + 分布式锁 (Use the project thread pool + distributed lock)
```

## 2. Per-Scenario Self-Check Checklist

> After AI completes the response for any scenario, **MUST** self-check against the following checklist item by item. Only when all pass can "complete" be declared.

| Scenario | Check item | Verification method |
|----------|-----------|-------------------|
| #1 New feature | First response contains no code (Java/XML/YAML) | Search output for no `class` / `@Service` / `<mapper` / `application.yml` |
| #1 New feature | Clarified item by item across six dimensions | 功能边界 / 用户场景 / 异常边界 / 并发场景 / 非功能需求 / 验收标准 (feature scope / user scenarios / exception boundaries / concurrency scenarios / non-functional requirements / acceptance criteria) each ≥ 1 item |
| #1 New feature | Uses 🔴 STOP marker | Output contains `🔴 STOP` or `🔴 阻断` |
| #1 New feature | Knowledge generation stage explicitly handled | Output contains "knowledge output executed" or "no knowledge output this time + reason"; when no extension Skill, contains "skip knowledge generation" notification |
| #2 Architecture | ≥ 2 solution comparisons + ADR | Output contains "方案 A / 方案 B" (Solution A / Solution B) + comparison table + recommendation conclusion; ADR (架构决策记录) recorded |
| #3 Coding | `tasks.md` existence check | Output contains "tasks.md confirmed" or 🔴 STOP fallback |
| #3 Coding | Code has no §4.1 blacklist hits | Search output for no `BeanUtils` / `@Autowired` / SQL concatenation |
| #4 Review | Boundary declared | Output states that code review is out of scope of this Skill and produces no review findings itself |
| #5 Testing | TDD workflow (red → green → refactor) | Output first contains failing test → then contains minimal implementation → finally contains refactored code |
| #5 Testing | Coverage ≥ 80% | Output contains coverage declaration or `mvn jacoco:check` passes |
| #6 Storage | Consistency strategy confirmed | Output contains one of Cache-Aside / Write-Through / async sync |
| #7 Concurrency | Uses project thread pool | Code has no `new ThreadPoolExecutor`, references project Bean |
| #7 Concurrency | Idempotency + retry considered | Output contains idempotency key generation method + retry strategy description |
| #8 Maven | No hardcoded versions under BOM | New `<dependency>` has no `<version>` tag |
| Quick path | Did not output spec.md/plan.md/tasks.md | Search output for no above three filenames |
| Quick path | Changes contain diff (before/after) | Output contains the `修改前` + `修改后` (before / after modification) code blocks, or a `diff` block |
| Quick path | Affected callers listed | Output contains caller file path list |
| Security | Code generation security gate 7 items confirmed one by one | All 7 items appear (including "not involved" markers) |
| Security | User input filtered for XSS/injection/sensitive fields | Code contains sanitize/detect/validate calls |

## 3. Non-SDD Scenario Blocking Rules 🔴

> The following scenarios, while not going through the complete SDD workflow, still have blocking conditions.

| Scenario | 🔴 Blocking condition | STOP behavior | Fallback action |
|----------|----------------------|---------------|----------------|
| Direct coding (no spec.md) | User has not explicitly stated "skip SDD" | Stop coding, prompt to follow SDD workflow | Ask the user whether they confirm skipping SDD; only after they confirm, follow the quick path |
| Code review | Changes not reviewed, or blocking review findings unresolved | Stop merging PR | Complete the independent review process and resolve each blocking finding; this Skill does not perform review |
| Security-related changes | security-guide §6 self-check not executed | Stop committing | Complete security self-check checklist item by item |
| Storage Schema changes | Not reviewed | Stop executing DDL | Submit for DBA/architecture group review |
| Dependency introduction | Not declared in BOM | Stop using that dependency | First add to BOM and submit for review |
