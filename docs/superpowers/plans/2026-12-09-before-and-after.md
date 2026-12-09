# Before and After in the Inbox Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When a visible change waits for the owner, its card shows the screens that changed, and a viewer compares each one before and after, so that he approves what he has seen.

**Architecture:** The project takes the screenshots, not NaIA: a workflow renders the base and the pull request in one job and uploads an artifact named for the head commit, with a manifest. NaIA finds that artifact through `gh`, unpacks it once into `~/.naia/shots/`, and serves the pictures to its own visor. The visor shows thumbnails on the card and a `<dialog>` viewer that also marks where the two pictures differ, computed in the browser.

**Tech Stack:** FastAPI, `zipfile`, `gh api`; React, native `<dialog>`, canvas; pytest, Vitest, Playwright.

**Spec:** `docs/plan.md` (sections "Puerta de diseño en dos pasos" and "Capturas deterministas"; phase 1, "bandeja Te necesita con antes / después"), and `spike/phase-0/results.md`, check 4.

## Global Constraints

- NaIA only reads here: no new route changes anything on GitHub. Both new routes are GETs.
- An artifact is written by a pull request's code: it is data, never trusted. NaIA uses no path from it on disk, reads only the files its manifest names, checks each is a PNG, and caps sizes.
- No new dependency in either half.
- Every user-facing string goes in `frontend/src/text/en.ts` and `es.ts`; e2e tests find elements by `en`.
- New setting: `NAIA_SHOTS_FOLDER`, default `~/.naia/shots`; tests never write to the owner's folder (`tests/conftest.py`).
- The pictures are the owner's projects': only the visor may load them (`only_the_visor`), and they are never cached by a shared cache (the default `no-store` stays).

## The contract with a project (manifest version 1)

Artifact name: `naia-shots-<head sha, 40 hex>`, uploaded by a workflow run whose `head_sha` is that commit. Contents:

```
manifest.json
before/<view>/<name>.png     only for screens that changed or were removed
after/<view>/<name>.png      only for screens that changed or were added
```

```json
{ "version": 1, "base": "<sha>", "head": "<sha>",
  "screens": [
    { "name": "home", "view": "desktop", "status": "changed",
      "before": "before/desktop/home.png", "after": "after/desktop/home.png" },
    { "name": "home", "view": "mobile", "status": "same", "before": null, "after": null }
  ] }
```

`status` is `changed`, `added`, `removed` or `same`. Limits NaIA enforces: zip ≤ 200 MB, manifest ≤ 1 MB, ≤ 500 screens, each picture ≤ 30 MB unpacked, all pictures ≤ 400 MB, `name` and `view` 1 to 120 characters with no `/`, `\` or control character.

## Review Focus

- An artifact whose manifest names `../../x` or an absolute path: nothing is written outside the set's folder (NaIA chooses every file name itself).
- A file named `.png` that is not a PNG, or larger than the cap: the whole set is refused with one plain sentence; nothing half-unpacked is served.
- An artifact with the right name uploaded by a run on another commit: ignored.
- Two requests for the same set at once (thumbnails and viewer): one download.
- Before and after of different sizes (the page grew): the marks cover the overlap and the part that was added; nothing throws.

---

### Task 1: Read a project's screenshots (`shots.py`)

**Files:**
- Modify: `backend/src/naia/github.py` (add `download_gh`, share the process code with `run_gh`)
- Create: `backend/src/naia/shots.py`
- Test: `backend/tests/test_shots.py`, `backend/tests/test_github.py`

**Interfaces:**
- Produces:
  - `github.Downloader = Callable[[list[str], Path], Awaitable[None]]`; `async def download_gh(args: list[str], to: Path) -> None` (stdout of `gh` into the file, `DOWNLOAD_TIMEOUT = 120`, same `GitHubProblem`s as `run_gh`; a failed download leaves no file).
  - `shots.Status = Literal["changed", "added", "removed"]`, `shots.Side = Literal["before", "after"]`
  - `class Screen(BaseModel)`: `id: int`, `name: str`, `view: str`, `status: Status`
  - `class ShotSet(BaseModel)`: `state: Literal["ready", "none"]`, `screens: list[Screen] = []`, `same: int = 0`
  - `class ShotsProblem(Exception)` with `.message`
  - `def unpack(archive: Path, to: Path) -> ShotSet` (writes `to/<id>-<side>.png` and `to/set.json`)
  - `class ShotStore(folder: Path, *, run: Runner = run_gh, download: Downloader = download_gh, clock = now-UTC)` with `async def find(repo: str, head: str) -> ShotSet` and `def picture(repo: str, head: str, screen: int, side: Side) -> Path | None`
  - Constants: `KEEP_FOR = timedelta(days=14)`, `ASK_AGAIN_AFTER = timedelta(seconds=60)`.

- [ ] **Step 1: Write the failing tests** in `tests/test_shots.py` (build zips in `tmp_path` with a `make_zip(files: dict[str, bytes])` helper and a `PNG = b"\x89PNG\r\n\x1a\n" + b"x"`):
  - `test_unpack_keeps_the_pictures_of_what_changed`: manifest with one changed, one added, one removed, two same → `screens` has ids 0..2 in manifest order with their statuses, `same == 2`, files `0-before.png`, `0-after.png`, `1-after.png`, `2-before.png` exist, `set.json` round-trips to the same `ShotSet`.
  - `test_unpack_refuses` parametrized, each raising `ShotsProblem`: no manifest; manifest not JSON; `version` 2; a `before` of `"../../evil.png"` (not an entry of the zip); a changed screen with `after: null`; a picture that does not start with the PNG signature; a picture over `MAX_PICTURE` (monkeypatch the cap to 10 bytes); 501 screens (monkeypatch `MAX_SCREENS` to 2); `name` containing `/`. After each, `to` does not exist.
  - `test_find_downloads_once_and_then_reads_the_disk`: fake `run` returns one artifact for the head, fake `download` copies a zip; two `find` calls → one download; a new `ShotStore` on the same folder → no `gh` call at all.
  - `test_find_says_none_without_an_artifact` and that a second call within 60 s does not ask GitHub again, and one after 61 s does (inject `clock`).
  - `test_find_ignores_an_artifact_of_another_commit_and_an_expired_one`.
  - `test_find_takes_the_newest_artifact` (two for the head: the later `created_at` is downloaded).
  - `test_find_refuses_an_artifact_that_is_too_big` (`size_in_bytes` over `MAX_ARCHIVE` → `ShotsProblem`, no download).
  - `test_two_finds_at_once_download_once` (`asyncio.gather`).
  - `test_old_sets_are_removed_after_a_download` (a set folder with mtime 15 days ago disappears; one of 13 days stays).
  - `test_picture_is_none_for_what_is_not_there` (unknown head, screen 99, the missing side of an added screen).
  - In `tests/test_github.py`: `test_download_gh_writes_what_gh_prints` and `test_download_gh_leaves_no_file_when_gh_fails` with the fake `gh` script the file already uses.
- [ ] **Step 2: Run them.** `cd backend && uv run pytest tests/test_shots.py tests/test_github.py -q` — Expected: FAIL, `No module named 'naia.shots'` / `download_gh` missing.
- [ ] **Step 3: Implement.** The lookup is `gh api "repos/{repo}/actions/artifacts?name=naia-shots-{head}&per_page=30"`; the download `gh api repos/{repo}/actions/artifacts/{id}/zip`. `unpack` runs in `asyncio.to_thread`, writes into `<head>.part/` and renames to `<head>/` only when everything passed. One `asyncio.Lock` per `(repo, head)`. A set lives in `folder/<owner>/<name>/<head>/`.
- [ ] **Step 4: Run them.** Same command — Expected: PASS.
- [ ] **Step 5: Commit** `✨ Read a change's before-and-after screenshots from its project`.

### Task 2: Serve them to the visor

**Files:**
- Modify: `backend/src/naia/settings.py`, `backend/.env.example`, `backend/src/naia/api/main.py`, `backend/src/naia/api/routes.py`, `backend/tests/conftest.py`
- Test: `backend/tests/test_api.py`
- Generated: `backend/openapi.json`, `frontend/src/api/schema.d.ts` (`make types`)

**Interfaces:**
- Consumes: `ShotStore.find`, `ShotStore.picture`, `ShotsProblem`, `only_the_visor`.
- Produces:
  - `GET /api/shots?repo=<owner/name>&head=<40 hex>` → `ShotSet`. 404 unknown project; 422 bad head; 502 with one plain sentence on `GitHubProblem` or `ShotsProblem`.
  - `GET /api/shots/image?repo=&head=&screen=<int ≥ 0>&side=before|after` → the PNG (`image/png`, `X-Content-Type-Options: nosniff`, `Cross-Origin-Resource-Policy: same-origin`); 404 when NaIA does not hold it.
  - Both depend on `only_the_visor`. `routes.get_shot_store(request) -> ShotStore` reads `app.state.shots`.

- [ ] **Step 1: Write the failing tests** in `tests/test_api.py`: the set of a listed project comes back as JSON; an unlisted repo is 404; a head that is not 40 hex is 422; a `ShotsProblem` and a `GitHubProblem` become 502 with their sentence; the image route returns the bytes with the three headers and `Cache-Control: no-store`; a missing picture is 404; both routes answer 403 to `Sec-Fetch-Site: same-site`.
- [ ] **Step 2: Run them.** `uv run pytest tests/test_api.py -q` — Expected: FAIL with 404 on the new paths.
- [ ] **Step 3: Implement**, add `shots_folder` to settings, `.env.example` and the autouse fixture, create the store in `create_app`.
- [ ] **Step 4:** `uv run pytest -q` — Expected: all pass. Then `make types`.
- [ ] **Step 5: Commit** `✨ Serve a change's screenshots to the visor`.

### Task 3: Where two pictures differ (`regions.ts`)

**Files:**
- Create: `frontend/src/lib/regions.ts`
- Test: `frontend/src/lib/regions.test.ts`

**Interfaces:**
- Produces: `type Pixels = { data: Uint8ClampedArray; width: number; height: number }`, `type Region = { x: number; y: number; width: number; height: number }`, `changedRegions(before: Pixels, after: Pixels): Region[]` in the after picture's pixels; constants `GAP = 16` (rows of no change that still join two bands) and `PAD = 6`.

- [ ] **Step 1: Write the failing tests** (pictures built by a `picture(width, height, paint)` helper): identical → `[]`; one changed pixel at (10, 20) in 100×100 → one region `{x: 4, y: 14, width: 13, height: 13}`; two changes 10 rows apart → one region; 40 rows apart → two, top first; a change at (0, 0) → clamped to the picture; after taller than before (100×100 vs 100×140, same overlap) → one region covering rows 100..139 full width; after narrower and shorter → only the overlap is compared, no throw.
- [ ] **Step 2: Run.** `cd frontend && npx vitest run src/lib/regions.test.ts` — Expected: FAIL, module not found.
- [ ] **Step 3: Implement**: per row, whether it changed and its leftmost and rightmost changed column; rows closer than `GAP` join one band; a band's region is its rows and its columns' extent, padded by `PAD` and clamped.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `✨ Find where two screenshots differ`.

### Task 4: The card's thumbnails and the viewer

**Files:**
- Create: `frontend/src/shots/useShots.ts` (`useShots(repo, head)`, `shotUrl(repo, head, screen, side)`), `frontend/src/shots/ShotStrip.tsx`, `frontend/src/shots/ChangeViewer.tsx`, `frontend/src/shots/Marks.tsx`, `frontend/e2e/png.ts`, `frontend/e2e/shots.spec.ts`
- Modify: `frontend/src/overview/DecisionCard.tsx`, `frontend/src/text/en.ts`, `frontend/src/text/es.ts`

**Interfaces:**
- Consumes: `GET /api/shots`, `GET /api/shots/image`, `changedRegions`, `ApproveControl`.
- Produces (texts, `en`): `shotsChanged(n)` "1 screen changed." / "n screens changed.", `shotsSame(n)` "1 other screen looks the same." / "n other screens look the same.", `noShots` "This project sent no screenshots of this change.", `shotsNoDifference` "The screenshots show no difference.", `seeChange` "See before and after", `viewerHeading` "Before and after", `before` "Before", `after` "After", `sideBySide` "Side by side", `oneAtATime` "One at a time", `markChanges` "Mark what changed", `marks(n)` "1 area changed" / "n areas changed", `newScreen` "New screen", `goneScreen` "This screen is gone", `close` "Close", `screenOf(name, view)` "name, view", `shotsProblem` "The screenshots could not be loaded."

- [ ] **Step 1: Write the failing browser tests** in `e2e/shots.spec.ts` (pictures from `e2e/png.ts`, a small PNG encoder; `/api/shots/image` answered by a `page.route` on that exact path):
  - the card of a design task says "2 screens changed." and "3 other screens look the same.", shows a thumbnail per screen, and asked `/api/shots` with the task's `repo` and `head`;
  - with `state: none` it says `noShots` and the approve button is still there;
  - with a 502 it shows the API's sentence as an alert and the approve button is still there;
  - "See before and after" opens the dialog on the first screen with both pictures; choosing the added screen shows only "After" with `newScreen`;
  - "One at a time" shows one picture and the Before/After switch changes which;
  - two pictures that differ in one block show `marks(1)`; unticking `markChanges` removes it;
  - approving from the viewer sends the task's head;
  - Escape closes the viewer.
- [ ] **Step 2: Run.** `npx playwright test e2e/shots.spec.ts` — Expected: FAIL (texts missing, nothing rendered).
- [ ] **Step 3: Implement.** The strip sits in the card between the two sentences and the buttons, only for `reason === 'design' | 'unmerged'` with a head. The viewer is a `<dialog class="m-auto …">` opened with `showModal()`; one scroll area holds both pictures so they scroll together; marks are boxes placed in percentages over the after picture, in `beacon`.
- [ ] **Step 4: Run** the spec, then the whole e2e suite and `npx vitest run` — Expected: PASS.
- [ ] **Step 5: Commit** `✨ Show before and after on a change that waits for approval`.

### Task 5: What a project needs, written down

**Files:**
- Create: `docs/design-gate/README.md` (the contract above and how to adopt it), `docs/design-gate/shots.yml`, `docs/design-gate/design-gate.yml`, `docs/design-gate/shots.ts`
- Modify: `README.md` and `AGENTS.md` (project sections only)

- [ ] **Step 1:** Write the two workflows: `Screenshots` (on `pull_request`: base and merge result rendered in one job, manifest, artifact `naia-shots-<head>`), and `Design gate` (on `workflow_run` of `Screenshots`, completed: control paths → pending; no difference → success; otherwise pending with the count).
- [ ] **Step 2:** `make check` — Expected: all steps pass.
- [ ] **Step 3: Commit** `📝 Describe how a project sends its screenshots to NaIA`.
