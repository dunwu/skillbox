# Local Git Recovery and Troubleshooting

Undo, recovery, and failure handling for local git operations. Day-to-day commands
(clone, diff, log, branch, merge/rebase, cherry-pick, stash, commit conventions, hooks, tags)
are in [git-local.md](git-local.md).

## Undo and Recovery

### Decision Tree

```
What do you need to undo?
├── Unstage (keep changes) → git reset HEAD <file>
├── Discard working-tree changes → git checkout HEAD -- <file> / git restore <file>
├── Undo the last commit (keep changes staged) → git reset --soft HEAD~1
├── Undo the last commit (keep changes in working tree) → git reset --mixed HEAD~1
├── Undo the last commit (discard all changes) → git reset --hard HEAD~1 (dangerous!)
├── Create a reverse commit (safe, does not rewrite history) → git revert <commit>
├── Undo a merge → git revert <merge-commit> -m 1
├── Undo a rebase/merge → git reset --hard ORIG_HEAD
├── Recover an accidentally deleted commit/branch → git reflog → git reset --hard <sha>
└── Amend the last commit message → git commit --amend -m "new message"
```

`git reset --hard` and `git branch -D` are in the 🛑 red-line table of
[SKILL.md](../SKILL.md) §Safety Rules; confirm with the user first, and
stash or cut a backup branch before running them.

### reflog — the Last Safety Net

`git reflog` records every movement of HEAD; even commits that have been reset or branches that have
been deleted can be recovered.

```bash
# View HEAD history
git reflog

# Example output:
# a1b2c3d HEAD@{0}: checkout: moving from feature to main
# e4f5g6h HEAD@{1}: commit: fix: fix login logic
# i7j8k9l HEAD@{2}: checkout: moving from main to feature

# Restore to any historical state
git reset --hard e4f5g6h

# Recover an accidentally deleted branch
git reflog  # find the commit SHA before deletion
git checkout -b recovered-branch <sha>
```

**Key point**: reflog only keeps local operations (90 days by default); it does not track file
content changes and does not record cross-repository operations.

### ORIG_HEAD

Before performing dangerous operations such as merge or rebase, Git saves the original HEAD to
`ORIG_HEAD`.

```bash
# Undo a just-completed rebase or merge
git reset --hard ORIG_HEAD
```

### Committed to the wrong branch

```bash
# Accidentally committed to main: move the commit to a new branch, then rewind main
git branch feature/correct-branch  # create a new branch at current HEAD
git reset --hard HEAD~1            # move main back one commit
git checkout feature/correct-branch # switch to the correct branch
```

## General Troubleshooting

| Symptom | Cause | Fix |
|------|------|------|
| detached HEAD | Checked out a commit instead of a branch | `git switch <branch>` to return to a branch |
| merge conflict | Both sides changed the same spot | Edit manually → `git add` → `git commit`/`rebase --continue` |
| rebase conflict | History conflicts during rebase | Edit manually → `git add` → `git rebase --continue`; abort with `git rebase --abort` |
| fatal: not a git repository | Not in a repository directory | `cd` to the repository root |
| permission denied (publickey) | SSH key not configured | Test with `ssh -T git@host`; check `~/.ssh/` |
| fatal: refusing to merge unrelated histories | The two repositories share no common ancestor | `git merge --allow-unrelated-histories` (use with caution) |
| Accidentally deleted a branch / misused reset | Performed a destructive operation | Find the SHA via `git reflog` → `git reset --hard <sha>` |
| push rejected (non-fast-forward) | The remote has new commits | Retry after `git pull --rebase` |
| push rejected after amend | rebase/amend rewrote an already-pushed SHA | Create a new commit instead of modifying pushed ones; avoid amending pushed commits on shared branches |
| LF/CRLF differences | Inconsistent line endings across platforms | Configure `.gitattributes`; `git config core.autocrlf` |

Authentication failures, glab errors, and server-side disaster recovery are covered in
[troubleshooting.md](troubleshooting.md).
