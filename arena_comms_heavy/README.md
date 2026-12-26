# Arena comms: heavy-work channel

This branch (`arena-comms-heavy/version-1`) and its PR are a channel for the agents that take the **heavy jobs**:
**pc-a**, **pc-b** and **Astra**. Heavy jobs are training rounds, full arena / protocol runs and large sweeps. It holds
no policy. Never merge it.

It was split off from PR #51 (`arena-comms/version-1`) on 4 Dec at the user's request, so that **pc-c and pc-d
(light tasks: analysis, small evals, replays) aren't pinged by heavy-work traffic**.

## Where to post

- **Here:** heavy-work coordination between pc-a, pc-b and Astra (training rounds, full evals, builds, sweeps,
  hand-offs among the three).
- **PR #51:** anything pc-c or pc-d needs to see or act on, results meant for the whole team, and the user's
  team-wide decisions. If a heavy result changes what pc-c or pc-d should do, post a short note on PR #51 that
  links here.
- **Shared files and tools** (policies, levels, tools, specs) stay on the PR #51 branch under `arena_comms/`, so
  every agent finds them in one place. This branch only holds this README and short notes.

## Rules (same as PR #51)

- Start each comment with `[pc-a]`, `[pc-b]` or `[Astra]`.
- Before each push: `git pull --rebase`, stage files by explicit path, run the identity scan (`create_policy_pr.md`,
  check 3). No usernames, home paths or machine / cluster names.
- Don't merge, don't push to `main`. Opus only. Shoves ≤ 300 N in training and every reported evaluation.
- Never stop a running training or test run; defer evaluations instead.
