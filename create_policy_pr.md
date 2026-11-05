# Creating a policy PR

These rules apply to every push to this repo.

## Hard rules

- **Never push directly to `main`.** All changes reach `main` through a PR.
- **Never merge a PR.** Open it and stop. The user merges.
- **Use a new branch for each new test, cut from the latest `origin/main`.**
- **Bring back learnings, and only the code the final policy used.** Don't merge or cherry-pick another test's branch. If the final policy was built on an earlier iteration, through a warm start, an intermediate stage or an imported module, include that iteration's training code, `params/` and the model used. Name it in `MODEL_CARD.md` and the PR description. Leave out everything the final policy didn't use.
- **Stage files by explicit path, never with `git add -A` or `git add .`.** This folder holds untracked local work, such as `.claude/` and personal folders, that must stay out of the repo. Check `git status` and add only the files this test needs.

## Starting a test

```bash
git fetch origin
git switch -c <approach-name>/version-<n> origin/main
```

Example: `legs-only/version-7`.

## Before pushing: four checks

All four must pass before you push. If one fails, fix it or ask the user. Only tick a box after checking it in this session. If a check doesn't apply, for example on a PR with no new policy, mark it N/A and say why.

### 1. Do `deploy.yaml` and `agent.yaml` hold the parameters the policy was trained with?

They must come from the same run as the weights, not from an edit or an older run.

```bash
RUN=<path to the run folder>
diff submission/agent.yaml  "$RUN/params/agent.yaml"
diff submission/deploy.yaml "$RUN/params/deploy.yaml"
```

Any difference fails the check. Also confirm the velocity limits in `deploy.yaml`, as the README asks.

### 2. Is everything used for training in this push, along with `final.pt` and `final_weights.pt`?

- All training scripts, task registration, rewards and config are committed.
- If the policy was built on an earlier iteration, that iteration's training code, `params/` and the model used are committed, and `MODEL_CARD.md` describes the chain.
- Terrains are included. **`.gitignore` skips `logs/`, `analysis/`, `outputs/` and `xmls/scene_*`**, so a custom terrain or run folder won't be pushed unless you add it deliberately. Commit its generator, or force-add the files with `git add -f <path>`.
- `final_weights.pt` is the checkpoint the policy came from: `shasum submission/final_weights.pt "$RUN"/model_<iter>.pt`
- `final.pt` loads as TorchScript: `python scripts/export_final.py --check submission/final.pt`
- The code at this commit builds the same network as the weights, as the README's submission contract requires.

### 3. Has the deep scan found no identity details?

The scan looks for names of people, logins, cluster or institute names, home paths and emails. Delete any comment or text that reveals these. Rewrite paths so they don't contain a username.

The search terms are in `.git/info/identity-denylist`, one per line. That file is never pushed, so **never copy its terms into a tracked file, commit message, branch name or PR text**, including this one. Add new terms as they come up. If the file is missing, stop and ask the user to recreate it.

Commit first, then run this from the repo root. **Any output other than the two `==` headings fails the check**, apart from the expected case noted below.

```bash
LIST="$(git rev-parse --git-common-dir)/info/identity-denylist"
BASE=$(git merge-base origin/main HEAD)

echo "== text, file names and this branch's commits"
git grep -I -n -i -F -f "$LIST" HEAD
git ls-files | grep -i -F -f "$LIST"
git log -p "$BASE"..HEAD | LC_ALL=C grep -a -i -F -f "$LIST"
git grep -I -n -E '[[:alnum:]._%+-]+@[[:alnum:].-]+\.[a-z]{2,}' HEAD

echo "== inside checkpoints"
git ls-files '*.pt' | while read -r f; do
  unzip -p "$f" | LC_ALL=C grep -a -i -q -F -f "$LIST" && echo "HIT: $f"
done
```

The `git log -p` search covers text that was committed and later deleted on the branch. If it hits, rewrite the branch before pushing, because deleting the text in a new commit leaves it in the history.

The `@` search may flag addresses in the challenge's own files or licences. Those are fine. Anything that identifies our team is not.

Also read the PR title, branch name and description yourself. Git commit authors show the repo owner's GitHub handle, which is expected.

**Why checkpoints are scanned separately:** `.pt` files are zip archives with compressed members, so a plain grep can't see inside them. TorchScript `.debug_pkl` members record the absolute path of the Python environment used for export, including the username.

**If a checkpoint hits:** export again from a path with no username, or remove the `*.debug_pkl` members from a copy of the file. Removing them hasn't been tested on this repo yet, so verify the result: `export_final.py --check` must pass and outputs must match the original exactly on 1024 random inputs. Then update the checksums in `MODEL_CARD.md`.

### 4. Does `MODEL_CARD.md` correctly explain the algorithm used?

Read it against the code in this push. The approach, rewards, observations, curriculum, evaluation numbers, checksums and known limitations must describe this policy, with nothing left over from an earlier run.

## Opening the PR

Open it against `main`:

```bash
git push -u origin <branch>
gh pr create --base main --title "<title>" --body-file <file>
```

Then give the user the link and stop.

**Title:** `<approach-name>/version-<n>_<training date>_<training time>`, using the timestamp from the run folder.

Example: run `2026-11-04_20-01-37_legs_v6` becomes `legs-only/version-6_2026-11-04_20-01-37`.

**Description:** use this template. Write it in clear, natural language, as you would explain the work to a teammate.

````markdown
## Approach

What we actually did and why, in a few plain sentences. Say what changed
from the last attempt and what we learned from it.

```
short flow diagram of the real pipeline
input --> what we did --> result
```

## Results

What we measured and how. Say what was not run or tested.

## Checks

- [ ] `deploy.yaml` and `agent.yaml` hold the parameters it was trained with
- [ ] All scripts, terrains and training files are included, with `final.pt` and `final_weights.pt`
- [ ] Deep identity scan is clean, and identifying comments are removed
- [ ] `MODEL_CARD.md` correctly explains the algorithm used
````
