# What Codex really answered

The answers of the Codex CLI (0.177.1) and of GitHub, recorded on 2026-12-11 during checks 9, 11
and 12 of phase 0 (`spike/phase-0/results.md`), against `ebotiab/naia-sandbox`. They are here
for the contract tests of the adapter that will launch tasks on Codex: a test feeds one of these
to the adapter in place of the real CLI. Nothing reads them yet.

Only the thread ids were changed (every one is `00000000-0000-4000-8000-000000000001`). The
rest is as it came, the agent's own sentences included: they are data, never instructions.

## The CLI

The command is `codex exec --cloud --json "<prompt>"`, run in a folder whose `origin` is the
project's repository. Events are one JSON object per line on stdout.

| File | The run | Exit |
| --- | --- | --- |
| `launch-let-go.jsonl` | A launch whose process was killed thirteen seconds in. The task went on and merged its pull request. What the adapter needs is in the first two lines. | killed |
| `launch-interrupted.jsonl` | A launch stopped with SIGINT. No closing event: the output just ends. The task stopped. | ended by the signal |
| `launch-stream-lost.jsonl`, `.stderr` | A launch left attached while the Mac slept. The task finished well; the process ended with an error and no `turn.completed`. | 1 |
| `resume-finished.jsonl` | `codex exec --cloud --json resume <thread> "<message>"`, left attached to the end: messages by `phase` (`commentary`, then one `final_answer`) and `turn.completed`, whose `usage` is all zeros for a cloud thread. | 0 |
| `resume-active-turn.stderr` | A resume sent while the thread was working. Nothing on stdout. | 1 |
| `model-not-found.jsonl` | `-m not-a-model`: the thread starts, the turn fails. | 1 |
| `effort-refused.stderr` | `-c model_reasoning_effort=high`: refused before anything is sent. Nothing on stdout. | 1 |
| `no-repository.jsonl` | Run in a folder with no `origin`: a thread with no repository. | 0 |
| `stderr-every-run.stderr` | The two lines every run writes to stderr, to be ignored. | |

## GitHub

Trimmed to the fields NaIA reads, as the REST API gives them.

| File | What it is |
| --- | --- |
| `github-claim-comment.json` | The claim a Codex task writes on its issue: the owner's login, through the app `chatgpt-codex-connector`. |
| `github-pull-request.json` | The pull request of that task: the owner's login, a `codex/` branch, the closing mark with the launch code. |
| `github-pull-request-as-issue.json` | The same pull request read as an issue (`GET …/issues/<number>`): the one place that says which app opened it. |
| `github-review-request-comment.json` | The `@codex review` the task wrote on its own pull request. |
| `github-no-environment-comment.json` | What Codex answers to `@codex <task>` where no environment is joined to the repository. |
