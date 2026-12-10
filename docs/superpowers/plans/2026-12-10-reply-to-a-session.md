# Answer a session's question Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The owner reads a parked session's question in "Needs you", answers with an option or his own words, and the session goes on.

**Architecture:** A session asks in a fixed comment form (`ask-the-owner` skill). NaIA reads comments with their author's association, derives the question and whether it was answered (pure functions), writes the owner's answer as a comment of his through `gh`, then tells the session with one fixed line through `claude -p --cloud`. Both acts are recorded before and after; the second can be repeated only by his press.

**Tech Stack:** as the earlier slices, plus the `claude` CLI (run as a subprocess, injected in tests).

**Spec:** [docs/superpowers/specs/2026-12-10-reply-to-a-session-design.md](../specs/2026-12-10-reply-to-a-session-design.md). One deviation, the builder's: `Question.can_tell` is dropped (the outcome `no_session` already says it after sending). One addition: `Task.session_url`, so the `unheard` card can offer "Open session".

Execution: native, by the session that wrote the design, then one independent review of the whole branch (`AGENTS.md`, "A second pair of eyes": this change acts for the owner).

## Global Constraints

- `require_owner` on `POST /api/reply` and `POST /api/tell`. Without the token or from a foreign `Origin`: 403, nothing read, written or sent.
- Only comments whose `authorAssociation` is `OWNER` are questions or answers.
- A session id reaches the CLI only when it matches `^(cse|session)_[A-Za-z0-9]{8,64}$`. Anything else is never passed: `claude --cloud <other>` creates a session.
- The CLI runs with no shell, `stdin` closed, in `~/.naia/tell/` (`NAIA_TELL_FOLDER`), for at most 60 seconds. Tests never run it (`Sender` is injected) and never touch `~/.naia` (`conftest.py`).
- Recorded before and after: `reply` (code: the question's id; detail `comment`) and `tell` (code: the question's id; detail `told`, `error` cut to 200 characters). Nothing is sent again by NaIA itself.
- His words go to GitHub with `-f` (never `-F`); a chosen option is quoted with a zero-width space after every `@`.
- Everything a session wrote is rendered as text. Limits: question 600 characters, why 300, an option 120, five options, details 4000, a formless question 2000; cut with "…".
- What the owner reads: one plain sentence, in `en.ts` and `es.ts`. A new screen state gets its picture in `frontend/e2e/screens.spec.ts`.
- `TOLD_WINDOW` 30 minutes; the same reply within 2 minutes or the same tell within 1 minute is refused (409).

## Review Focus

1. Someone who is not the owner comments `<!-- naia:question …` or `<!-- naia:answer …` on a public repository: no card, no "answered". (Task 1)
2. The question's marker carries `session=` followed by words, a flag (`--model`), or nothing: never passed to the CLI; the record's launch is used, else `no_session`. (Task 2)
3. Two presses of "Send answer", or two tabs: one comment on the issue. (Task 3)
4. GitHub does not answer while the comment is posted: `unknown`, the session is not told, nothing is posted again; the next read shows the truth. (Task 3)
5. The session edits its question between the card and the press, so the chosen option no longer exists: 409, nothing posted. (Task 3)
6. A question holding HTML, a link, markdown or 10 000 characters: shown as text, cut. (Tasks 1, 4)

---

### Task 1: Read questions and answers from GitHub

**Files:** modify `backend/src/naia/github.py`, `board.py`, `backend/tests/test_github.py`, `test_board.py`, fixtures under `backend/tests/fixtures/` that hold a GraphQL answer; create `backend/src/naia/questions.py`, `backend/tests/test_questions.py`.

**Interfaces (produced):**

```python
# github.py
class Comment(BaseModel):
    id: int                    # databaseId
    body: str
    association: str           # authorAssociation, e.g. "OWNER"
    created_at: datetime
class Unlabeled(BaseModel):
    label: str
    at: datetime
# Issue gains: comments: list[Comment] = [], unlabeled: list[Unlabeled] = []

# questions.py
QUESTION_MARK = "<!-- naia:question"
ANSWER_MARK = "<!-- naia:answer"
def is_session_id(value: str) -> bool
def answer_mark(question_id: int) -> str      # "<!-- naia:answer question=<id> -->"
class Option(BaseModel): label: str; recommended: bool
class Question(BaseModel):
    id: int; asked_at: datetime; text: str; why: str | None
    options: list[Option]; details: str | None; answered_at: datetime | None
class Asked(BaseModel):
    question: Question
    session: str | None        # a valid id from the marker, else None
    answer: int | None         # the answer comment's id
def latest_question(issue: Issue, blocked: Collection[str]) -> Asked | None

# board.py
Reason = Literal["design", "blocked", "unheard", "stuck", "stalled", "unmerged"]
# Task gains: question: Question | None = None; told: Told | None = None (Task 2 defines Told;
# until then the field is added in Task 3); session_url: str | None = None
```

- [ ] **Step 1: tests of `questions.py`** (`test_questions.py`), each building an `Issue` with comments:
  - the full form gives text, why, two options with the `(recommended)` one marked and the suffix removed, details, and `session` from the marker;
  - `(Recommended)` in any case; a second `(recommended)` is ignored;
  - no "Question" heading: the body after the marker is the text, no options;
  - "Options" missing: `options == []`;
  - limits: a 700-character question is cut to 600 ending in "…"; seven options give five; an option of 200 characters gives 120;
  - a marker comment whose association is `NONE` or `CONTRIBUTOR` is not a question; an `OWNER` one is;
  - `session=--model`, `session=make it blue`, no `session=`: `session is None`; `cse_015MWtKFqZhGTp9C5jVV6J3M` and `session_01AbCdEfGh` are kept;
  - answered: a later `OWNER` comment starting with `answer_mark(id)` sets `answered_at` and `answer`; the same from `NONE`, or for another question id, or placed before the question, does not;
  - two questions: the newest counts, and an answer to the older one does not answer it;
  - a blocked label removed after the question (in `unlabeled`, compared ignoring case): `None`; removed before it: still asked; another label removed after it: still asked.
- [ ] **Step 2:** run `uv run pytest tests/test_questions.py`: fails, no module.
- [ ] **Step 3:** implement `questions.py`. Sections split on lines starting with `### `; heading names compared ignoring case and surrounding spaces; an option is a line starting with `- `.
- [ ] **Step 4: tests of the snapshot** (`test_github.py`): a GraphQL answer with `databaseId`, `authorAssociation`, `createdAt` on comments and `timelineItems` with an `UnlabeledEvent` parses into `Issue.comments` and `Issue.unlabeled`; `claimed` still follows the claim marker; a closed issue (no `timelineItems`) parses with `unlabeled == []`. Update `QUERY` (open issues: `comments(last: 15) { nodes { databaseId body authorAssociation createdAt } }` and `timelineItems(last: 10, itemTypes: [UNLABELED_EVENT]) { nodes { ... on UnlabeledEvent { createdAt label { name } } } }`; closed issues: the same comment fields, `last: 1`) and `_issue`.
- [ ] **Step 5: tests of the board** (`test_board.py`): parked with an unanswered question: `needs_you`/`blocked` with `task.question` set; answered: `needs_you`/`unheard`; parked without a question: `blocked`, `question is None`; not parked but with an old question comment: `question is None`.
- [ ] **Step 6:** implement in `board.py`; run the three test files; commit (`✨ Read a session's question and its answer from the issue`).

### Task 2: Tell a session

**Files:** create `backend/src/naia/tell.py`, `backend/tests/test_tell.py`; modify `actions.py` (`Kind` gains `"reply"` and `"tell"`), `settings.py` (`claude_cli: Path | None = None`, `tell_folder: Path = Path("~/.naia/tell")`), `backend/.env.example`, `backend/tests/conftest.py` (`TELL_FOLDER` under `tmp_path`).

**Interfaces (produced):**

```python
ToldOutcome = Literal["delivered", "login", "gone", "refused", "unknown", "no_cli", "no_session"]
TOLD_WINDOW = timedelta(minutes=30)
class Told(BaseModel): at: datetime; outcome: ToldOutcome
class CliMissing(Exception): ...
class CliSilent(Exception): ...          # timeout, or it could not be run
Sender = Callable[[str, str], Awaitable[str]]   # (session id, message) -> what the CLI printed
def judge(printed: str) -> tuple[ToldOutcome, str]        # the outcome and the CLI's error, cut
def message(issue: int, comment: int) -> str
async def send_to_session(session_id: str, text: str) -> str   # the real Sender
async def tell_session(project: Project, issue: int, question: int, comment: int,
                       session: str | None, *, send: Sender, log: ActionLog,
                       clock: Callable[[], datetime]) -> Told
```

`message` is exactly: `The owner answered your question on issue #<n>, in comment <id>. Follow the ask-the-owner skill: check that the comment is his, then go on.`

- [ ] **Step 1: tests** (`test_tell.py`):
  - `judge`: `{"ok": true, …}` delivered; `{"ok": false, "error": "Session expired. Please run /login to sign in again."}` login; `"Session not found: cse_x"` and `"cloud session cse_x is archived and cannot accept new messages"` gone; another error refused; `""`, `"Sent to cloud session."`, `"[1]"` unknown; a 500-character error comes back cut to 200;
  - `tell_session` with a recording sender: sends `message(issue, comment)` to the marker's session and records `tell` `done` with `{"told": "delivered"}`;
  - `session=None` and a `done` launch of that issue in the record with `session_id`: that one is used; the record's id malformed, or no launch: `no_session`, the sender is not called, the row is `failed`;
  - the sender raises `CliMissing`: `no_cli`, `failed`; raises `CliSilent`: `unknown`, row `unknown`; raises anything else: `unknown`, the row is not left `started`;
  - a `tell` of the same issue started 30 seconds ago and not `failed`: `ActionProblem` 409, the sender is not called; after a `failed` one: it sends;
  - `send_to_session` with `claude_cli` set to a script in `tmp_path` that prints its arguments and working directory: the arguments are `--safe-mode -p <text> --cloud <id> --output-format json`, the directory is the tell folder, and `stdin` is at end of file; with `claude_cli` pointing nowhere: `CliMissing`; a script that sleeps past a patched timeout: `CliSilent` and the process is gone; `send_to_session("not an id", …)` raises `ValueError` before anything runs.
- [ ] **Step 2:** run: fails. **Step 3:** implement. The binary: `settings.claude_cli`, else `shutil.which("claude")`, else `~/.local/bin/claude` when it exists, else `CliMissing`. A non-zero exit with output is still judged by its output.
- [ ] **Step 4:** tests pass; commit (`✨ Tell a Claude cloud session that the owner answered`).

### Task 3: Answer from the API

**Files:** create `backend/src/naia/reply.py`, `backend/tests/test_reply.py`; modify `overview.py`, `api/routes.py`, `backend/tests/test_overview.py`, `test_guard.py`; regenerate `backend/openapi.json`, `frontend/src/api/schema.d.ts` (`make types`).

**Interfaces (produced):**

```python
# reply.py
Tell = Callable[[int, int, str | None], Awaitable[Told]]     # (question, comment, session)
class Replied(BaseModel): comment: str; told: Told           # the comment's address
def compose(question: int, option: str | None, text: str) -> str
async def reply_to_question(project, issue, question, option, text, *, fetch, run, tell, log, clock) -> Replied
async def tell_again(project, issue, *, fetch, run, tell, log, clock) -> Told

# routes.py
class Answer(BaseModel): repo: Repo; issue: int (gt 0); question: int (gt 0);
    option: str | None (1..120 chars); text: str (the rule of Wish.text, may be empty)
    # a validator: option or text, at least one
class TellAgain(BaseModel): repo: Repo; issue: int (gt 0)
def get_sender() -> Sender
POST /api/reply -> Replied      POST /api/tell -> Told
```

- [ ] **Step 1: tests of `reply.py`** with a GitHub stand-in (as `test_ask.py`) and a recording `tell`:
  - an option and words: one comment whose body is `answer_mark(q)`, a blank line, `**<label>**`, a blank line, his words; sent with `-f`; `tell` called with the question, the new comment's id and the marker's session; `Replied.comment` is `https://github.com/o/r/issues/7#issuecomment-<id>`; the record has `reply` `done` with the comment id;
  - words only: no bold line; an option only: no trailing text; an option holding `@someone` is quoted as `@​someone`;
  - 409 and no call to GitHub's comments when: the issue is not parked; it has no question; the question id is not the latest; it is already answered; `option` is not among the options now;
  - the same question replied 30 seconds ago (row `started` or `done`): 409; after a `failed` one: it posts;
  - GitHub times out: `ActionProblem` 502 with the doubt sentence, row `unknown`, `tell` not called; GitHub refuses: 502, row `failed`; an answer that is not an object with an integer `id`: the doubt, row `unknown`;
  - `tell` returns `login`: the reply still succeeds and carries it;
  - `tell_again`: answered and parked: reads `repos/o/r/issues/comments/<answer id>` and, when `author_association` is `OWNER`, `performed_via_github_app` is null and the body starts with the answer mark, calls `tell`; made through an app, or another association: 409, `tell` not called; not answered or not parked: 409.
- [ ] **Step 2:** fails. **Step 3:** implement `reply.py`.
- [ ] **Step 4: tests of the overview** (`test_overview.py`): an unanswered question with a `done` reply of that question in the record shows `unheard` with `answered_at` set; `unheard` with a `tell` `delivered` 5 minutes ago shows `in_progress`, `reason None`, `told` set; delivered 40 minutes ago: `unheard` with `told`; a `tell` whose detail says `login`: `unheard`, `told.outcome == "login"`; a `tell` row still `started`: `unknown`; a `done` launch with a `session_url` gives the task `session_url`; a record that cannot be read leaves the task as GitHub says. Implement in `_from_record`.
- [ ] **Step 5: tests of the routes** (`test_reply.py`, through the app with overridden dependencies): 200 with `Replied`; 422 for neither option nor text, a NUL in the text, an option of 121 characters; 404 for a repository not in the list; `ActionProblem` becomes its status with `detail`; the overview forgets the repository; `test_guard.py`: both routes answer 403 without the token and from a foreign origin, and nothing is called. Implement the routes; the real `tell` closes over `tell_session` with `get_sender()`.
- [ ] **Step 6:** `make types`; backend tests pass; commit (`✨ Answer a session's question through the API`).

### Task 4: The card

**Files:** create `frontend/src/reply/QuestionBlock.tsx`, `ReplyControl.tsx`, `ToldControl.tsx`, `frontend/e2e/reply.spec.ts`; modify `frontend/src/overview/DecisionCard.tsx`, `TaskCard.tsx`, `frontend/src/text/en.ts`, `es.ts`, `frontend/e2e/overview.ts` (`question: null`, `told: null`, `session_url: null` in `task()`), `frontend/e2e/screens.spec.ts`.

- [ ] **Step 1: browser tests** (`reply.spec.ts`, `mockApi`):
  - a parked task with a question shows "Claude stopped and asks:", the question, why, each option as a radio with "Recommended" on one, and a disabled "Send answer"; choosing an option enables it; sending posts `{repo, issue, question, option: <label>, text: ''}` with the token header;
  - an open question (no options): typing enables the button; the body has `option: null` and the words;
  - text that looks like markup (`<b>bold</b> [a link](https://example.com)`) is on the page as those characters, and the card holds no link to example.com;
  - a 409 answer shows its `detail` next to the button;
  - an `unheard` task says he answered and, with `told.outcome` `login`, the sentence that names `claude auth login`; "Tell the session again" posts `{repo, issue}`; "Open session" shows when `session_url` is set;
  - a task `in_progress` with `told` delivered says, on the board, that he answered and Claude goes on;
  - a parked task without a question is the card of today (its two sentences and "Open on GitHub").
- [ ] **Step 2:** fails. **Step 3:** implement. Data through `$api.useMutation('post', '/api/reply')` and `'/api/tell'`; errors with `detailOf`; options are `<input type="radio">` in a `<fieldset>` whose legend is the question; the session's text in `<p className="whitespace-pre-line">`, never `dangerouslySetInnerHTML`.
- [ ] **Step 4:** pictures in `screens.spec.ts`: a question with options (one chosen), an open question, an `unheard` card with the expired login. Stop any `make dev` first; run `npx playwright test e2e/reply.spec.ts e2e/screens.spec.ts`.
- [ ] **Step 5:** commit (`✨ Show a session's question as a card the owner can answer`).

### Task 5: The skill and the guides

**Files:** create `.agents/skills/ask-the-owner/SKILL.md`; modify `.agents/skills/take-a-request/SKILL.md` (step 6), `AGENTS.md` (between the project markers only), `docs/launch/README.md`.

- [ ] **Step 1:** write the skill: when to use it (a question only the owner can answer, before parking), the comment's exact form (spec, "How a session asks"), the commands in a cloud session (`gh api … /comments -F body=@<file>`, the `parked` label), "stop and wait", and what to do when the message arrives: read `repos/{owner}/{repo}/issues/comments/<id>`, go on only if `author_association` is `OWNER` and `performed_via_github_app` is null, else say so on the issue and keep waiting; then remove `parked`.
- [ ] **Step 2:** `take-a-request` step 6 points to the skill and keeps its own rule (write no code). `AGENTS.md`: the three modules in "Where the code is", the rule, and the lesson about `claude --cloud`. `docs/launch/README.md`: the new flow, the login that expires (`claude auth login`), `ask-the-owner` among the skills a project copies, and what stays unverified.
- [ ] **Step 3:** `make check-skills` passes (part of `make check`); commit (`📝 Teach sessions to ask the owner in the form NaIA shows`).

### Task 6: Checks, review, pull request

- [ ] `make fmt`, `make check`, `make e2e`, `make coverage` (cover the rule and error lines of the new modules).
- [ ] An independent agent reviews the diff against the issue-shaped summary of the spec; fix or answer what it finds.
- [ ] The follow-up issue (a fresh session for a task whose session ended), with `write-an-issue`, without `approved`.
- [ ] Ask the owner before the two real checks on the sandbox; then the pull request with `ship-a-change`'s sections, "Not verified" said plainly. It waits at the design gate: not merged by this session.
