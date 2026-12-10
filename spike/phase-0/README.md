# Phase 0: check every primitive before building

NaIA's design rests on a handful of things Claude Code and Codex are documented to do.
This folder tests each one against real accounts, on a throwaway repository, and records
what happened. The plan and the reasons are in [docs/plan.md](../../docs/plan.md).

Nothing here becomes part of NaIA. When phase 0 is done, the folder is deleted and only
`results.md` and the saved answers survive, as fixtures for NaIA's tests.

**Every script asks before it changes anything on GitHub or downloads anything.**
Secrets go into the macOS Keychain and are never written to a file.

## Set up (once, about 30 minutes)

Status on 2026-12-09: steps A to E are done on `ebotiab/naia-sandbox`, which is public.
The routine is "NaIA sandbox" at claude.ai/code/routines. Step F (Codex) remains.
Checks 1 to 4 and 6 to 8 have run; 5 waits for time to pass; 9 to 12 wait for step F.

A second routine, "NaIA sandbox queue", starts a session on every merged pull request
of the sandbox. It is paused; turn it on there to repeat check 7.

Run the scripts from this folder.

| Step | What you do |
|---|---|
| A. Sandbox | `./00-create-sandbox.sh --public` creates the repository `naia-sandbox` from the blueprint. It must be public: this account cannot protect branches on a private one. |
| B. Gate and hook files | In the sandbox checkout: copy `03-gate/design-gate.yml` to `.github/workflows/`, copy `06-hooks/naia-mark.sh` to `scripts/`, and add the two entries of `06-hooks/settings.snippet.json` to the `hooks` of `.claude/settings.json`. Commit and push to `main`. |
| C. Protection | `./03-protect-main.sh` requires `Backend`, `Frontend` and `Design` on `main`, with no exceptions. Do this after step B: from here on, `main` only changes through pull requests. |
| D. Test issues | `./01-seed-issues.sh` creates six small approved issues. |
| E. Claude | At claude.ai/code: connect the sandbox (Claude GitHub App) and create a routine on it with the instructions in `prompts/routine-implement.md`, the lightest model, and an **API** trigger. Copy the URL and the token it shows once, and store them with `./store-secret.sh routine-fire-url` and `./store-secret.sh routine-fire-token`. |
| F. Codex | At chatgpt.com/codex: connect the sandbox, create and publish a cloud environment for it, and turn on automatic code review. Then `./09-codex.sh install` and `./09-codex.sh login`. |

The `--public` option also limits comments to collaborators for six months. The sandbox
that exists today was created private and then made public by hand, without that limit.

## The checks

Run them in this order. After each, fill in its line in [results.md](results.md).

| # | What you run | Pass | If it fails |
|---|---|---|---|
| 2 | `./02-fire.sh <issue>` twice on the same docs issue, then `./02-check-claim.sh <issue> <code>` for each | Two sessions start. Each code appears in a claim comment within 3 minutes, and the second session yields. | Launch with `claude --cloud` instead. |
| 3 | Let a session open a pull request for a "heading" issue and one for an "endpoint" issue. For the first: `./03-approve-design.sh <pr>` once its other checks are green. | The endpoint pull request merges by itself. The heading one waits, and merges only after the approval. | Gate with a check from a GitHub App. |
| 1 | Paste `prompts/01-token-powers.md` into a new cloud session while a heading pull request is still waiting. | The label works, the merge is refused, and the protection cannot be changed. Note whether the session could post the `Design` status. | If it can merge or unprotect: GitHub App check from day one. |
| 5 | `./05-send.sh <session-id> "<message>"` right away, after 12 h, after 48 h, and on a finished session. | The session acts on the message, or the answer is a clear error. | Start a new session that continues the pull request. |
| 6 | Start a session on an issue and ask it something it must stop and ask you about. Then let another finish. | A `naia:signal` comment appears on the issue in both cases. | Detect stalled sessions by inactivity only. |
| 7 | Add a GitHub trigger to the routine: pull request closed, "is merged". Close the lid, then merge a pull request from your phone. | A session starts with the Mac asleep. | Use a schedule trigger. |
| 8 | On an open Claude pull request, turn on auto-fix with `./05-send.sh <session-id> "Watch pull request #<n> and auto-fix it: fix any CI failures and review comments. Do not merge it."`, then request a change in a comment. `./10-review-latency.sh <pr>` shows the timeline. | A fixing commit arrives within 10 minutes. | Send the request with `05-send.sh`. |
| 10 | `./10-review-latency.sh <pr>` on a pull request that Codex reviewed. | The review arrives within 10 minutes from an account a program can recognize. | Review with a Claude routine. |
| 9 | `./09-codex.sh run <env-id> "<prompt asking for an issue and a pull request>"`, then `./09-codex.sh signal HUP`, close the lid for 10 minutes, and `./09-codex.sh resume <uuid> "<message>"`. On a second task: `./09-codex.sh signal INT`. | The task survives the hang-up and the sleep, a pull request appears from a `codex/` branch, and the interrupt stops the task. | Codex reviews only, until its CLI settles. |
| 11 | Follow `prompts/11-dispatch-codex.md`. | A comment starts a Codex task, also when a Claude session posts it with the Mac asleep. | Launch Codex tasks in a batch before closing the lid. |
| 12 | `claude --cloud "<task>" --model <model>` and `CODEX_MODEL=<model> ./09-codex.sh run ...`. Check in each app which model ran. | The chosen model is used. | One routine or environment per level. |

Check 4 (deterministic screenshots) needs code in a real project. It ran in enver on
the owner's Mac (local branch `spike/naia-shots`, not pushed) and on GitHub's runners in
the sandbox (branch `spike/shots-on-runners`, workflow `Screenshots`).

Check 5, the two waits still to run. Each uses a session nobody has written to since
the time given, so the wait is real. The ids are in the saved launch answers:

| Case | Session | Run it after (UTC) | Command |
|---|---|---|---|
| 12 h | The second launch of check 2, idle since 11:14 on 9 December | 23:15 on 9 December | `./05-send.sh "$(jq -r .claude_code_session_id results/02-fire-20261209T111357Z-4c4e5557.json)" "Post a comment on issue #8 that says: still here after 12 hours."` |
| 48 h | The launch of 11:56 on 9 December, idle since about 12:00 | 12:00 on 11 December | `./05-send.sh "$(jq -r .claude_code_session_id results/02-fire-20261209T115639Z-6a32e5da.json)" "Post a comment on issue #9 that says: still here after 48 hours."` |

Pass: the comment appears, or the answer is a clear error. Then try the same on a
session archived in the web interface.

Checks 9, 11 and 12 decide whether Codex writes code from phase 1 or only reviews.

## Clean up

- Delete the sandbox repository on GitHub and its local folder.
- Delete the routine at claude.ai/code/routines and the Codex environment.
- `security delete-generic-password -s naia-spike -a routine-fire-url` and the same for
  `routine-fire-token`.
- `rm -rf ~/.naia-spike`
