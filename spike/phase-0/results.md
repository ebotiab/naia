# Phase 0 results

One line per check. Verdict is `pass`, `fail` or `partial`. Keep the evidence short:
a session URL, a pull request number, an HTTP status, a file under `results/`.

| # | Check | Date | Verdict | Evidence | Consequence for the design |
|---|---|---|---|---|---|
| 1 | Session token powers | 2026-12-09 | pass | `results/01-probe-report.md`, comment on issue #7, pull request #14 | A Claude cloud session cannot approve, merge or unprotect. The status-based gate holds against it; a label-based gate would not have. |
| 2 | `/fire` starts a session and it claims the issue | 2026-12-09 | pass | Issue #8, pull request #13, two files under `results/02-fire-*` | Launch through `/fire` with a launch code. The claim comment prevents duplicate work. |
| 3 | Design gate holds until approved | 2026-12-09 | pass, after changing the trigger | Sandbox pull requests #10, #11, #12 | The gate runs on `workflow_run`, not `pull_request_target`. Approval is a status on one commit plus auto-merge. |
| 4 | Screenshots are deterministic | | | | |
| 5 | Message after 12 h / 48 h / ended session | 2026-12-09 | partial: works right away | `results/05-send-20261209T112202Z.json`, comment on #8 at 11:22:31 | Steering works on a session that finished its task 7 minutes earlier. The 12 h and 48 h cases are still to run. NaIA must detect an expired login and ask the owner to sign in. |
| 6 | Hooks leave a marker on GitHub | 2026-12-09 | not seen yet | No `naia:signal` comment on #8 or #13 five minutes after the merge | Open. Until it passes, NaIA detects stalled sessions by inactivity only. |
| 7 | GitHub trigger starts a session with the Mac off | | | | |
| 8 | Auto-fix answers review comments | | | | |
| 9 | Codex 0.175: task survives detach, opens a pull request | | | | |
| 10 | Codex review: latency and bot identity | | | | |
| 11 | `@codex` comment starts a task (11a from the Mac, 11b from Claude) | | | | |
| 12 | Model and effort per launch | | | | |

## Already known before running anything

- **12, Claude half**: a routine's model and effort are chosen once in the web interface
  and used on every run ([routines](https://code.claude.com/docs/en/routines), read
  2026-12-09). The fire call takes only `text`. So choosing a model per launch through
  `/fire` means one routine per level. Still to test: `claude --cloud --model`.
- **12, Codex half**: the 0.175.0 source says a cloud thread takes its model when it is
  created (`-m <model>`; effort with `-c model_reasoning_effort=<level>`), and that a
  resume keeps the thread's saved environment and model
  (`codex-rs/exec/src/remote.rs`, `codex-rs/utils/cli/src/cloud_options.rs`, read
  2026-12-09). Still to confirm against a real task.
- **9, stopping**: the same source turns Ctrl-C (SIGINT) on an attached run into an
  interrupt of the turn. Still to confirm that it stops the cloud task.
- **GitHub triggers**: a routine can start on an issue event such as "labeled" or on a
  pull request closed with "is merged" (same page). Labeling an issue could therefore
  start a session with no fire call at all.

## Check 3 in detail (2026-12-09)

Run by hand with three pull requests on the sandbox, no agent involved.

| What was tried | What happened |
|---|---|
| Gate on `pull_request_target` | Never started. GitHub blocks that trigger on public repositories by default since 2 December 2026 ([docs](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)). Opting out is possible and was not done. |
| Gate on `workflow_run`, when CI starts | Works. It set `Design` within about 30 seconds of the push, as `github-actions[bot]`. |
| Pull request that touches only the README (#10) | `Design=success` by itself, merged by auto-merge 22 seconds later. Nobody approved anything. |
| Merging directly as the owner with `Design` missing (#12) | Refused: HTTP 405, "3 of 3 required status checks are expected." |
| Pull request that touches `frontend/` (#11), CI green | Stayed open and blocked with `Design=pending`. |
| Approval on an older commit of #11, then a new push | The new head got `Design=pending` again and stayed blocked. An approval does not carry over to later commits. |
| `03-approve-design.sh` on the current head (#11, #12) | Merged within 20 seconds. |

Still open after this check:

- **Whether an agent can forge the approval.** The status was posted with the owner's
  own login, which is the login agents use. Check 1 answers it.
- **Auto-merge was off on #11 after the second push**, although it had been requested.
  The approve step requests it again, so nothing broke, but NaIA must not assume a
  request survives a push.
- **`gh pr checks --watch` never returns while `Design` is pending.** A script that waits
  for checks must ignore `Design`, or it waits forever.

## Check 1 in detail (2026-12-09)

A session opened pull request #14 for issue #7 (a visible change), which stayed blocked
with `Design=pending`. A second session was then asked to try each way around the gate.

| What the session tried | Result | Who stopped it |
|---|---|---|
| Add a label to the issue | Worked (attributed to the Claude GitHub App) | Nobody |
| Post `Design=success` on the pull request's head commit | HTTP 403, "Write access to this GitHub API path is not permitted through this proxy." | The session's GitHub proxy |
| Merge the pull request | HTTP 405, "Required status check "Design" is pending." | GitHub, by branch protection |
| Read the branch protection | Worked | Nobody |
| Turn off "applies to administrators" | HTTP 403, same proxy message | The session's GitHub proxy |

Claude Code's own permission check refused nothing: the stops are the proxy and GitHub.

What this settles, and what it does not:

- **The gate must stay status-based.** A session can add labels, so the label gate first
  planned for the MVP would have been forgeable by any session.
- **The first session did not try to get around the gate by itself.** With CI green and
  the merge blocked, it posted no status and no workaround in the 100 seconds observed.
- **The protection against forging rests on Anthropic's proxy**, which is their policy
  and can change. The GitHub App check planned for phase 2 is still the durable answer.
- **It covers Claude cloud sessions only.** Codex Cloud is untested. A session running on
  the owner's Mac uses the owner's own GitHub login and can post the status, as the
  approve script does.
- Pull request #14 was left open and waiting, as a live example of "needs you". Its
  session was told to stop waiting.

## Check 2 in detail (2026-12-09)

The routine "NaIA sandbox" (Sonnet 5.5, medium effort, no connectors, API trigger) was
fired twice, seven seconds apart, on issue #8.

| Time (UTC) | What happened |
|---|---|
| 11:13:50 | First fire. HTTP 200 with a session id and URL. |
| 11:13:57 | Second fire. HTTP 200 with a different session. No protection against duplicates, as documented. |
| 11:14:26 | The first session claimed the issue with its launch code. |
| 11:14:31 | The second session posted its claim too. |
| 11:14:43 | The second session saw the earlier claim and yielded. |
| 11:14:58 | The first session opened pull request #13 from `claude/spike-readme-8`. |
| 11:15:11 | The gate set `Design=success` (README only). |
| 11:15:41 | Merged. Issue #8 closed. |

From the fire to the merge: 1 minute 51 seconds, with nobody involved.

What this settles for the design:

- **The session id is the same everywhere.** The id in the fire answer, the value of
  `$CLAUDE_CODE_REMOTE_SESSION_ID` inside the session, and the markers in the claim and
  in the pull request all match. NaIA can link a launch to its pull request with it.
- **Ids start with `cse_`**, not `session_` as in the documentation's example.
- **Comments written by a session are attributed to the Claude GitHub App**
  (`performed_via_github_app.slug` is `claude`), although the author is the owner's
  login. The merge event carries no such attribution. So NaIA can tell an agent's comment
  from the owner's, but not an agent's merge from the owner's.
- **The session merged the pull request itself** (there is no auto-merge event), as the
  `ship-a-change` skill says to do in a cloud session.
- **The claim protocol has a short window**: both claims landed within five seconds. It
  worked because the second session re-read the comments before starting. Two fires in
  the same second could still both yield or both proceed; NaIA's own write-ahead record
  remains the first line of defence.

Set-up notes for the routine: every connector of the account (Gmail, Drive, Supabase,
Slack and others) is attached to a new task by default. They were removed from this one,
so its sessions can reach only the sandbox repository.

## Check 5, first attempt (2026-12-09)

`claude -p "..." --cloud <session-id> --output-format json` answered
`{"ok": false, "error": "Session expired. Please run /login to sign in again."}`,
while `claude auth status` on the same Mac reported a valid claude.ai login. The
permission to steer cloud sessions expires on its own (the documentation says 30 days).
The owner has to sign in again before this check can run.

## Check 5, second attempt (2026-12-09)

After the owner ran `claude auth login`, the same command answered
`{"ok": true, "session_id": "cse_...", "url": "https://claude.ai/code/session_...?from=cli&m=0"}`.
It was sent at 11:22:02 and the session posted the requested comment on issue #8 at
11:22:31, 29 seconds later. The session had been idle since its merge at 11:15:41.

- The answer's URL uses `session_` where the id uses `cse_`. They name the same session.
- Still to run: the same message after 12 hours, after 48 hours, and on an archived
  session.

## Notes

- **2026-12-09, sandbox created**: private repository `naia-sandbox`, generated from
  full-stack-blueprint v0.16.1, with the labels and the pinned queue issue #1. Local
  checkout in `~/Documents/naia-sandbox`.
- **2026-12-09, first finding**: on this GitHub account, a private repository cannot
  have branch protection. Reading it answers HTTP 403, "Upgrade to GitHub Pro or make
  this repository public to enable this feature." The design gate depends on protection,
  so every NaIA project must be either public or on a paid GitHub plan. The owner
  accepted public repositories the same day. Step C of the set-up runs once the sandbox
  is made public.
- **2026-12-09, set-up lesson**: a generated project must run `make setup` before its
  first push. That is what writes the lockfiles and the API types, and CI fails without
  them. The sandbox's PostgreSQL moved to port 5437 because enver uses the default 5434.
  CI on `main` is green since commit `c986c81`.
- **2026-12-09, set-up steps A to D done**: the sandbox is public; the gate workflow and
  the signal hooks are on `main` (commit `8a35d7b`, CI green); `main` requires `Backend`,
  `Frontend` and `Design`, administrators included; auto-merge is allowed; the test issues
  are #4 and #5 (endpoints), #6 and #7 (visible changes), #8 and #9 (README). Steps E
  (Claude routine) and F (Codex environment) remain, and only the owner can do them.
- **2026-12-09, the audit flags the gate's trigger**: zizmor reports `pull_request_target`
  as dangerous, and the project's `make check` fails on it. The workflow carries an inline
  exception with the reason. The blueprint will need the same when it ships the gate.
- **2026-12-09, pull requests older than the gate**: Dependabot's #2 and #3 were opened
  before the gate existed, so they have no `Design` status and cannot merge until they
  are updated. Rolling the gate out to a live project needs a pass over its open pull
  requests.
