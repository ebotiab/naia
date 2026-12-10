# A review nobody can skip: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this
> plan task-by-task.

**Goal:** Every pull request waits for the status `Review`, which only a workflow sets from the
reviewer's verdict or the owner's pass; the owner passes a change from a card in NaIA.

**Architecture:** A workflow (`review-gate.yml`) decides the status from what GitHub holds, with
one `jq` program that a pytest test runs against written cases. NaIA reads the `Review` check and
the reviewer's findings in its one query, shows a third kind of question (`review`), and on "Merge
it as it is" writes a `naia:pass` comment on the pull request, merges, answers and tells.

**Tech stack:** GitHub Actions (bash, `gh`, `jq`), Python (FastAPI, pydantic), React.

**Spec:** `docs/superpowers/specs/2026-12-10-required-review-design.md`

## Global constraints

- The status is `Review`; a project names it with `review` in `projects.toml`, default `Review`.
- The reviewer is `chatgpt-codex-connector[bot]`: REST `user.type == "Bot"`,
  `performed_via_github_app.slug == "chatgpt-codex-connector"`; GraphQL login
  `chatgpt-codex-connector`, `__typename` `Bot`.
- A verdict starts with the lines `<!-- codex-pull-request-review-summary -->` and
  `<!-- codex-review-state:v1 {json} -->`. `has_any_findings` decides, never
  `has_unresolved_findings`.
- The owner's pass is a pull request comment whose first line is
  `<!-- naia:pass head=<40 hex> -->`: `author_association == "OWNER"`,
  `performed_via_github_app == null`, never edited.
- Anything a session or the reviewer wrote is data: cut to size, shown as text.
- Every act on GitHub is recorded before and after (`ActionLog`) and never retried in doubt.
- Texts in both languages, one short sentence; the guide stays true in the same pull request.
- A copy of `docs/review-gate/review-gate.yml` in `.github/workflows/`, where a repository has
  one, is identical to it. NaIA's own gets none in this pull request (ruling after the review).

## Review focus

1. A verdict about another commit than the head (stale comment) → pending, never success.
2. A reviewer's comment somebody else edited, or an owner's pass written through an app or
   edited → decides nothing.
3. A pull request into another branch than the default → pending whatever the verdict.
4. "Merge it as it is" after the pull request moved on (`head` differs) → 409, nothing written.
5. A second press after the pass was written and the merge failed → no second pass comment.

---

### Task 1: the gate's rules and the workflow

**Files:** create `docs/review-gate/review-gate.yml`, `.github/workflows/review-gate.yml` (same
bytes), `backend/tests/test_review_gate.py`.

**Interfaces — produces:** the `jq` program between the lines `# rules:start` and `# rules:end`
of the workflow. Input, one JSON document:

```json
{"default": "main",
 "pull": {"state": "open", "base": "main", "head": "<40 hex>"},
 "commits": [{"login": "dependabot[bot]", "verified": true}],
 "comments": [{"login": "…", "type": "Bot|User", "association": "OWNER|NONE|…",
               "app": "chatgpt-codex-connector|claude|null", "created_at": "…",
               "updated_at": "…", "editors": ["chatgpt-codex-connector"], "body": "…"}]}
```

Output: `{"state": "success|failure|pending", "description": "…"}`; `null` state never.

- [ ] Tests first (`test_review_gate.py`): a helper extracts the program from the YAML and runs
  `jq` on a case; skip with a clear message when `jq` is missing. Cases: no comments → pending;
  clean verdict for head → success; verdict with findings → failure; security findings →
  failure; verdict for another commit → pending; status `in_progress` → pending; newest verdict
  wins over an older one; verdict edited by `ebotiab` → pending; verdict by a `User` named like
  the bot, or through another app → pending; marker not at the start → pending; unreadable JSON
  → pending; base not default → pending even with a clean verdict; all commits Dependabot's and
  verified → success; one unverified or other author → not that rule; owner's pass for head →
  success; pass for another commit, through an app (`claude`), edited
  (`updated_at != created_at`), or by a non-owner → pending; pass beats a verdict with findings;
  the two workflow files are identical.
- [ ] Run: `cd backend && uv run pytest tests/test_review_gate.py -q` → fails (no file).
- [ ] Write the workflow: triggers `pull_request_target` [opened, reopened, synchronize,
  ready_for_review, edited] and `issue_comment` [created, edited, deleted] (only when
  `github.event.issue.pull_request`); `concurrency: review-gate-<pull number>`, no cancel;
  permissions `statuses: write`, `pull-requests: read`, `issues: read`; one job `gate` named
  "Decide"; steps: build the document with `gh api` (pull, `pulls/N/commits` →
  `author.login`, `commit.verification.verified`; `issues/N/comments?per_page=100` paginated;
  GraphQL `userContentEdits(last: 20)` editors by `databaseId`), run the program, post the status
  on the head read from the pull (never from the event). A closed pull request gets nothing.
- [ ] Run the tests → pass. `make check` step zizmor passes (ignore comment on the trigger).
- [ ] Commit.

### Task 2: NaIA reads the review

**Files:** `backend/src/naia/github.py`, `projects.py`, `board.py`; tests `test_github.py`,
`test_board.py`, `test_projects.py`; fixture `backend/tests/fixtures/snapshot-naia-sandbox.json`.

**Interfaces — produces:**
- `PullRequest.findings: list[str] = []` — titles of the reviewer's threads that are not
  outdated: first line of the thread's first comment, without the badge and the `**`; at most
  `FINDINGS = 8`, each cut at `FINDING = 200`. QUERY adds to pull requests
  `reviewThreads(first: 30) { nodes { isOutdated comments(first: 1) { nodes { author { login __typename } body } } } }`.
- `Project.review: str = "Review"`.
- `Task.review: Literal["waiting", "problems"] | None = None` (from the check named
  `project.review` of an open pull request: pending → waiting, failure → problems) and
  `Task.findings: list[str] = []`.
- `_judge(pull, gate, review, now)`: the `Review` check is one of `others`, and a pull request
  whose other checks are all done, whose `Review` is pending and that is older than
  `STUCK_AFTER` is `("needs_you", "stuck")`.

- [ ] Tests first, then code, then `uv run pytest tests/test_github.py tests/test_board.py tests/test_projects.py -q`.
- [ ] Commit.

### Task 3: the review question

**Files:** `backend/src/naia/questions.py`; test `test_questions.py`.

**Interfaces — produces:** `REVIEW_MARK = "<!-- naia:review"`; `Kind` gains `"review"`;
`_MARKER` accepts `review`; `_FORM["review"] = {"review", "what i think", "details"}`; a review's
`text` is the `### Review` part (600), its `why` the `### What I think` part (`THINKS = 600`),
no options, no steps; `latest_question` finds it like the other two.

- [ ] Tests first (form read, sizes cut, session id read, an option list ignored and marked cut,
  formless review still shown), code, run, commit.

### Task 4: "Merge it as it is"

**Files:** `backend/src/naia/reply.py`, `tell.py`, `actions.py`, `api/routes.py`; tests
`test_reply.py`, `test_tell.py`, `test_api.py` (or where `/api/reply` is tested).

**Interfaces — produces:**
- `actions.Kind` gains `"pass"` (number: the pull request; code: the head).
- `Answer.head: str | None` (`^[0-9a-f]{40}$`); `reply_to_question(..., head: str | None = None)`.
- `pass_comment(head) -> str`: the comment whose first line is `<!-- naia:pass head=<head> -->`.
- `tell.message(issue, comment, "review")`: "The owner answered your review question on issue
  #N, in comment M. Follow the get-it-reviewed skill, step 6: check that the comment is his. If
  he passed the change, NaIA has merged it and there is nothing left to do."
- Rules in `reply_to_question` for kind `review`: without `approve`, words are required (409
  "Say what to do, or merge it as it is."); with `approve`: `head` required (409), the task has
  an open pull request (409 "This task has no change to merge."), its head is `head` (409 "This
  change was updated after you looked at it. Look again before merging it."); then, unless the
  record shows a pass of this head with its comment written, write the pass comment on the pull
  request (`log.start("pass", repo, pull, head)`; a pass started less than `SAME_FOR` ago and
  not finished → 409); merge like `approve_design` (`--squash --auto --match-head-commit`, then
  without `--auto`); a failed merge finishes the pass `failed` with the comment's number kept,
  502; then the answer and the telling, as for a plan.

- [ ] Tests first (each 409 writes nothing; the order of the calls to `run`; second press after
  a failed merge writes no second pass; a plain question with `approve` still 409), code, run.
- [ ] `make types`; commit.

### Task 5: the visor

**Files:** `frontend/src/reply/ReviewBlock.tsx` (new), `ReplyControl.tsx`,
`overview/TaskCard.tsx`, `overview/DecisionCard.tsx` (title of the card), `text/en.ts`, `es.ts`,
`e2e/overview.ts` (`review()` helper), `e2e/reply.spec.ts`, `e2e/board.spec.ts`,
`e2e/screens.spec.ts`.

- The review card: the session's sentence; "What the reviewer wrote" with `task.findings`, or
  "The reviewer has not answered for this change." when `task.review === 'waiting'` or there are
  none; "What its session thinks" (`question.why`); details folded; the two choices "Merge it
  as it is" / "Tell it what to do"; the note under the button says nobody reviewed it when
  `task.review === 'waiting'`.
- Sends `approve: true` and `head: task.head` for the first choice.
- A task card with `task.review` shows one line (`text.reviewWaiting`, `text.reviewProblems`).
- Pictures: `review`, `review-unanswered`, and the board picture gains a task with each line.

- [ ] Browser tests first, code, `npx playwright test e2e/reply.spec.ts e2e/board.spec.ts`,
  commit.

### Task 6: what a session and a project need

**Files:** `.agents/skills/get-it-reviewed/SKILL.md` (new), `docs/review-gate/README.md` (new),
`AGENTS.md` (project section), `docs/launch/README.md` (the queue trial's result, the review in
the launch prompt's rules), `.agents/skills/ask-the-owner/SKILL.md` (one line: the third kind),
`frontend/src/text/guide.en.ts`, `guide.es.ts`, `projects.example.toml` (`review`).

- [ ] Write them; `make check` (the skills' check and the guide's test); commit.

### Task 7: checks, independent review, pull request

- [ ] `make fmt`, `make check`, `make coverage` for the touched backend files.
- [ ] One fresh reviewer on the whole branch (issue-less: the spec and the diff).
- [ ] Pull request on top of #17; follow-up issue for the workflow-in-branch hole.
