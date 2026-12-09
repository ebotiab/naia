# Approve and launch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** From NaIA the owner approves a visible change (which merges it) and launches an approved task in a Claude cloud session; bot updates stop flooding the inbox.

**Architecture:** Two write routes join the read-only API. Each re-reads GitHub before acting, records its intent in a local SQLite log before the side effect and its outcome after, and is reachable only with a per-start token the visor fetches from the same origin. Approving posts the gate's commit status on the exact commit the owner saw and asks GitHub to merge; launching fires the project's Claude routine once, with a launch code, and never retries.

**Tech Stack:** as slice 1, plus `sqlite3` (standard library), `httpx` (already a dependency) and the macOS `security` CLI.

**Spec:** [docs/plan.md](../../plan.md), "Arquitectura recomendada" items 4, 8, 9, 10, 11. Evidence: [spike/phase-0/results.md](../../../spike/phase-0/results.md), checks 1, 2, 3, 7; the scripts `spike/phase-0/02-fire.sh` and `03-approve-design.sh` are the reference for the two calls.

Slice 2 of phase 1. Not in it: before/after screenshots, asking for changes, Codex, model and effort per launch, stopping a session.

## Global Constraints

- Everything in slice 1's plan still holds (local only, English code, both languages, plain sentences, `make check` green per task).
- A route that changes anything requires the header `X-NaIA-Token` with the token of this start of the API, and refuses an `Origin` that is not the visor's. Without them: 403, nothing done.
- A write is recorded before it happens (`started`) and after (`done`, `failed`, or `unknown` when NaIA cannot tell). The log is `~/.naia/naia.db` (`NAIA_DATA_FILE`).
- The routine's token is read from the macOS Keychain for each launch and appears nowhere else: not in a log line, a trace, an exception, a response or the database.
- A launch is sent once. No retry, whatever the answer; an unknown outcome tells the owner to look at claude.ai/code first.
- Approval is a commit status named by the project's `gate` on one commit, never a label. NaIA approves only a pull request that is, on a fresh read, green and waiting at the gate, on the commit the visor showed.
- The fire URL must start with `https://api.anthropic.com/`; anything else is refused before the token is read.

## Review Focus

1. A page on another site posts to `127.0.0.1:8000/api/approve` or `/api/launch` (no token, wrong token, foreign `Origin`, form content type): 403 or 422 and no call to GitHub or Anthropic. (Task 2, 3, 4)
2. The pull request got a new commit, went red, or was merged between the owner seeing the card and pressing approve: 409 with one plain sentence, no status posted. (Task 3)
3. The status is posted and the merge then fails: the log says `failed`, the answer says what happened, and the card stays. (Task 3)
4. A double click, or two tabs, on launch: one session. The fire call times out or answers 5xx: `unknown` or `failed`, no second call, and the token is in no message. (Task 4)
5. The Keychain has no entry, or the entry's URL is not Anthropic's: one plain sentence, no request sent. (Task 4)

---

### Task 1: Bot updates as one card per project

**Files:** modify `backend/src/naia/github.py`, `board.py`, tests; `frontend/src/overview/useOverview.ts`, `NeedsYou.tsx`, `Frame.tsx`, `text/en.ts`, `text/es.ts`; create `frontend/src/overview/UpdatesCard.tsx`, `frontend/src/overview/inbox.ts`, `inbox.test.ts`.

**Interfaces:**
- `PullRequest.head: str` (GraphQL `headRefOid`). `Task.head: str | None` (the pull request's head commit) and `Task.automatic: bool` (a pull request opened by a bot, `board._BOTS` or a login ending in `[bot]`, with no issue).
- `inbox(overview: Overview | undefined): InboxItem[]` where `InboxItem = { kind: 'task'; task: Task } | { kind: 'updates'; project: ProjectView; tasks: Task[] }`. Tasks that need the owner, are `automatic` and have reason `stuck` collapse into one `updates` item per project, placed where the oldest of them was. The heading and the frame's count use `inbox(...).length`.
- `UpdatesCard`: "3 automatic updates are waiting in enver." / "They usually merge by themselves; the ones that stay need a look." One link, "Open on GitHub", to `<project.url>/pulls`; "Details" lists each update's title as a link.

- [ ] Failing tests: pytest for `head` and `automatic` (sandbox fixture: #14 has its 40-character head, the Dependabot pull requests are automatic, #7's task is not); Vitest for `inbox` (three automatic stuck tasks of one project and one design task → two items in order; an automatic task that is `checking` is not in the inbox; two projects → two groups); Playwright: three automatic updates show one card whose heading counts them, and the page heading says "2 things need you."
- [ ] Implement; re-record nothing: add `headRefOid` to the fixture by re-running the query against the sandbox.
- [ ] `make check`.

### Task 2: Only the owner's visor can change things, and every change is written down

**Files:** create `backend/src/naia/actions.py`, `backend/src/naia/api/guard.py`, tests `test_actions.py`, `test_guard.py`; modify `settings.py`, `api/main.py`, `api/routes.py`, `.env.example`.

**Interfaces:**

```python
Kind = Literal["approve", "launch"]
Outcome = Literal["started", "done", "failed", "unknown"]

class Action(BaseModel):
    id: int
    kind: Kind
    repo: str
    number: int          # the pull request (approve) or the issue (launch)
    code: str            # the commit (approve) or the launch code (launch)
    outcome: Outcome
    detail: dict[str, str]
    started_at: datetime
    finished_at: datetime | None

class ActionLog:
    def __init__(self, path: Path) -> None            # creates the file and the table
    def start(self, kind: Kind, repo: str, number: int, code: str, at: datetime) -> int
    def finish(self, action_id: int, outcome: Outcome, detail: dict[str, str], at: datetime) -> None
    def latest(self, kind: Kind, repo: str, number: int) -> Action | None
```
- `Settings.data_file: Path = ~/.naia/naia.db`; `Settings.visor_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]`.
- `app.state.owner_token = secrets.token_urlsafe(32)` at start. `GET /api/session` → `{"token": str}`.
- `require_owner` (FastAPI dependency): 403 unless `X-NaIA-Token` equals the token (`hmac.compare_digest`) and `Origin` is absent or in `visor_origins`.

- [ ] Failing tests: log round trip, `finish` on an unknown id raises, `latest` returns the newest, the file's folder is created; guard: a route behind `require_owner` answers 403 with no header, a wrong token, or `Origin: https://evil.example`, and 200 with the token and the visor's origin or none; the token differs between two apps.
- [ ] Implement. `make check-backend`.

### Task 3: Approve a visible change

**Files:** create `backend/src/naia/approve.py`, `test_approve.py`; modify `overview.py` (`forget(repo)`), `api/routes.py`, `backend/openapi.json`, `frontend/src/api/schema.d.ts`, `frontend/src/overview/DecisionCard.tsx`, `useSession.ts` (new), text files, `e2e/needs-you.spec.ts`.

**Interfaces:**

```python
class ActionProblem(Exception):
    def __init__(self, status: int, message: str) -> None   # message: one plain sentence

class Approved(BaseModel):
    merged: Literal["now", "when_checks_pass"]

async def approve_design(project: Project, pull: int, head: str, *, fetch, run: Runner,
                         log: ActionLog, now: datetime) -> Approved
```
- Order: fresh `fetch` → the task with that pull request must be `needs_you`/`design` (else 409 "This change is no longer waiting for your approval.") and its `head` must equal `head` (else 409 "This change was updated after you looked at it. Look again before approving.") → `log.start("approve", …, code=head)` → `gh api repos/<repo>/statuses/<head> -f state=success -f context=<gate> -f description=Approved by the owner in NaIA` → `gh pr merge <pull> --repo <repo> --squash --auto --match-head-commit <head>`; if that fails, the same without `--auto` → `log.finish`. Auto accepted: `when_checks_pass`; direct: `now`. Both merges failing: `failed`, 502 with the sentence from `gh`.
- `POST /api/approve` body `{repo, pull, head}`, behind `require_owner`; unknown repo 404; on success the repository's kept snapshot is forgotten.
- Visor: a `design` card's first button is "Approve and merge"; pressing it asks once in place ("Merge this change?" with "Yes, merge it" and "Not yet"); then "Approved. GitHub is merging it." or the problem's sentence in an alert. "Open on GitHub" stays as the second button. `useSession()` reads the token once.

- [ ] Failing tests: pytest with a recording fake runner and fake fetch for each line of the order above and Review Focus 2 and 3 (no `gh` call at all on a 409; the exact `gh` arguments; fallback to a direct merge; `failed` recorded when both merges fail; 403 through HTTP without the token); Playwright: approve asks, "Not yet" sends nothing, "Yes" posts `{repo, pull, head}` with the token header and shows the confirmation; a 409 shows its sentence.
- [ ] Implement. `make types`, `make check`.

### Task 4: Launch an approved task in Claude

**Files:** create `backend/src/naia/launch.py`, `test_launch.py`; modify `projects.py` (`Project.claude`), `board.py` (two optional fields), `overview.py`, `api/routes.py`, `api/main.py`, schema files, `frontend/src/overview/TaskCard.tsx`, text files, `e2e/board.spec.ts`, `projects.example.toml`, `README.md`.

**Interfaces:**

```python
class ClaudeRoutine(BaseModel):
    keychain: str        # the Keychain service holding the accounts routine-fire-url and routine-fire-token

Project.claude: ClaudeRoutine | None = None          # [project.claude] keychain = "…"

class Launched(BaseModel):
    at: datetime
    session_url: str | None
    outcome: Outcome

Task.can_launch: bool = False        # ready, and its project has a routine
Task.launched: Launched | None = None  # the latest launch of this issue in the last 30 minutes

SecretReader = Callable[[str, str], Awaitable[str]]   # (service, account) -> value
async def read_keychain(service: str, account: str) -> str
async def launch_claude(project: Project, issue: int, *, fetch, secrets: SecretReader,
                        http: httpx.AsyncClient, log: ActionLog, now: datetime,
                        new_code: Callable[[], str]) -> Launched
```
- Order: project has a routine (else 409) → fresh `fetch`: the issue's task is `ready` (else 409 "This task is not waiting to be started.") → the log's latest launch of this issue is not `started`, `done` or `unknown` within 30 minutes (else 409 "This task was launched a moment ago. Give the session a few minutes to take it.") → read the URL, check its prefix → `log.start("launch", …, code)` → read the token → one `POST <url>` with `Authorization: Bearer <token>`, `anthropic-version: 2026-10-21`, JSON `{"text": "issue=<n> launch=<code>"}`, 30 s timeout → 200: `done` with `claude_code_session_id` and `claude_code_session_url`; another status: `failed` with the status code only, 502 "Claude did not accept the launch (HTTP <n>)."; no answer: `unknown`, 502 "NaIA cannot tell whether the session started. Look at claude.ai/code before launching again."
- `POST /api/launch` body `{repo, issue}`, behind `require_owner`.
- The overview sets `can_launch` and `launched` on each task; a launched task that is still `ready` shows "Launched 2 min ago" and a link "Open the session", and no button.
- Visor: a `ready` card with `can_launch` has a button "Launch in Claude"; it is disabled while the request runs.

- [ ] Failing tests: pytest with `httpx.MockTransport`, a fake secret reader and a fake fetch for each line of the order and Review Focus 4 and 5 (exactly one request; its headers and body; the token absent from the raised message, the log's rows and `repr` of the result; a second launch within 30 minutes makes no request); Playwright: the button posts `{repo, issue}`, then the card shows "Launched"; a project without a routine shows no button.
- [ ] Implement. `make types`, `make check`.

### Task 5: Run both against the sandbox

- [ ] Add `[project.claude] keychain = "naia-spike"` to the sandbox in `~/.naia/projects.toml`.
- [ ] Approve: open a throwaway pull request in the sandbox that touches `frontend/`, wait for it to reach "Needs you", approve it in NaIA. Expected: `Design=success` on its head, merged, an `approve` row with `done`.
- [ ] Launch: create an approved documentation issue in the sandbox, launch it in NaIA. Expected: a claim comment with the launch code within 3 minutes, then a pull request, merged by itself; a `launch` row with `done`.
- [ ] Leave pull requests #14 and #20 for the owner to approve himself.
