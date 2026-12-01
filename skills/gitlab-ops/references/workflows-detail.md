# Concrete Git Workflows

Step-by-step playbooks for the everyday flows. Which strategy a repository follows — and therefore
which `<BASE>` / `<TARGET>` to use — is resolved in [workflows.md](workflows.md); **never** skip that
resolution and infer a target branch from these examples.

## Workflow 1: Feature Branch Development

> `<BASE>` and `<TARGET>` are not fixed values; they are determined by the strategy resolved via
> `scripts/branch_strategy.py get`:
>
> | Strategy        | `<BASE>` (branch from) | `<TARGET>` (MR target)      |
> | --------------- | ---------------------- | --------------------------- |
> | `git-flow`      | `develop`              | `develop`                   |
> | `assembly-flow` | `master`               | `release/<four-segment version>` |
> | `github-flow`   | `master`               | `master`                    |
>
> Under `assembly-flow`, `fix/*` takes the same `<BASE>` and `<TARGET>` as `feature/*`, so this
> workflow applies to it unchanged apart from the branch name.

```
1. python scripts/branch_strategy.py get          # resolve the strategy; if UNSET (exit code 3), stop and guide confirmation
2. glab issue create --title "..." --label feature
3. git checkout -b <name per strategy> origin/<BASE>
4. <code, commit>
5. git push -u origin <feature branch>
6. glab mr create --fill --source-branch <feature branch> --target-branch <TARGET> \
     --no-editor --assignee @reviewer --label feature
7. <review, revise, push>
8. glab mr merge <iid> --remove-source-branch     # whether to --squash: see gitlab-mr.md §Merging an MR
9. glab issue close <iid> (automatic if the MR description already has Closes)
```

### Cutting a requirement branch (interaction the Agent MUST run)

`<BASE>` comes from the resolved strategy. **MUST NOT** ask the user to choose between `develop` and
`main`, and **MUST NOT** infer the base from the branches that happen to exist in the repository —
the registration in `config/settings.yaml` is the only authority.

1. Take the requirement ID from the requirement system **as-is** (e.g. `REQ-1234`). When it is not
   annotated in the source material, ask the user; MUST NOT fabricate one
2. Recommend a feature description derived from the requirement title: only `[A-Za-z0-9_-]`, words
   separated by underscores or hyphens (e.g. `data_preview`, `cron-tool`)
3. Assemble `feature/<requirement-ID>--<description>` (or `fix/` for an urgent production defect).
   The separator MUST be a **double hyphen**: requirement IDs contain hyphens themselves, so a single
   hyphen cannot mark the boundary, and the server-side Push Rule is `feature/.+--.+`
4. Show the proposed name and **wait for user confirmation** before creating the branch. The user may
   edit the description; the `<requirement-ID>--<description>` shape may not change

## Workflow 2: Hotfix

```
1. git checkout -b hotfix/critical-fix main
2. <fix, test>
3. git push -u origin hotfix/critical-fix
4. glab mr create --title "hotfix: ..." --label hotfix,urgent
5. <quick review>
6. glab mr merge <iid> --squash
7. glab release create v1.0.1.0 --ref main
```

> `hotfix/*` applies to `git-flow` and `github-flow` only: it branches from `main`/`master` and merges
> back into the trunk (`git-flow` additionally syncs back to `develop`).
>
> **Under `assembly-flow`, do not use `hotfix/*`** — the branch-naming Push Rule has no `hotfix/`
> alternative, so pushing one is rejected by the server (see gitlab-server-config.md §Branch naming
> regex). Use `fix/<requirement-ID>--<description>` instead: it is the `assembly-flow` counterpart of
> `hotfix/*`, and it assembles into `release/<four-segment version>` rather than merging straight into
> the trunk (see workflows.md §assembly-flow).

## Workflow 3: Code Review Automation

```
1. Get MR changes: glab mr diff <iid>
2. Analyze changed files
3. Add line-level comments: glab mr note create <iid> --file X --line Y -m "..."
4. Approve or request changes: /approve or /request_review @author
```

## Workflow 4: CI/CD Monitoring and Fixing

```
1. Check the pipeline: glab ci status
2. Locate the failed job: glab ci trace
3. Analyze the logs
4. Fix locally and push
5. Wait for the pipeline to rerun: glab ci status (confirm it turns green)
6. If it still fails: glab ci retry <pipeline-id>
```

## Workflow 5: Multi-Agent Parallel Development

```
Agent A: git checkout -b feature/auth origin/<BASE>
Agent B: git checkout -b feature/payment origin/<BASE>
Each develops → each opens an MR → reviewed and merged independently
Note: when multiple agents converge on the same <TARGET>, the one merging later must first sync
      the target branch before pushing (git merge origin/<TARGET> or rebase onto origin/<TARGET>)
```

## Workflow 6: Release Process

| Strategy        | Release path                                                                                       |
| --------------- | -------------------------------------------------------------------------------------------------- |
| `git-flow`      | `feature` → `develop` → `release/X.Y.Z.W` (stabilization period) → `main` + tag → back-merge into `develop` |
| `assembly-flow` | `feature` / `fix` → `release/<four-segment version>` (assembly) → `master` + tag; dropping a requirement means rebuilding the release |
| `github-flow`   | `feature` → `master`; the trunk is releasable as-is, tags are applied afterwards                   |

```bash
# Common wrap-up: after merging into the trunk, tag and clean up temporary branches
git tag -a v1.0.0.0 -m "Release 1.0.0.0" && git push origin v1.0.0.0
glab release create v1.0.0.0 --ref v1.0.0.0 --notes-file NOTES.md
git push origin --delete release/1.0.0.0
```

`gitops workflow start|commit|release` automates the strategy resolution and MR/Release creation of
these playbooks; use it when available instead of re-implementing the ordering by hand.
