---
name: gitlab-ops
metadata:
  version: "1.0.0"
allowed-tools: Read Grep Glob Edit Write Shell TodoWrite
description: >-
  Use for any git or GitLab operation — local git operations
  (clone, diff, log, branch, merge, rebase), GitLab platform workflows
  (Merge Request, CI/CD, Issue, Release, repository management),
  or when you need guidance on git workflow methodology, safety rules,
  or version-control decisions. Covers the glab CLI and the GitLab REST API.
  Trigger words: commit、提交、git add、git status、暂存、
  git push、git pull、git merge、git rebase、git branch、git hook、hooksPath、
  MR、merge request、CI/CD、pipeline、glab、GitLab、
  分支管理、分支策略、该合到哪个分支、目标分支、集成分支、发布分支、
  版本号、git flow、trunk-based、
  分支保护、tag、release、issue、
  git clone、git diff、git log、git stash、cherry-pick、冲突解决、
  branch management、branch strategy、target branch、release branch、
  branch protection、conflict resolution.
---

# gitlab-ops

A complete guide to git and GitLab operations. Covers local git operations, GitLab platform workflows, methodology, and safety rules.

**Operating boundary.** The workflow scripts (`scripts/*.py`) and the strategy registry (`config/settings.yaml`) ship with this Skill and run locally; they are not a dependency on the target repository. A project absent from the registry returns `UNSET` by design — stop and ask the user instead of inferring a strategy. Repositories outside the registry still get every local git operation and every GitLab workflow in this guide; only the strategy gate needs the user's answer.

## File Routing

Load the corresponding sub-file based on the operation type:

| Operation Area | Sub-file | Trigger Scenarios |
|---------|--------|---------|
| Local git operations | [references/git-local.md](references/git-local.md) | clone, diff, log, branch, merge, rebase, stash, tag, config, cherry-pick, .gitignore, .gitattributes, Git Hook, commit conventions |
| Local git recovery | [references/git-local-recovery.md](references/git-local-recovery.md) | undo/reset/revert, reflog, ORIG_HEAD, wrong-branch commits, conflict and disaster troubleshooting |
| Merge Request | [references/gitlab-mr.md](references/gitlab-mr.md) | MR creation, review, merge, merge gates, Stacked MR |
| CI/CD pipelines | [references/gitlab-ci.md](references/gitlab-ci.md) | pipeline viewing, job management, schedule, .gitlab-ci.yml, CI gates, stage orchestration, rules fallback |
| Issue management | [references/gitlab-issue.md](references/gitlab-issue.md) | Issue creation, triage, closing, linking with MRs, Issue templates |
| Repository management | [references/gitlab-repo.md](references/gitlab-repo.md) | project info, fork, archive, branch management |
| Server-side configuration | [references/gitlab-server-config.md](references/gitlab-server-config.md) | branch protection, Push Rules, merge settings, merge gates, mandatory pipelines, MR approval rules, tag protection |
| Authentication & identity | [references/gitlab-auth.md](references/gitlab-auth.md) | login, SSH key, PAT, credential caching, multi-identity management |
| REST API | [references/gitlab-api.md](references/gitlab-api.md) | operations not covered by glab, batch updates, Webhook |
| Other features | [references/gitlab-advanced.md](references/gitlab-advanced.md) | Release, Snippet, Variable, Label, Runner, Package |
| Quick Actions | [references/quick-actions.md](references/quick-actions.md) | slash command cheatsheet (/assign, /label, /merge, etc.) |
| Branch strategy selection | [references/workflows.md](references/workflows.md) | git-flow / assembly-flow / github-flow models, selection criteria, mandatory resolution procedure, `none` registration |
| Concrete workflows | [references/workflows-detail.md](references/workflows-detail.md) | Feature Branch, Hotfix, Code Review automation, CI monitoring, multi-agent parallel development, Release process |
| **Branching strategy resolution** | [scripts/branch_strategy.py](scripts/branch_strategy.py) + [config/settings.yaml](config/settings.yaml) | **MUST run `get` before every commit and before cutting branches, setting MR target branches, push targets, or release actions**; never guess when it returns `UNSET` |
| **Unified CLI** | [scripts/gitops.py](scripts/gitops.py) | `workflow` (strategy-driven start/commit/submit/release), `ci` (status/list/jobs/trace/retry), `mr` (list/view/diff/create/note/preflight/merge), `api` (any REST call; token never on the command line), `tool <script>` (long-tail scripts below), `help` |
| **Long-tail scripts** | [scripts/](scripts/) | `branch_cleanup.py`, `ci_retry_failed.py`, `issue_triage.py`, `mr_batch_merge.py`, `release_notes.py`, `env_check.py`, `config.py`, `repo_audit.py` — invoke as `gitops tool <name> ...`; flags in each script's `--help` |
| Shared REST client | [scripts/gitlab_client.py](scripts/gitlab_client.py) | client behind the CLI and scripts (auto-pagination, exponential backoff); not routed directly |
| General troubleshooting | [references/troubleshooting.md](references/troubleshooting.md) | authentication failures, git conflicts, glab errors, disaster recovery (reflog/ORIG_HEAD) |
| Test suite | [test/](test/) | **MUST run after changing this Skill**; regression entry point for script behavior and exit codes |

> **Routing precedence:** a request that creates a commit, cuts a branch, sets an MR target or push target, or performs a release is resolved by Step 4 first, then by the matching subsection of [references/workflows.md](references/workflows.md) §Branch Management Strategies (concrete steps in [references/workflows-detail.md](references/workflows-detail.md)). Every other request follows the table row that matches its operation area.

### Unified CLI Quick Reference

```bash
python scripts/gitops.py help                                  # list domains and actions
python scripts/gitops.py workflow start --name feature/REQ-1234--demo
python scripts/gitops.py workflow submit --title "feat: 增加配置校验"
python scripts/gitops.py mr preflight --id 42                  # then: mr merge --id 42 --yes
python scripts/gitops.py api get --path 'projects/:id/merge_requests?state=opened'
python scripts/gitops.py api post --path projects/:id/issues --input issue.json
python scripts/gitops.py tool release-notes --from v1.0.0.0 --to v1.1.0.0
```

`api` reads credentials internally (Safety Rule 3), replaces `:id` with the URL-encoded project path from `origin` (or `--project`), takes the body from `--input FILE` (`-` = stdin), and aggregates pages with `get --paginate`. The token never appears on the command line.

### Verification After Changing This Skill

```bash
# Run from the skill root (nine suites that are purely local, requiring no credentials or network)
python -m unittest test.test_scripts test.test_branch_strategy test.test_config test.test_conftest_helpers test.test_generic_boundary test.test_gitops test.test_install_scripts test.test_git_local

# GitLab-dependent suites: you must specify the test project first (not a credential; does not go into .env)
GITLAB_PROJECT=<dedicated test project> python -m unittest discover -s test
```

`test.test_branch_strategy` and `test.test_config` are isolated with temporary files and do not read or write the in-repo `config/settings.yaml` or `config/.env`.
The GitLab-dependent suites (`test_gitlab_*.py`) create real resources such as branches, MRs, and forks on the specified project, so you MUST use a dedicated test project;
capabilities that require the Maintainer role on the project (CI/CD variables, Webhooks, archiving) and merges into protected branches are reported as `skipped` with a reason when permissions are insufficient,
and do not count as regressions — see [test/README.md](test/README.md) for details and how to check for leftovers.

**Red-test disposition is mandatory.** A non-zero exit code is never an "expected failure" and must not be hidden by piping the command into another program. Capture the real exit code and stderr, rerun `python -m unittest <failing-suite> -v`, then classify the failure before touching any script or test:

| Failure signature | Classification and required action |
|---|---|
| `test_scripts` fails and `glab` is unavailable | Environment-blocked, not green. Install `glab` and rerun the suite; meanwhile run the other eight local suites separately and report precisely which suite remains blocked. Do not weaken or skip the failing assertion. |
| `repo_audit.py` raises `TypeError: 'type' object is not subscriptable` | Interpreter incompatibility. Rerun with the supported Python version from §Interpreter Resolution; if it still fails on that version, stop and report a script defect with the traceback. |
| A test reader raises `UnicodeDecodeError` mentioning GBK/UTF-8 | Test-harness decoding failure, not a product pass or a product regression. Fix the caller per §Script Output and Encoding Conventions, then rerun; do not edit the expected behavior to make the error disappear. |
| Any other failure | Stop and report the failing test, exit code, and stderr. Do not modify scripts, tests, or fixtures unless the user has authorized that separate fix. |

## Safety Rules (Global)

### 🛑 STOP — Irreversible Operation Red Lines

> **🔴 CHECKPOINT: Before performing any operation in the table below, you must pause and confirm with the user. Executing without confirmation = incident.**

The following operations **must** be confirmed by the user before execution:

| Operation | Risk | Requirement |
|------|------|------|
| `git reset --hard` | discards uncommitted changes | user confirmation; back up with `git stash` first |
| `git branch -D` | discards unmerged branches | confirm the branch is disposable |
| `glab mr merge` | merges code | confirm the pipeline has passed and review is complete |
| `glab issue delete` | permanent deletion | user confirmation |
| `glab repo archive` | repository becomes read-only | user confirmation |
| `git clean -fd` | permanently deletes untracked files/dirs | user confirmation; dry-run with `git clean -nd` first |
| `git push --force` | overwrites remote history | user confirmation; prefer `--force-with-lease`; forbidden on shared branches (main/develop) |

### ⚠️ General Safety Rules (Check Before Every Operation)

1. **Check status before operating** — use `git status` to confirm the working tree is clean or stashed
2. **No bare stash in shared worktrees** — use `git stash push -u -m "unique-tag"`
3. **Token and credential rule — the only authoritative statement in this Skill.** Tokens MUST NOT appear in command-line arguments, heredocs, file excerpts, logs, or reply text. The CLI and scripts read credentials from `GITLAB_*` environment variables or `<skill-base>/config/.env`. The **sole Agent-write exception** is that file, written only by `scripts/config.py setup` after connection verification. Treat it as **unprotected until proven otherwise**: before `setup` writes it, and whenever it already exists, run `git check-ignore -v -- <repo-relative-path-to>/config/.env` from the host repository root. Exit code 1, a negated rule, or an unreadable result means 🛑 STOP before `setup` or any staging while the file exists; exit code 0 must name an effective ignore rule. If the file is absent and no write is planned, unrelated explicit staging does not require this check. When this Skill lives in the target worktree, `git add -A` and `git add .` are always forbidden; stage explicit paths only. Never infer protection from the file's location or from a `setup` warning.
4. **Redact secrets** — passwords/tokens appearing in scripts must be scrubbed from logs
5. **GET before write** — for REST API operations, query first to confirm the target exists
6. **Pace batch operations** — avoid triggering GitLab rate limiting (429)

## Agent Main Workflow (Execution Order After Receiving a Request)

> **Execute the following 6 steps in strict order. Skipping any step = violation.**

```
Step 1: Routing
  ├─ Match the request against §File Routing → load the sub-file (several areas → load them in order)

Step 2: Environment gate
  ├─ Purely local read-only op (diff / log / status / show / blame)? → skip all gates, go to Step 6
  ├─ First non-read-only operation → run python scripts/env_check.py and record the real exit code
  ├─ Only glab missing → GitLab operation: 🛑 STOP (install glab or use the REST fallback); local operation: record the block, skip Step 3
  ├─ Any other required dependency failed → 🛑 STOP; guide installation per the failure table
  └─ Passed → GitLab operations proceed to Step 3; local operations skip Step 3

Step 3: Credential gate (GitLab operations only) — credentials live in config/.env
  ├─ python scripts/config.py check: 0 → Step 4; 3 → 🛑 STOP, guide setup (interactive preferred, or --from-env), rerun; other errors → §Credential Check
  └─ Tokens never enter arguments, heredocs, file excerpts, or reply text (Safety Rule 3)

Step 4: Branching strategy gate (before every commit and before branches/MRs/pushes/releases) — the registry in settings.yaml is the only authority
  ├─ Run python scripts/branch_strategy.py get inside the target repository
  ├─ 0 (git-flow / assembly-flow / github-flow) → follow that subsection of references/workflows.md §Branch Management Strategies
  │   for the branch-off source and MR target; 0 (none) → follow the user's stated intent only, never apply a model on your own
  ├─ 3 (UNSET) → 🛑 STOP; present the three strategies, let the user choose, then write back with
  │   set <strategy> --reason '<reason>' (or set none); never infer from document wording or existing branches
  └─ 2 → environment/argument/configuration error; fix and retry; never degrade into guessing

Step 5: Status check
  ├─ git status + git branch --show-current
  ├─ On a protected trunk (main/master/develop) with uncommitted changes → 🛑 STOP and ask whether to commit there or cut a feature branch
  ├─ Operation needs a clean tree (checkout / rebase / pull / merge) → `git stash push -u -m "tag"` (or commit) first; a commit itself needs no stash
  └─ Working tree clean → proceed

Step 6: Execute
  ├─ Execute per the sub-file (prefer the unified CLI), check the exit code, and report per §Output Specification
  └─ Irreversible operation? → 🛑 STOP → confirm with the user → execute only after explicit approval
```

## Environment and Credentials

### Interpreter Resolution

Use `python` for the commands in this Skill, but verify the interpreter before the first script invocation with `python --version` and `python -c "import sys; print(sys.executable)"`.

1. The version must be Python 3.9+ (required by the scripts and tests), and the printed path must be a real installation.
2. Do not assume `python3` is equivalent: on Windows it may be a Microsoft Store alias that prints nothing and exits 49 — a launcher failure, not an empty result. Use the verified `python`; if both are invalid, install Python 3.9+ (`winget install Python.Python.3` / `brew install python3` / `sudo apt install python3`).
3. When Python code invokes another script from this Skill, launch it with `sys.executable` so parent and child share the interpreter.
4. Never read `$?` after a pipeline and attribute it to the script; run the script directly or capture its own pipeline status (e.g. Bash `PIPESTATUS`).

### Credential Check (Credential Gate)

```bash
python scripts/config.py check    # 0 ready / 3 not configured / 2 environment error
```

- **0** → ready; the CLI reads the token internally (Safety Rule 3).
- **3** → 🛑 STOP. Guide `config.py setup` (interactive, run by the user) or `setup --from-env` (Agent-run after the user exports the variables); the script verifies before writing and refuses on failure.
- **2** → environment or file error; fix per the message and rerun. Never skip the gate or improvise credentials manually.

## Script Output and Encoding Conventions

The scripts in this Skill (`config.py`, `branch_strategy.py`, etc.) uniformly set stdout/stderr to **UTF-8**;
prompts and error messages contain Chinese.

> **A script can only guarantee one half — that what it emits is valid UTF-8 bytes; the capturing side must specify the encoding explicitly.**

On Windows, `subprocess.run(..., text=True)` without an explicit `encoding` decodes UTF-8 as GBK; the reader thread raises `UnicodeDecodeError` and `stdout` / `stderr` become **`None`** — the caller sees an empty result and misdiagnoses it as "the script produced no output".

```python
# ✅ Correct: specify the encoding explicitly (or capture bytes and decode them yourself)
subprocess.run([sys.executable, script, "check"], capture_output=True,
               text=True, encoding="utf-8", errors="replace")

# ❌ Wrong: text=True without an encoding
subprocess.run([...], capture_output=True, text=True)
```

When adding a new script that produces Chinese output, reuse `config.configure_utf8_stdio()`; do not write another encoding handler.

## Failure Fallback Table

> Each failure scenario is handled in three stages: trigger condition → first-line fix → last-resort fallback. Do not skip the fallback step.

| Trigger Condition | First-Line Fix | Last-Resort Fallback |
|---------|---------|-----------|
| `config.py check` exit code 3 (not configured, or the file exists with an empty URL/token) | guide `config.py setup` (interactive) or `setup --from-env` → writes/overwrites only the missing keys | guide the user to issue credentials: `GitLab → Settings → Access Tokens → create a PAT (api scope)` |
| `setup` reports `HTTP 401` (expired/revoked token) or `HTTP 403` (insufficient scope) | rerun `setup` with a new token; the script won't write if verification fails | follow the PAT issuance procedure in the row above |
| `setup` reports connection failure / `getaddrinfo` | check URL spelling and protocol → check network connectivity | rerun `setup` and have the user re-enter the GitLab address |
| `setup` reports `没有可读输入` (no readable input) | the Agent tried to run the interactive entry on the user's behalf — this command requires a human typing live | have the user run it themselves, or switch to `setup --from-env` |
| `setup` reports `WARN: 未被 .gitignore 排除` | the write has already happened: stop all staging, add an effective `.env` rule, then prove it with `git check-ignore -v` per Safety Rule 3 | until ignore protection is proven, perform no `git add`; prefer credentials already exported by the user instead of persisting again |
| `python3` reports `command not found`, or prints nothing and exits 49 on Windows | Microsoft Store stub, not script output; verify `python --version` and its executable path per §Interpreter Resolution | install Python 3.9+ and rerun the version/path checks before any Skill script |
| `glab` is missing or reports `command not found` | purely local operations may proceed per Step 2; for GitLab operations install glab (`winget install glab` / `brew install glab` / official binary) | degrade to pure REST mode with `gitops api ...` (credentials read internally); never place the token in a command argument |
| `glab auth status` reports `no token configured` or `401 Unauthorized` | regenerate the PAT if needed, then `glab auth login` (interactive; never pass the token as an argument) or set `GITLAB_TOKEN` | CI without interactive login: issue a PAT per the `check` exit 3 row; multi-identity conflicts: `glab auth status --hostname` |
| `glab mr create` reports `403 Forbidden` | verify PAT permissions; check whether the protected branch allows this user to push | with CI `CI_JOB_TOKEN`, confirm the `GITLAB_TOKEN` variable is configured with sufficient scope |
| REST API returns `429 Too Many Requests` | wait the seconds specified by `Retry-After`, then retry | reduce batch concurrency: `sleep 1` between calls; check GitLab global rate limiting |
| `git clone` times out (>5 minutes) | check connectivity: `curl -I "$GITLAB_URL"` | shallow clone `--depth 1`; large repos: `--filter=blob:none` |
| `branch_strategy.py get` exits 2 reporting `解析失败` | repair the YAML or restore the shipped `config/settings.yaml`, then rerun; never infer the strategy from branch names | if it cannot be restored, ask the user and write with `set` — never stage a guessed registry |
| `branch_strategy.py` exits 2 with `缺少 PyYAML` | `python -m pip install pyyaml`, or `python scripts/env_check.py --install`, then rerun `get` | if PyYAML cannot be installed, the strategy gate stays blocked: run no branch, MR, or release operation without it |
| `git push` rejected by a pre-receive hook, Push Rule, or protected branch | read the hook message verbatim, fix the commit or target branch, push again | never bypass with `--no-verify`, force-push, or a direct push to a protected trunk |

## Agent Anti-Pattern Blacklist

> **The most common mistakes the Agent makes when using this Skill. Hitting any one = stop immediately, correct it, then continue.**

| # | Anti-Pattern | Why It's Wrong | Correct Approach |
|---|--------|---------|---------|
| 1 | **Hardcoding tokens into scripts/config files** | a leaked token = the entire GitLab account is taken over; once committed it cannot be clawed back | inject via `$GITLAB_TOKEN` or interactive `glab auth login`; the credential rule is Safety Rule 3 |
| 2 | **Bare `git stash` in a shared worktree** | without a tag it is indistinguishable among people/agents sharing the worktree → applying the wrong stash corrupts code | `git stash push -u -m "agent-unique-tag"` → restore with `git stash apply stash^{/agent-unique-tag}` |
| 3 | **`git push --force` to main/develop** | overwrites others' commits, breaks CI history, irreversible | only `--force-with-lease` to personal feature branches; force-pushing shared branches is forbidden |
| 4 | **Committing directly on main/develop** | violates the branching strategy → review becomes a formality → unverified code enters the trunk | resolve Step 4 first; commit on the trunk only when the strategy allows it or the user explicitly agrees |
| 5 | **Merging an MR before its pipeline passes** | CI failure = tests not passing / broken build → merging pollutes the trunk | confirm the pipeline is `passed` (`gitops ci status`) before merging |
| 6 | **Using `subprocess` with `text=True` but no `encoding`** | Windows decodes UTF-8 as GBK; `stdout`/`stderr` become `None` and all diagnostics are lost | set `encoding="utf-8", errors="replace"` or decode bytes yourself (§Script Output and Encoding Conventions) |

## Output Specification

> **After completing an operation, report the result in this format. Keep it short: commands actually run, outcome, next step. Do not restate this Skill's rules, gates, or exit-code tables in the reply.**

```
✅ Operation completed: [operation name]
- Commands: [what was actually run]
- Outcome: [branch / remote / MR link]
- Next step: [what remains]

❌ Operation failed: [operation name]
- Error: [stderr] / Cause: [analysis] / Fix: [from the failure table]

⚠️ Confirmation required: [operation]
- Impact: [e.g. 3 uncommitted files lost] / Backup: [e.g. stashed] / Proceed? (y/n)
```

## 🔴 Post-Operation Self-Check Checklist

> **After every operation, check each item. Failing any one = the operation is not complete.**

| # | Check Item | How to Verify |
|---|--------|---------|
| 1 | command exit code is 0 and remote state matches expectations | check `$?`; `git fetch` + `git status` to confirm no unexpected changes |
| 2 | no token/password leaked into output | check stdout/stderr for `glpat-`, `Bearer`, and similar markers |
| 3 | irreversible operations had user confirmation, and the result was reported | look back for an explicit confirmation; present the outcome per §Output Specification |
| 4 | branching strategy compliance | Step 4 was resolved (not UNSET) before commit/branch/MR/push/release; no target guessed; MR target consistent with the strategy |
| 5 | commit has a single responsibility | one logical change; unrelated changes split out; body explains "why" |
| 6 | temporary resources cleaned up | working stashes popped; a backup stash made before `reset --hard` is NOT popped; temporary branches deleted |
