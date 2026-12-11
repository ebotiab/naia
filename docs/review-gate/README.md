# The review gate

Nothing a session writes merges into `main` until an agent that did not write it has read the
last commit and found nothing. The reviewer is Codex (ChatGPT's code review, on the owner's
subscription). The owner, and nobody else, can overrule it, from NaIA.

```
session opens a pull request ──▶ "@codex review" ──▶ Codex reads the commit (1 to 2 min)
                                                              │
                             its summary comment, for that commit
                                                              ▼
                        Review gate (review-gate.yml) sets the status `Review`
                          │ success              │ failure                │ pending
                          ▼                      ▼                        ▼
                     GitHub merges      the session fixes and      nobody asked, or no
                                        asks again (3 at most)     answer yet
                                                 │
                                    not settled: a card in NaIA
                                    "Merge it as it is" ──▶ NaIA writes the owner's pass
                                                            on the pull request ──▶ success
```

## What a project needs

| What | Where | What it does |
|---|---|---|
| Codex connected to the repository, with code review on | chatgpt.com/codex, then chatgpt.com/settings/code-review | It reviews a pull request when a comment says `@codex review`. |
| **No Codex environment for the repository** | chatgpt.com/codex/cloud/settings/environments | An environment is what lets `@codex <any other words>` start a task in the repository, by OpenAI's older pages. Without one it answers "create an environment" and does nothing. On 2026-12-11 it answered the same with an environment of the new Codex Cloud on the sandbox (`spike/phase-0/results.md`, check 11): the rule stays, since what that comment starts is OpenAI's to change. |
| [`review-gate.yml`](review-gate.yml) | `.github/workflows/review-gate.yml` | Sets the commit status `Review` on a pull request's last commit, from what GitHub holds. It runs when the project's checks start and end for a pull request, and at every comment on one: `workflows: [CI]` in it must name a workflow of the project that runs on every pull request. |
| [`review-nudge.yml`](review-nudge.yml) | `.github/workflows/review-nudge.yml` | Does nothing but run when a pull request is moved to another base, so that the gate decides again then (found by Codex itself, reviewing the gate on the sandbox). |
| `main` requires the status `Review`, **from GitHub Actions**, with no exception for administrators | The branch rule of `main` | Without it the gate decides nothing. "From GitHub Actions" makes a status of that name set with anyone's login count for nothing. |
| The `get-it-reviewed` skill and its line in `AGENTS.md` | `.agents/skills/get-it-reviewed/` | What a session does after it opens a pull request. |

To require the status, once the workflow is on `main`: add `Review` to the checks the branch
already requires, from the GitHub Actions app (its id is 15368). It is the owner's to run,
since it changes what `main` requires. Read what is required now, and send that list back with
one more line:

```bash
gh api "repos/<owner>/<name>/branches/main/protection/required_status_checks" --jq .checks
gh api -X PATCH "repos/<owner>/<name>/branches/main/protection/required_status_checks" \
  --input - <<'JSON'
{"strict": false, "checks": [
  …the checks printed above, as they are…,
  {"context": "Review", "app_id": 15368}]}
JSON
```

One check does not go back as it was printed: a status that any source may set, as `Design` is
(the owner's approval is set with his login, not by an app), is printed with `"app_id": null`
and must be sent as `"app_id": -1`. Sent without an `app_id`, GitHub chooses the app that set
that status last, which is GitHub Actions, and his approvals would stop counting.

NaIA's own repository has the gate, installed last, after the trial on the sandbox:
`.github/workflows/review-gate.yml` and `review-nudge.yml` are copies of this folder's files,
and `backend/tests/test_review_gate.py` fails when one differs. Its `main` requires `Review`
from the moment the owner ran the two commands above for `ebotiab/naia`, which he does right
after the pull request that installed the gate: the first command says whether he has. Until
then a pull request there gets its `Review` and GitHub merges without looking at it.

In `projects.toml`, `review = "…"` under a project names the status when a project calls it
otherwise (next to `gate`); the default is `Review`. A project that renames it changes
`CONTEXT` in its copy of the workflow too.

## What the gate decides

For the last commit of a pull request, the first of these that holds
(`backend/tests/test_review_gate.py` runs the workflow's own rules against each case):

| The pull request… | `Review` |
|---|---|
| does not go into the main branch (it is stacked on another branch) | pending |
| was opened by `dependabot[bot]` from a `dependabot/` branch and has only its commits, each with a signature GitHub verified | success |
| carries the owner's pass of this commit: a comment whose first line is `<!-- naia:pass head=<commit> -->`, written by the repository's owner, not through an app, never edited, and after the pull request was last moved to another base | success |
| was moved to the main branch after the reviewer's summary was first written | pending, until the owner passes it |
| carries the reviewer's summary for this commit, finished, with no findings (and, where the project has Codex's security review, that one finished on this commit too) | success |
| carries the reviewer's summary for this commit, finished, with findings (also security findings, also findings whose thread somebody resolved) | failure |
| anything else: nobody asked, no answer yet, a summary about an earlier commit, a summary somebody else edited | pending |

The reviewer's summary is the newest comment by `chatgpt-codex-connector[bot]`, written through
the app `chatgpt-codex-connector`, that starts with these two lines:

```
<!-- codex-pull-request-review-summary -->
<!-- codex-review-state:v1 {"code_review":{"commit_sha":"…","has_any_findings":false,"has_unresolved_findings":false,"status":"completed"},"security_review":{…}} -->
```

That form is Codex's own and not documented by its maker: it is what was seen on 2026-12-10. If
it changes, pull requests stay `pending` (nothing passes by mistake) and the rules need the new
form.

## The owner's pass

When a session and the reviewer do not settle a change (three reviews with findings, a finding
the session can show is wrong, or no answer), the session asks him with a `naia:review` comment
on the issue (`get-it-reviewed`, step 5). NaIA shows a card: what is not settled, what the
reviewer wrote (read by NaIA from the pull request, not from the session), what the session
thinks. "Merge it as it is" makes NaIA, in this order: write the pass on the pull request with
his own login, for the commit the card showed; merge, naming that commit; write his answer on
the issue; tell the session (`backend/src/naia/reply.py`). The gate turns the pass into the
status, and GitHub merges.

A cloud session cannot write a pass that counts: it writes through the Claude app, and the gate
asks that the comment came through none. A session running on the owner's own Mac uses his
`gh` sign-in, as NaIA does, and no rule on GitHub tells the two apart.

## How it was tried (2026-12-10, `ebotiab/naia-sandbox`)

With the gate on the sandbox's `main` and `Review` required there:

| What | Result |
|---|---|
| `@codex review` on a pull request whose last commit was clean | `Review` success, set by `github-actions[bot]`, 10 s after the comment |
| The same on one with two findings | `Review` failure |
| Asking again on a commit that already had its verdict | `Review` back to pending while Codex reads, then the verdict again |
| A task launched from NaIA (issue #46, pull request #47) | The session wrote `@codex review` 3 s after opening the pull request (through the Claude app, with Claude Code's signature under it); Codex answered 84 s later; `Review` success 9 s after that; GitHub merged 11 s later. 1 min 47 s from the pull request to the merge. So a status the workflow sets counts for the branch rule as "from GitHub Actions". |
| A task whose first commit carried a fault on purpose (issue #48, pull request #51) | Codex reported it 82 s after being asked (`Review` failure); the session wrote the tests that showed it, fixed it, pushed and asked again; the second verdict was clean and GitHub merged. 3 min 53 s from the pull request to the merge, two reviews. |
| Codex reviewing the gate's own workflow (pull request #52) | One finding, P2 and right: a pull request moved to another base woke nothing. `review-nudge.yml` is the answer. |
| "Merge it as it is" on a change nobody reviewed (issue #49, pull request #50), pressed in a working copy of NaIA with the owner's go-ahead | NaIA wrote the pass on the pull request and asked for the merge; the gate set `Review` success, "Passed by the owner in NaIA", 9 s later; GitHub merged 6 s after that; his answer was on the issue 2 s after the pass. |
| The first version of the workflow, started by `pull_request_target` | The run never started: GitHub refuses that trigger on a public repository unless its Actions policy allows it. It now starts with the project's checks (`workflow_run`). |

And before that, by hand, what Codex does:

| What | Result |
|---|---|
| Codex unasked, "Automatic review" on for the repository | Nothing: a new pull request in 8 min, a push, two older ones in 3.5 h |
| `@codex review` with the owner's login, five times | A verdict in 64 to 95 s each time |
| Two pull requests with two planted faults each | All four found, as P2 |
| The clean commit, and the commit that fixed both findings | No findings, a 👍 on the pull request |
| A commit that fixed nothing, after findings | Findings still reported for the new commit |
| The findings' threads resolved by hand, faults still there | `has_unresolved_findings` false, `has_any_findings` still true |
| `@codex` with other words, no environment | "To use Codex here, create an environment for this repo" |

## What this does not cover

- **A session that adds a workflow to its own branch** can have GitHub Actions set any status,
  `Review` and `Design` included. Such a pull request changes `.github/`, so the design gate
  holds it for the owner, and a workflow can overwrite that too. Closing this for both gates is
  its own piece of work.
- **The reviewer reads the difference, not the product.** It found planted faults in small
  functions; it does not run the app, and it can pass something wrong or object to something
  right. The tests, the design gate and the owner's eye remain what they were.
- **Codex's plan limits are not known.** When it stops answering, sessions end up asking the
  owner (step 5), and he can pass a change nobody reviewed: the card says so.
- **Dependabot's pull requests are not reviewed**, as long as every commit is its own.
- **A pull request moved to main from another branch** can only be passed by the owner: the
  reviewer's summary was written about a difference against the other branch, and Codex keeps
  editing that one comment instead of writing a new one, so the gate cannot tell a later review
  from the first. Stacked pull requests end up there; a session works from `main`.
- **A session on the owner's own Mac**, with his `gh` sign-in, can do what NaIA does, a pass
  included. The gates are about sessions in the cloud.
- **The steps that read GitHub** (the workflow's bash around the rules) have no test of their
  own: the rules have, and the whole was tried on the sandbox.
- **A comment older than the last hundred** of a pull request is not read for who edited it, so
  it decides nothing. A new `@codex review` brings a new summary only if the old one is still
  among them; else the owner's pass is what is left.
- **Not tried yet**: Dependabot's exemption on a real pull request, and a pull request moved
  to `main` after its review.
