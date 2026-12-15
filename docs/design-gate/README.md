# The design gate, and how a project sends its screenshots

The owner approves what changes on screen, and nothing else. For that a project needs two
things, and NaIA needs to know where to find the pictures. This folder has the files to copy and
the agreement between the two sides.

```
pull request ──▶ Screenshots (shots.yml) ──▶ artifact naia-shots-<commit>
                         │                              │
                         ▼                              ▼
                Design gate (design-gate.yml)      NaIA shows before and after,
                sets the status `Design`           the owner approves that commit
```

## What a project needs

| File | Where it goes | What it does |
|---|---|---|
| [`shots.ts`](shots.ts) | `frontend/e2e/shots.ts` | `await shot(page, 'home')` in a browser test tagged `{ tag: '@shot' }` takes a picture of the screen the test is on. It does nothing unless `SHOTS=1`. |
| [`shots.yml`](shots.yml) | `.github/workflows/shots.yml` | On every pull request: takes the pictures of main and of main with the pull request merged, in one job, and uploads what differs. |
| [`design-gate.yml`](design-gate.yml) | `.github/workflows/design-gate.yml` | When the pictures are in: sets the commit status `Design` to `success` (nothing looks different) or `pending` (the owner must look). |

And three settings:

- **`main` requires the status `Design`**, next to the project's own checks, with no exception
  for administrators. Without it the gate decides nothing.
- **The browser draws the same way every time.** In `frontend/playwright.config.ts`, when
  `SHOTS=1`, launch Chromium with `--disable-partial-raster`, `--default-tile-width=8192`,
  `--default-tile-height=8192`, `--max-untiled-layer-width=8192` and
  `--max-untiled-layer-height=8192`. Without them a few pixels on rounded edges differ from run
  to run (`spike/phase-0/results.md`, check 4).
- **`frontend/shots*/` is ignored by git.** The pictures are never committed: before and after
  are drawn in the same job, so there is nothing to keep.

The workflows assume the visor is in `frontend/` and its tests answer the API themselves, as the
blueprint's do. A screen that moves by itself (a timer, a slideshow) needs its picture taken with
reduced motion or a controlled clock.

## The agreement (version 1)

The artifact is named `naia-shots-<head commit, 40 hex digits>` and is uploaded by a workflow run
on that commit. It holds:

```
manifest.json
before/<view>/<name>.png     for a screen that changed or was removed
after/<view>/<name>.png      for a screen that changed or was added
```

```json
{
  "version": 1,
  "base": "<commit of main>",
  "head": "<commit of the pull request>",
  "screens": [
    { "name": "home", "view": "desktop", "status": "changed",
      "before": "before/desktop/home.png", "after": "after/desktop/home.png" },
    { "name": "home", "view": "mobile", "status": "same", "before": null, "after": null }
  ]
}
```

`status` is `changed`, `added`, `removed` or `same`. `view` is the window the picture was drawn
in (the Playwright project). A screen that looks the same is listed without its pictures.

What NaIA accepts (`backend/src/naia/shots.py`): an archive up to 200 MB, a manifest up to 1 MB,
up to 500 screens, each picture up to 30 MB and all of them up to 400 MB, `name` and `view` of 1
to 120 characters with no slash. Every file must be a PNG. One file out of line and the whole set
is refused: the card then says why, and the change can still be opened on GitHub.

## What the gate decides

| The pull request… | `Design` | Who merges |
|---|---|---|
| changes `.claude/`, `.github/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`, `scripts/cloud-setup.sh`, `frontend/e2e/shots.ts` or `frontend/playwright.config.ts` | pending | the owner, in NaIA |
| makes a screen look different, adds one or removes one | pending | the owner, in NaIA |
| could not have its pictures taken or read | pending | the owner, after a look on GitHub |
| had no screen compared at all (no test took a picture, or none where the job looks) | pending | the owner, after a look on GitHub |
| does not go into the main branch (it is stacked on another branch) | pending | the owner |
| leaves every screen as it is on main | success | nobody: it merges when its checks pass |
| changes only the guide's screens (pictures named `guide-…`), and no file but documentation and the guide | success | nobody: it merges when its checks, `Review` among them, pass |

**The guide passes by itself.** The owner chose this on 2026-12-15: a change to how NaIA explains
itself needs no approval of his, while the reviewer still reads it (`main` requires `Review`).
Two lines at the top of the gate's script say what "the guide" is: `guide_shots`, a pattern for
the names of its pictures, and `guide_files`, a pattern every changed file must match (here
`docs/`, any `.md`, `frontend/src/guide/`, `frontend/src/text/` and
`frontend/e2e/guide.spec.ts`). A picture that disappears never counts as the guide's, so renaming
another screen's picture to `guide-…` waits. A project with no such guide sets both to empty.
A control path still waits, whatever else is true.

The owner's approval is the same status set to `success` on the commit he saw. A commit pushed
afterwards has no status until its own pictures are compared.

## What this does not cover

- **Only what a test visits is in the pictures.** A screen no browser test opens, or a state no
  test reaches, can change without the gate noticing. A new screen should come with a test that
  takes its picture.
- **The pictures and the list are made by the pull request's own code.** An agent that wanted to
  could hand in pictures that hide a change. The files that take the pictures are control paths,
  so changing them always waits for the owner; a second agent reviewing every pull request is
  what covers the rest (docs/plan.md, phase 2).
- **An agent acts with the owner's GitHub login** and could set the status itself. NaIA's record
  of approvals (`~/.naia/naia.db`) is where a real one is written; a status that only a GitHub
  App can set is phase 2.
- **Only tests tagged `@shot` are run** by the Screenshots job, and only in the test files that
  call `shot(` themselves (`e2e/**/*.spec.ts` and `.spec.tsx`). `shot()` fails a test without the
  tag in every run, so the project's ordinary checks catch a forgotten one. A picture taken
  through a helper of your own, in a file that never names `shot(`, is not found; if that leaves
  no picture at all, the gate waits for the owner instead of passing.
- **A picture is at `<view>/<name>.png`.** `shot()` refuses a name with a slash and a Playwright
  project without a name, and the job fails on a picture anywhere else, because it would be left
  out of the comparison in silence.
- **A pull request moved to main from another branch** keeps the pictures taken against its old
  base, and waits for the owner, until its next commit.
- **Running the Screenshots job again on an approved commit** sets the status again from the
  pictures, over the owner's approval. NaIA merges as soon as he approves, so there is rarely a
  commit left in that state.
- **A pull request opened before the project had `shots.yml`** gets no pictures and no status
  until main is merged into its branch.
- **The tagged tests run twice** in the Screenshots job (main and the pull request). In enver,
  11 pictures of six screens take about half a minute a side, installing included.
