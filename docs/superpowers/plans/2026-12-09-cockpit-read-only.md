# Read-only cockpit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web app that shows, for each of the owner's projects, every task in one of six states read from GitHub, and a "Needs you" inbox of the ones waiting for the owner.

**Architecture:** The project is generated from full-stack-blueprint (FastAPI + React) into this repository, without a database and without a deploy target. The API reads each repository with one GraphQL query through the `gh` CLI, derives tasks with a pure function, and serves them from one endpoint with a 30-second cache. The visor has two screens over that endpoint. Nothing in this slice writes to GitHub.

**Tech Stack:** Python 3.14, FastAPI, pydantic-settings, `gh` CLI; React 19, React Router, TanStack Query, Tailwind CSS 4, Vitest, Playwright.

**Spec:** [docs/plan.md](../../plan.md), "Arquitectura recomendada" items 1, 3, 9, 11 and phase 1 of the roadmap. Evidence for the rules: [spike/phase-0/results.md](../../../spike/phase-0/results.md).

This is slice 1 of phase 1. Later slices, each with its own plan: (2) approve a design and launch a session from NaIA, (3) before/after screenshots in the inbox, (4) NaIA and enver set up as gated projects with cross review.

## Global Constraints

- The API listens on `127.0.0.1` only and refuses any other `Host`. No deploy target, no accounts.
- No database in this slice. No new runtime dependency in the backend or the visor.
- GitHub is read through the `gh` CLI with the owner's login. No token is read, stored or logged. No write to GitHub.
- Code, comments and commit messages in English. The visor is in English by default with Spanish as an option; every string lives in `frontend/src/text/`.
- What the owner reads is short and plain: one sentence for what happens, one for why it matters. Technical detail (check names, branch) is one click away, never the headline.
- `make check` passes at the end of every task.
- A gate is a commit status named by the project's `gate` (default `Design`). Labels never count as approval (results.md, check 1).
- Sessions are recognized by branch prefix: `claude/` and `codex/`.

## Review Focus

1. `gh` missing, logged out, or slower than 20 s: that project shows one plain sentence, the other projects still render, the endpoint still answers 200. (Task 3, Task 5)
2. The projects file is missing, empty, not valid TOML, or names a repository as something other than `owner/name`: the visor says so and shows the file's path; no 500. (Task 2, Task 5, Task 7)
3. A repository with more open issues or pull requests than one page: the project is marked `truncated` and the visor says the list is incomplete, instead of silently dropping tasks. (Task 3, Task 7)
4. A pull request with no checks, with no linked issue (Dependabot), or linked to an issue that is closed or missing: exactly one card, no crash, no duplicate. (Task 4)
5. Labels that differ in case, and an issue that is both approved and blocked: labels compare case-insensitively and blocked wins. (Task 4)

---

### Task 1: Generate the project and make it local-only

**Files:**
- Create: everything `copier copy` writes at the repository root (keep `docs/`, `spike/` and the existing `.gitignore` lines)
- Delete: `render.yaml`, `frontend/vercel.json`, `backend/Dockerfile`, `backend/.dockerignore`
- Modify: `backend/src/naia/api/main.py`, `backend/src/naia/settings.py`, `frontend/src/main.tsx`, `frontend/package.json`, `AGENTS.md` (section "Deploy"), `README.md` (deploy section), `backend/tests/test_api.py`

**Interfaces:**
- Produces: package `naia`, `create_app() -> FastAPI` in `naia.api.main`, `make setup | dev | check | types`.

- [ ] **Step 1:** Generate into a scratch folder and copy over the repository root:
  `copier copy --defaults --vcs-ref v0.16.1 --data project_name=NaIA --data project_slug=naia --data package_name=naia --data env_prefix=NAIA_ --data 'description=A cockpit to direct AI coding agents across your projects.' --data github_repo=ebotiab/naia --data with_database=false --data visor=app --data interface_language=en gh:ebotiab/full-stack-blueprint <scratch>`. Append the existing `.gitignore` lines to the generated one.
- [ ] **Step 2:** `make setup`. Expected: lockfiles, `backend/openapi.json` and `frontend/src/api/schema.d.ts` exist.
- [ ] **Step 3: Failing test** in `backend/tests/test_api.py`:

```python
async def test_a_request_for_another_host_is_refused() -> None:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://evil.example") as http:
        response = await http.get("/api/healthz")
    assert response.status_code == 400
```
  Every other backend test uses `base_url="http://127.0.0.1"`.
- [ ] **Step 4:** In `create_app`, replace `only_through_vercel` with Starlette's `TrustedHostMiddleware(allowed_hosts=["127.0.0.1", "localhost"])`. Remove `origin_secret` from `Settings`. Remove `<Analytics />` and `@vercel/analytics`. Delete the four deploy files.
- [ ] **Step 5:** Rewrite the "Deploy" section of `AGENTS.md` and of `README.md`: NaIA runs only on the owner's Mac with `make dev`; there is no deploy; merging does not update the running copy, which the owner updates himself.
- [ ] **Step 6:** `make check`. Expected: every step `ok`.

### Task 2: The list of projects

**Files:**
- Create: `backend/src/naia/projects.py`, `backend/tests/test_projects.py`, `projects.example.toml`
- Modify: `backend/src/naia/settings.py`

**Interfaces:**
- Produces:

```python
class Labels(BaseModel):
    approved: str = "approved"
    blocked: list[str] = ["parked"]
    in_progress: list[str] = []
    queue: str = "queue"

class Project(BaseModel):
    repo: str      # "owner/name", validated with ^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$
    name: str      # defaults to the part of `repo` after the slash
    gate: str = "Design"
    labels: Labels = Labels()

class ProjectsProblem(Exception): ...   # str(e) is one plain sentence for the owner

def load_projects(path: Path) -> list[Project]
```
- `Settings.projects_file: Path`, default `~/.naia/projects.toml`, environment variable `NAIA_PROJECTS_FILE`.
- File format: a TOML array of tables `[[project]]` with the fields above; `[project.labels]` is optional.

- [ ] **Step 1: Failing tests** (`tmp_path` files): a file with two projects, one with Spanish labels, loads both with the right labels and default name; a missing file returns `[]`; invalid TOML, `repo = "enver"`, and the same repo twice each raise `ProjectsProblem` whose message contains the file's path.
- [ ] **Step 2:** Run `uv run pytest tests/test_projects.py`. Expected: FAIL, module missing.
- [ ] **Step 3:** Implement with `tomllib` and pydantic validation.
- [ ] **Step 4:** Tests pass. `projects.example.toml` holds the sandbox with defaults and enver with `approved = "listo"`, `blocked = ["bloqueada", "aparcada"]`, `in_progress = ["en curso"]`, `queue = "cola"`.

### Task 3: Read one repository from GitHub

**Files:**
- Create: `backend/src/naia/github.py`, `backend/tests/test_github.py`, `backend/tests/fixtures/snapshot-naia-sandbox.json`

**Interfaces:**
- Produces:

```python
CheckState = Literal["success", "pending", "failure"]

class Check(BaseModel):
    name: str
    state: CheckState

class PullRequest(BaseModel):
    number: int
    title: str
    url: str
    branch: str
    author: str
    draft: bool
    created_at: datetime
    updated_at: datetime
    closes: list[int]          # issue numbers GitHub links as closing
    checks: list[Check]        # of the head commit, check runs and statuses together

class Issue(BaseModel):
    number: int
    title: str
    url: str
    labels: list[str]
    open: bool
    claimed: bool              # a comment starts with "<!-- naia:claim"
    updated_at: datetime
    closed_at: datetime | None

class Snapshot(BaseModel):
    repo: str
    issues: list[Issue]        # open ones, and the 15 most recently closed
    pulls: list[PullRequest]   # open ones
    truncated: bool            # GitHub had more open issues or pull requests than one page

class GitHubProblem(Exception): ...   # str(e) is one plain sentence for the owner

Runner = Callable[[list[str]], Awaitable[str]]   # arguments after "gh" -> stdout
async def run_gh(args: list[str]) -> str         # 20 s timeout
def parse_snapshot(repo: str, payload: dict[str, Any]) -> Snapshot
async def fetch_snapshot(repo: str, run: Runner = run_gh) -> Snapshot
```
- One call: `gh api graphql -f query=<QUERY> -f owner=… -f name=…`. Pages: 50 open issues, 15 closed issues, 30 open pull requests, each ordered by `UPDATED_AT` descending, each with `pageInfo.hasNextPage`.
- Check states. Check run: not `COMPLETED` → pending; conclusion `SUCCESS`, `SKIPPED`, `NEUTRAL` → success; anything else → failure. Status: `SUCCESS` → success; `PENDING`, `EXPECTED` → pending; `FAILURE`, `ERROR` → failure.

- [ ] **Step 1:** Record the fixture: run the query against `ebotiab/naia-sandbox` and save the raw JSON. It holds pull requests #14 and #20 (other checks green, `Design` pending) and #2, #3 (no `Design` status).
- [ ] **Step 2: Failing tests:** `parse_snapshot` on the fixture gives #14 with `Design` pending and every other check success, `closes == [7]`, branch `claude/green-heading-7`; issue #7 open and claimed; a closed issue has `closed_at`. `fetch_snapshot` with a fake runner passes `owner` and `name` split from the repo. `run_gh` problems, each through a fake that raises or returns: `FileNotFoundError` → message naming the GitHub CLI; non-zero exit with stderr `gh auth login` → message saying to sign in; timeout → message saying GitHub did not answer; stdout that is not JSON or carries GraphQL `errors` → `GitHubProblem`. A payload with `hasNextPage: true` gives `truncated`.
- [ ] **Step 3:** Run them. Expected: FAIL.
- [ ] **Step 4:** Implement. `run_gh` uses `asyncio.create_subprocess_exec` and never passes a shell string.
- [ ] **Step 5:** Tests pass.

### Task 4: Turn a snapshot into tasks

**Files:**
- Create: `backend/src/naia/board.py`, `backend/tests/test_board.py`

**Interfaces:**
- Consumes: `Project`, `Snapshot`, `Issue`, `PullRequest`, `Check`.
- Produces:

```python
State = Literal["idea", "ready", "in_progress", "checking", "needs_you", "done"]
Reason = Literal["design", "blocked", "stuck", "stalled"]
Engine = Literal["claude", "codex"]

class Link(BaseModel):
    number: int
    url: str

class Task(BaseModel):
    id: str                    # "<repo>#<issue>" or, with no issue, "<repo>!<pull>"
    project: str               # Project.name
    repo: str
    title: str                 # the issue's title, else the pull request's
    state: State
    reason: Reason | None      # set exactly when state == "needs_you"
    engine: Engine | None      # from the branch prefix
    issue: Link | None
    pull: Link | None
    checks: list[Check]
    updated_at: datetime

STUCK_AFTER = timedelta(hours=2)
STALLED_AFTER = timedelta(hours=6)

def derive_tasks(project: Project, snapshot: Snapshot, now: datetime) -> list[Task]
```
- Rules, first match wins. Labels compare case-insensitively.
  - A pull request belongs to the first open issue in `closes`; failing that, to the open issue whose number its branch ends with (`-7`) or starts with (`6-`); failing that, it is a task of its own.
  - Open issue (or its task) with a blocked label → `needs_you`, `blocked`.
  - With an open pull request, looking at its checks other than the gate: any failure → `checking`, or `needs_you`/`stuck` once `updated_at` is older than `STUCK_AFTER`; any pending → `checking`; all success (at least one) and the gate pending → `needs_you`, `design`; otherwise (all green with the gate green or absent, or no checks) → `checking`, or `needs_you`/`stuck` once older than `STUCK_AFTER`.
  - Open issue without a pull request: the queue label → no task; not approved → `idea`; approved and (claimed or an in-progress label) → `in_progress`, or `needs_you`/`stalled` once `updated_at` is older than `STALLED_AFTER`; approved → `ready`.
  - Closed issue closed in the last 7 days → `done`.
- Order of the result: `needs_you` first, then the rest, each by `updated_at` ascending (the longest wait first).

- [ ] **Step 1: Failing tests,** one per rule above, built from small `Snapshot` literals, plus: on the sandbox fixture with `now = 2026-12-09T15:00Z`, tasks for #7 and #6 are `needs_you`/`design` with engine `claude` and `None`, the Dependabot pull requests are `needs_you`/`stuck` with `issue is None`, and no task exists for the queue issue #1. Review Focus 4 and 5: a pull request with `closes == [999]` yields one task with `issue is None`; an issue labelled `Approved` and `Parked` is `needs_you`/`blocked`; a pull request with no checks is `checking`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement as pure functions; no I/O, no clock other than `now`.
- [ ] **Step 4:** Tests pass.

### Task 5: One endpoint for the visor

**Files:**
- Create: `backend/src/naia/overview.py`, `backend/tests/test_overview.py`
- Modify: `backend/src/naia/api/routes.py`, `backend/src/naia/api/main.py`, `backend/tests/test_api.py`, `backend/openapi.json`, `frontend/src/api/schema.d.ts`
- Delete: `backend/tests/test_messages.py`

**Interfaces:**
- Consumes: `load_projects`, `fetch_snapshot`, `derive_tasks`.
- Produces:

```python
class ProjectView(BaseModel):
    name: str
    repo: str
    url: str                   # https://github.com/<repo>
    problem: str | None        # why it could not be read
    truncated: bool
    tasks: list[Task]

class Overview(BaseModel):
    projects: list[ProjectView]
    problem: str | None        # the projects file could not be read
    projects_file: str
    read_at: datetime

class OverviewService:
    def __init__(self, projects_file: Path, fetch: Callable[[str], Awaitable[Snapshot]] = fetch_snapshot,
                 ttl: timedelta = timedelta(seconds=30), clock: Callable[[], datetime] = ...) -> None
    async def overview(self, *, refresh: bool = False) -> Overview
```
- `GET /api/overview?refresh=false` → `Overview`. The service is created in `create_app` and reached through a FastAPI dependency `get_overview_service`, which tests override.
- Repositories are fetched concurrently. Each repository's snapshot is cached for `ttl`; a failed fetch is not cached. The projects file is read on every call.

- [ ] **Step 1: Failing tests** with a fake `fetch`: two projects, one raising `GitHubProblem("…")` → 200, that project has `problem` and no tasks, the other has tasks; two calls within the ttl call `fetch` once per repository, a call with `refresh=true` calls it again; a malformed projects file → 200 with `problem` and `projects == []`; a missing file → `projects == []`, `problem is None`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Remove the `/api/messages` example routes and their tests.
- [ ] **Step 4:** `make types`, then `make check-backend`. Expected: ok.

### Task 6: Two languages and the frame of the visor

**Files:**
- Create: `frontend/src/text/en.ts`, `frontend/src/text/es.ts`, `frontend/src/text/index.tsx`, `frontend/src/text/text.test.ts`, `frontend/src/Frame.tsx`
- Delete: `frontend/src/text.ts`, `frontend/src/messages/`, `frontend/e2e/messages.spec.ts`, `frontend/e2e/home.spec.ts` (if present)
- Modify: `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/lib/format.ts`, `frontend/src/api/errors.ts`, `frontend/src/NotFound.tsx`, `frontend/src/index.css`, `frontend/playwright.config.ts`

**Interfaces:**
- Produces:

```ts
export type Language = 'en' | 'es'
export type Text = typeof en                       // es.ts: `export const es: Text = {…}`
export const LOCALES: Record<Language, string>     // { en: 'en-GB', es: 'es-ES' }
export function LanguageProvider(props: { children: ReactNode }): JSX.Element
export function useText(): { text: Text; language: Language; setLanguage(l: Language): void }
```
- The choice is kept in `localStorage` under `naia.language`; default `en`. Changing it sets `<html lang>`.
- `formatWhen(iso: string, language: Language, now?: Date): string` in `lib/format.ts`: "5 min ago", "3 h ago", "2 days ago" / "hace 5 min", "hace 3 h", "hace 2 días" (`Intl.RelativeTimeFormat`, style `short`).
- `Frame`: the name NaIA, links to `/` (Needs you, with its count) and `/board`, the language switch (a button group "EN" / "ES" with `aria-pressed`), when the data was read, and a refresh button that refetches with `refresh=true`.
- Routes: `/` → `NeedsYou`, `/board` → `Board` (Task 7; a placeholder heading until then), `*` → `NotFound`.
- The visor's look is the owner's to approve: implement it with the `frontend-design` skill. Calm, generous spacing, one accent colour reserved for what needs the owner; light and dark.

- [ ] **Step 1: Failing tests.** Vitest: `es` has exactly the keys of `en` (also enforced by the type); `formatWhen` for 5 minutes, 3 hours and 2 days in both languages. Playwright (`e2e/frame.spec.ts`, `GET /api/overview` mocked empty): the page starts in English; pressing "ES" turns the navigation to "Te necesita" / "Tablero", sets `html[lang=es]`, and a reload keeps Spanish.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `make check-frontend`. Expected: ok.

### Task 7: The inbox and the board

**Files:**
- Create: `frontend/src/overview/useOverview.ts`, `frontend/src/overview/NeedsYou.tsx`, `frontend/src/overview/DecisionCard.tsx`, `frontend/src/overview/Board.tsx`, `frontend/src/overview/TaskCard.tsx`, `frontend/src/overview/Notices.tsx`, `frontend/e2e/overview.ts` (fixture builder), `frontend/e2e/needs-you.spec.ts`, `frontend/e2e/board.spec.ts`
- Modify: `frontend/src/App.tsx`, `frontend/src/text/en.ts`, `frontend/src/text/es.ts`

**Interfaces:**
- Consumes: `GET /api/overview` through `$api.useQuery`, `useText`, `formatWhen`.
- Produces: `useOverview()` → the query, refetching every 30 s; `NeedsYou`, `Board`.
- **Decision card** (spec item 9), one per `needs_you` task, longest wait first. It shows the project and the task's title; one sentence for what happens and one for why it matters, by reason:

  | Reason | What happens (en) | Why it matters (en) |
  |---|---|---|
  | `design` | A visible change is ready and waits for your approval. | Nothing is merged until you have looked at it. |
  | `blocked` | The agent stopped and needs an answer from you. | The task will not move until you reply. |
  | `stuck` | This change has been open for a while and nobody is moving it. | It may need a push, or to be closed. |
  | `stalled` | Work on this task started, then went quiet. | The session may have ended without finishing. |

  One button, "Open on GitHub" (the pull request if there is one, else the issue; new tab). Approving from NaIA comes in slice 2 and must not be faked here. A "Details" disclosure holds the engine, how long it has waited, and the checks with their states.
- **Board**: six columns in the order idea, ready, in progress, checking, needs you, done, each with its count; a row of project filters (all, then one per project) kept in the URL as `?project=<name>`; each card shows title, project, engine, and how long since the last change, and links to GitHub.
- **Notices**, above both screens: the overview's `problem` with `projects_file`; per project, its `problem`; per project, "Only the most recent tasks are shown." when `truncated`; when there are no projects and no problem, how to add the first one (the file's path and the example from `projects.example.toml`).
- Empty inbox: "Nothing needs you right now." / "Ahora mismo nada te necesita."

- [ ] **Step 1: Failing Playwright tests** with the mocked API. Inbox: a `design` task shows its two sentences and a link to the pull request's URL; the navigation shows the count; an empty overview shows the empty sentence; in Spanish the same card reads in Spanish. Board: tasks appear under their state's column heading; choosing a project hides the other project's cards and survives a reload; a project with `problem` shows it while the other project's cards remain; `truncated` shows its sentence; no projects shows the path of the file. The API answering 503 shows the visor's "not responding" sentence.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `make check`. Expected: every step ok.

### Task 8: Run it against the owner's real projects

**Files:**
- Create: `~/.naia/projects.toml` (outside the repository: the owner's own list)
- Modify: `README.md` (how to start NaIA and where the list of projects lives)

- [ ] **Step 1:** Write the file with `ebotiab/naia-sandbox` (defaults), `ebotiab/enver` and `ebotiab/Oniel` (their Spanish labels: approved `listo` / `lista`, blocked `bloqueada` and `aparcada`, in progress `en curso`, queue `cola`) and `ebotiab/naia` (defaults).
- [ ] **Step 2:** Start the API and the visor and open the visor. Expected: the sandbox's pull requests #14 and #20 are in "Needs you" as visible changes; enver's Dependabot pull requests appear as stuck; no project shows a problem.
- [ ] **Step 3:** Check both screens in English and Spanish, light and dark, at desktop and phone width. Send the owner a screenshot: the look is his to approve.
