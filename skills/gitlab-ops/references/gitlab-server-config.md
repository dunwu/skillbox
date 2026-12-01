# GitLab Server-Side Configuration

Covers GitLab project-level server-side configuration: branch protection, Push Rules, merge
settings, MR approval rules, and tag protection. All operations go through the Skill's unified REST
entry `gitops api`; glab CLI has no corresponding subcommands.

## Decision tree

```
Server-side configuration?
├── Branch protection rules (push/merge permissions, force push) → §Branch protection
├── Commit message regex validation → §Push Rules
├── Merge behavior (squash, discussions, pipeline) → §Project merge settings
├── MR approval rules (approver count, approval rules) → §MR approval rules
├── Tag protection (prevent deletion/overwrite) → §Tag protection
└── Full initial configuration for a new project → §Project configuration example
```

## General API template

Use `gitops api` for every server-side call. It reads the token from `GITLAB_*` or `config/.env`
internally, so **the token never appears in the command line, logs, or shell history**;
`:id` is replaced automatically with the URL-encoded project path derived from `origin`
(pass `--project group/project` when running outside the repository). Request bodies are JSON files
passed with `--input`, which avoids every shell-quoting problem (`-f`, `-F`, PowerShell quote
stripping, process substitution on Windows). In PowerShell, create the JSON file with an editor or
`Set-Content body.json '<json>'`; `--input` accepts any file path.

```bash
# Write the body to a file, then POST through the CLI
cat > body.json <<'EOF'
{"name":"develop","allow_force_push":false,"push_access_level":40,"merge_access_level":30}
EOF
python scripts/gitops.py api post --path projects/:id/protected_branches --input body.json

# Read the rule back and confirm the access levels took effect
python scripts/gitops.py api get --path projects/:id/protected_branches
```

### Getting the project ID

```bash
# Get the project ID via the URL-encoded path (only needed when a numeric ID is required)
python scripts/gitops.py api get --path projects/group%2Fproject
```

### Access level reference

| Value | Role | Description |
|----|------|------|
| 0  | No access | No permissions |
| 20 | Reporter | Can view code, cannot push |
| 30 | Developer | Can push to non-protected branches |
| 40 | Maintainer | Can push to protected branches and merge MRs |
| 60 | Admin | Administrator |

## Branch protection

### API endpoints

| Operation | Method | Endpoint |
|------|------|------|
| List all protected branches | GET | `/projects/:id/protected_branches` |
| View a single protected branch | GET | `/projects/:id/protected_branches/:name` |
| Create a protection rule | POST | `/projects/:id/protected_branches` |
| Update a protection rule | PUT | `/projects/:id/protected_branches/:name` |
| Delete a protection rule | DELETE | `/projects/:id/protected_branches/:name` |

> **⚠️ Access levels use the SINGULAR form when writing.** Pass `push_access_level` and
> `merge_access_level` as integers. The plural array shape returned by `GET`
> (`push_access_levels: [{"access_level": 0}]`) is **silently ignored** by
> `POST /projects/:id/protected_branches` on GitLab 15.4.6 (gitlab.vmic.xyz): the rule is still
> created — `201` — but with the default Maintainers/Maintainers. Neither `allowed_to_push` nor
> `push_access_levels` works, and an invalid value such as `"bogus"` is not rejected either.
> Always write the singular fields, then `GET` the rule back and confirm the access levels took effect.
> `PUT`/`PATCH` on `:name` returns `404` on this version, so changing an existing rule means
> `DELETE` → `POST` (brief unprotected window; acceptable).

### Creating a protection rule

```bash
# JSON body field reference:
# name               — branch name (supports wildcards such as release/*)
# allow_force_push   — whether force push is allowed (recommended: false)
# push_access_level  — integer role allowed to push directly (singular; 0 = No one)
# merge_access_level — integer role allowed to merge via MR (singular)

cat > rule.json <<'EOF'
{
  "name": "master",
  "allow_force_push": false,
  "push_access_level": 0,
  "merge_access_level": 30
}
EOF
python scripts/gitops.py api post --path projects/:id/protected_branches --input rule.json

# Changing an existing rule on this version: DELETE, then POST the new body
python scripts/gitops.py api delete --path projects/:id/protected_branches/master
python scripts/gitops.py api post --path projects/:id/protected_branches --input rule.json
```

### Wildcard protection

```json
{"name":"release/*","allow_force_push":false,"push_access_level":40,"merge_access_level":30}
```

## Push Rules

> **Prerequisite**: the Push Rules API requires GitLab Premium/Ultimate. The Free tier returns 404.

### API endpoints

| Operation | Method | Endpoint |
|------|------|------|
| View push rules | GET | `/projects/:id/push_rule` |
| Create/update push rules | PUT | `/projects/:id/push_rule` |

### Other available Push Rules fields

| Field | Description |
|------|------|
| `commit_message_regex` | Regex the commit message must match |
| `commit_message_negative_regex` | Regex the commit message must not match |
| `branch_name_regex` | Regex branch names must match |
| `author_email_regex` | Regex the author email must match |
| `member_check` | Only project members may push (no external contributors) |
| `prevent_secrets` | Reject commits containing secrets/passwords |
| `max_file_size` | Maximum size of a single file (KB) |

### Branch naming regex (for git flow)

```json
{
  "branch_name_regex": "^(feature/.+--.+|fix/.+|release/\\d+\\.\\d+\\.\\d+\\.\\d+|develop|master)$"
}
```

Matches the team's branch conventions: `feature/<requirement-ID>--<description>`,
`fix/<description>`, `release/<four-segment version>`, `develop`, `master`.

> The `fix/.+` alternative is deliberately looser than `feature/.+--.+`: it accepts both
> `fix/<description>` and `fix/<requirement-ID>--<description>`. Which form a repository actually uses
> is decided by its branch strategy, not by this regex — `assembly-flow` requires the
> `<requirement-ID>--<description>` form so every assembled branch stays traceable to a requirement
> (see workflows.md §assembly-flow). Do not tighten the alternative to `fix/.+--.+`: that would break
> the strategies relying on the short form, and the traceability requirement is already enforced where
> it applies.

> A `release` branch name is **always four segments of pure digits** (e.g. `release/13.7.0.2`).
> The `-SNAPSHOT` / `-RELEASE` suffixes exist only in dependency versions inside the pom —
> **they never go into branch names**. A suffixed branch name would fail the regex above and be
> misread by the CI version-parsing logic.

## Project merge settings

### API endpoint

```
PUT /projects/:id
```

### Configurable fields

| Field | Type | Description |
|------|------|------|
| `merge_method` | string | Merge method: `merge` (merge commit) / `rebase_merge` / `ff` (fast-forward) |
| `squash_option` | string | Squash option: `default_off` (no squash by default) / `default_on` / `enabled` / `disabled` |
| `only_allow_merge_if_all_discussions_are_resolved` | bool | All discussions must be resolved before merging |
| `only_allow_merge_if_pipeline_succeeds` | bool | The pipeline must succeed before merging |
| `merge_requests_author_approval` | bool | Whether the MR author may approve their own MR |
| `merge_requests_disable_committers_api` | bool | Whether to disable the committers API |

```bash
cat > project.json <<'EOF'
{"merge_method":"merge","squash_option":"default_off","only_allow_merge_if_all_discussions_are_resolved":true,"only_allow_merge_if_pipeline_succeeds":true,"merge_requests_author_approval":false}
EOF
python scripts/gitops.py api put --path projects/:id --input project.json
```

## MR approval rules

> **Prerequisite**: the MR Approval Rules API requires GitLab Premium/Ultimate.

### API endpoints

| Operation | Method | Endpoint |
|------|------|------|
| View approval rules | GET | `/projects/:id/approval_rules` |
| Create an approval rule | POST | `/projects/:id/approval_rules` |
| Update an approval rule | PUT | `/projects/:id/approval_rules/:rule_id` |
| Delete an approval rule | DELETE | `/projects/:id/approval_rules/:rule_id` |

### Creating an approval rule

```bash
# Require at least 1 approver, with a designated approver group
cat > approval.json <<'EOF'
{
  "name": "Architecture team approval",
  "approvals_required": 1,
  "rule_type": "regular",
  "user_ids": [],
  "group_ids": [89460]
}
EOF
python scripts/gitops.py api post --path projects/:id/approval_rules --input approval.json
```

### Project-level approval settings

```bash
# Set the project-wide approval count (applies to all MRs)
echo '{"approvals_required":1}' > approvals.json
python scripts/gitops.py api post --path projects/:id/approvals --input approvals.json
```

## Tag protection

Prevents important tags from being deleted or overwritten by force push.

### API endpoints

| Operation | Method | Endpoint |
|------|------|------|
| List protected tags | GET | `/projects/:id/protected_tags` |
| Protect a tag | POST | `/projects/:id/protected_tags` |
| Unprotect a tag | DELETE | `/projects/:id/protected_tags/:name` |

### Protecting release tags

```bash
# Protect all semantic-version tags
echo '{"name":"v*.*.*","create_access_levels":[{"access_level":40}]}' > tag.json
python scripts/gitops.py api post --path projects/:id/protected_tags --input tag.json
```

## Project configuration example

The complete initialization script for a new project (git-flow with `develop`, an example):

```bash
# Run inside the target repository (the project path comes from origin), or add --project group/project

# 1. Create the develop branch
echo '{"branch":"develop","ref":"master"}' > branch.json
python scripts/gitops.py api post --path projects/:id/repository/branches --input branch.json

# 2. Protect master (singular access-level fields; see the warning in §Branch protection)
echo '{"name":"master","allow_force_push":false,"push_access_level":40,"merge_access_level":30}' > master.json
python scripts/gitops.py api post --path projects/:id/protected_branches --input master.json

# 3. Protect develop
echo '{"name":"develop","allow_force_push":false,"push_access_level":40,"merge_access_level":30}' > develop.json
python scripts/gitops.py api post --path projects/:id/protected_branches --input develop.json

# 4. Merge settings (pipeline must succeed + discussions must be resolved + no author self-approval)
echo '{"merge_method":"merge","squash_option":"default_off","only_allow_merge_if_all_discussions_are_resolved":true,"only_allow_merge_if_pipeline_succeeds":true,"merge_requests_author_approval":false}' > project.json
python scripts/gitops.py api put --path projects/:id --input project.json

# 5. Push Rules (requires Premium)
echo '{"commit_message_regex":"^(feat|fix|refactor|docs|chore|test|perf|ci|build|revert)(\\(.+\\))?: .+","commit_message_negative_regex":"^(Merge|Initial commit|Revert)","branch_name_regex":"^(feature/.+--.+|fix/.+|release/\\d+\\.\\d+\\.\\d+\\.\\d+|develop|master)$"}' > push_rule.json
python scripts/gitops.py api put --path projects/:id/push_rule --input push_rule.json
```

## Troubleshooting

| Symptom | Cause | Fix |
|------|------|------|
| PUT protected_branches returns 404 | Some GitLab versions don't support PUT updates | `api delete` the rule, then `api post` it again |
| Push Rules API returns 404 | Requires a Premium/Ultimate license | Use a client-side hook instead (prepare-commit-msg) |
| POST protected_branches returns 201 but the rule still shows Maintainers/Maintainers | the plural array form `push_access_levels: [{"access_level": 0}]` (and `allowed_to_push`) is silently ignored on GitLab 15.4.6; even an invalid value is not rejected | send the singular `push_access_level` / `merge_access_level` integers, then `GET` the rule and confirm |
| `merge_access_levels` has no effect | the plural array is ignored by this server version even when it arrives intact | use the singular `merge_access_level` in the `--input` body |
| `api` exits 2 with `当前目录不是 git 仓库或无 origin remote` | not inside a repository and no explicit project given | run inside the repository (origin), or add `--project group/project` |
| `api` exits 1 with `HTTP 401` / `HTTP 403` | token missing, expired, or insufficient scope | run `python scripts/config.py check`; re-run `setup` with a valid PAT (api scope); never put the token in the command line |
| `api` exits 1 with `HTTP 404` on `:id` paths | the `:id` replacement produced a path the token cannot see | verify `origin` points at the intended project, or pass `--project` explicitly |
