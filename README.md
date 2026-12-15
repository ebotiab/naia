# NaIA

A cockpit to direct AI coding agents across your projects.

<!-- The lines between project:start and project:end are this project's own: introduce it here.
The template never changes them, so `copier update` cannot conflict there ("Template updates"). -->

<!-- project:start -->
NaIA shows, for each of your projects, what the agents are doing and what is waiting for you.
You decide what gets built and how it looks; Claude Code writes the code in cloud sessions that
keep working while your Mac sleeps, and Codex takes the light and standard tasks of a project set up for it (in such a project each agent reads what the other wrote before it merges). GitHub is the source of truth: NaIA reads
issues, pull requests and checks, and keeps nothing that GitHub already knows.

It runs only on your Mac. The research, the decisions and the roadmap are in
[docs/plan.md](docs/plan.md) (in Spanish).

### In 30 seconds

- 🙋 **You** say what you want, answer when an agent asks, and approve what changes on screen.
- 🤖 **Claude and Codex** write the code in the cloud. Where a project has the review, each reads what the other wrote.
- 🔒 **GitHub** holds every change until its checks pass and, if a screen changed, until you approve it.
- 🧭 **NaIA** shows you only what waits for you, and acts for you only when you press a button.

```mermaid
flowchart LR
  you(["🙋 You"])
  naia["🧭 NaIA, on your Mac"]
  project["💬 Claude project"]
  agents["🤖 Claude or Codex, in the cloud"]
  github[("🔒 GitHub: checks and review")]
  needs{{"🟡 Needs you"}}
  merged(["✅ Merged"])
  you -- "Ask for a change / Launch" --> naia
  you -- "talk" --> project
  naia --> agents
  project --> agents
  agents -- "pull request" --> github
  github -- "a screen changed" --> needs
  needs -- "you approve" --> merged
  github -- "nothing to see" --> merged
```

### What you see

| Screen | What it is for |
| --- | --- |
| **Needs you** | The first screen: only what waits for you. A visible change to approve, a session's question or plan to answer, a review that was not settled, a change that stopped moving. When nothing does, it says so. |
| **Board** | Every task of every project under its state, from an idea to done. A task that is ready has "Launch in Claude", and "Launch in Codex" where its project is set up for Codex. |
| **Sessions** | The Claude sessions and Codex tasks NaIA started, newest first: the task and agent of each, whether it is still working, and, for a Claude session, a link to open it on claude.ai. |
| **How it works** | A guide to NaIA itself (below). |

"Ask for a change" is on every screen, and every screen reads in English or in Spanish.

### How it works

NaIA explains itself: "How it works" is a guide in ten short chapters, in English and Spanish,
each opening with a box of three points that says it in short.
It follows a request from your words to the merged change, says what waits for you and why,
which agent and model do the work, the habits the agents keep, where your logins are, how to
work through a Claude project, and what is planned and not built. Each chapter ends with the
files it was written from.

### Start it

```sh
make setup     # once: dependencies
make dev       # the API on 127.0.0.1:8000 and the visor on http://localhost:5173
```

NaIA shows the repositories listed in `~/.naia/projects.toml`
([projects.example.toml](projects.example.toml) has the format). It reads GitHub through the
`gh` CLI with your own login (`gh auth login`), and keeps no token.

### Keep it running

```sh
make install   # once: NaIA stays at http://localhost:6242, from login on
```

That address is the one to keep. It is a copy of `main` of its own (`~/.naia/app`), apart from
any folder you or an agent work in. When `main` has something newer, NaIA says so above every
screen, with what changed, and becomes that version by itself within about ten minutes ("Update
now" does it at once; `NAIA_AUTO_UPDATE=false` makes it wait for your click). `make uninstall` stops it. `make dev` is for working on NaIA, and runs beside it.

### Ask for a change

"Ask for a change", on every screen, opens a box: pick the project and say what you want in your
own words. NaIA writes it as a task of that project and starts a Claude cloud session on it. The
session turns your words into one task, or into several parts done one at a time; a request
split into parts stays on the board and says how many of them are done. What changes on screen
still waits for your approval.

A session stops before any code in two cases, and each reaches you under "Needs you" as a card
you answer there:

- **A question**, when what you want is in doubt. The card shows it with its options and the
  one the session would take: choose one or write, then "Send answer".
- **A plan**, when the work is expensive to get wrong, or when you ticked "Show me the plan
  before any code" in the box. The card shows what the session intends to build: "Approve the
  plan" or "Change something".

In a project where every change is reviewed before it merges ([docs/review-gate/](docs/review-gate/README.md)),
a third card can reach you, after the code: **a review that was not settled**. It shows what
the reviewer wrote and what the session thinks: "Merge it as it is" or "Tell it what to do".
Only you can overrule the reviewer. The reviewer is never the agent that wrote the change:
Codex reads what Claude writes, and Claude reads what a Codex task writes.

NaIA writes your answer on the task and tells the session, which goes on. Telling it needs
Claude Code signed in on your Mac (`claude auth login`); when that sign-in has run out, the card
says so, and your answer is on the task all the same.

It works for the projects that have a routine: [docs/launch/](docs/launch/README.md) has the
ten minutes of set-up, the same that "Launch in Claude" needs.

For now you ask for Claude's work another way, by your decision of 2026-12-11 after one
trial: talk in the repository's Claude project (claude.ai/code, "Projects", a beta) and
approve in NaIA. NaIA starts nothing there. It shows the changes the project's threads
propose, which wait at the same two gates as any other, and not their questions, which stay
in the project. "Ask for a change" and "Launch in Claude" work as this page says: nothing was
retired. [docs/projects/](docs/projects/README.md) has what a repository needs, what was
tried and what was not. NaIA's own repository has its project since 2026-12-14.

That day you also said where NaIA goes from here: a Claude project already is the place to
write about a project and have the work handed out in the cloud, so NaIA need not be that, and
what NaIA is for is bringing your Claude Code and Codex accounts into one place. On 2026-12-15
you chose how: NaIA is where you ask Codex for work and approve both agents' work, and Claude's
work you keep asking for in its project. Its first piece is "Launch in Codex" (below);
[docs/plan.md](docs/plan.md) has your words and the tasks that follow.

### Approve and launch

- **Approve.** A visible change that waits for you has an "Approve and merge" button. NaIA
  approves the exact commit the card shows and asks GitHub to merge it. The repository must
  require a commit status named `Design` on `main` (the project's `gate`).
- **Launch.** A task that is approved and that nobody took has a "Launch in Claude" button when
  its project has a routine. Create the routine at claude.ai/code/routines with an API trigger
  ([docs/launch/](docs/launch/README.md) has its instructions), then store its two values in your
  Keychain under a name of your choice and give that name to the project
  (`[project.claude] keychain = "<name>"`):

  ```sh
  security add-generic-password -s <name> -a routine-fire-url -w '<the routine's address>'
  security add-generic-password -s <name> -a routine-fire-token -w   # asks for the token: it stays out of your shell history
  ```

  A project can have a second routine with a lighter model. `[project.claude.levels]` names
  the routine that takes each level, and a task starts on the one its level names; its card on
  the board says the level ("Simple", "Standard", "Delicate"). A request, and a task with no
  level, start on the main routine.
- **Launch in Codex.** In a project set up for it, a ready `light` or `standard` task that is
  neither a request of yours nor `plan-first` also has "Launch in Codex". NaIA runs its own copy
  of Codex on your Mac, apart from the one you use, which starts the task in Codex cloud and lets
  go: the task goes on alone and opens its pull request from a `codex/` branch. Install that copy
  and sign it in once, then add an empty `[project.codex]` under the project
  ([docs/launch/](docs/launch/README.md#launching-in-codex) has the commands and what the
  repository needs). NaIA checks the copy before each launch and says in one sentence what to do
  when it is missing, too old or signed out.

NaIA writes each request, launch, answer, approval and update in `~/.naia/naia.db`, before and
after it happens.

### See the sessions

"Sessions" lists the Claude sessions and Codex tasks NaIA started, from "Ask for a change",
"Launch in Claude" or "Launch in Codex", newest first, each Claude session with "Open the
session" (NaIA does not know a Codex task's page: follow it on its task). Claude offers no way to ask what a session
is doing, so its status is read off its task on GitHub: "Working", "Finished", "Needs you" when
its task stopped, "Unknown" when NaIA cannot tell. A session NaIA did not start is not listed.

### See a change before and after

A visible change that waits for you shows a small picture of each screen it touched. Press one to
compare the screen before and after, with what differs boxed, and approve from there.

The project takes the pictures, in a workflow that runs on each pull request, and NaIA brings
them from GitHub the first time you look (it keeps them in `~/.naia/shots` for two weeks).
[docs/design-gate/](docs/design-gate/README.md) has the three files a project needs and what
they agree on with NaIA. A project without them still works: its card says it sent no
screenshots, and you open the change on GitHub.
<!-- project:end -->

- **API**: FastAPI on Python 3.14, traces in Logfire.
- **Visor**: Vite + React + TypeScript + Tailwind CSS 4, calling the API through a client typed from its OpenAPI schema; screens with their own addresses (React Router) that read and change data through typed query hooks (TanStack Query).
- **Deploy**: none. It runs on your Mac with `make dev` ("Deploy").

Working with a coding agent? It reads [AGENTS.md](AGENTS.md), which has the layout, the commands
and the conventions; this README covers the same ground for people.

## Start from scratch

You need [uv](https://docs.astral.sh/uv/), [Node 26](https://nodejs.org). Then:

```bash
make doctor   # checks the tools and says how to fix what is missing
make setup    # installs everything
make dev      # API on http://localhost:8000/api, visor on http://localhost:5173
```

The API documentation is at http://localhost:8000/docs while `make dev` runs. Nothing needs
credentials locally: Logfire sends nothing without a token.
Optional local settings: `backend/.env.example` and `frontend/.env.example`.

## Everyday commands

| Command | What it does |
| --- | --- |
| `make check` | Formatting, lint, types, API contract, tests, build and Playwright: what the CI runs. |
| `make test` | pytest and Vitest; `make e2e` runs Playwright. |
| `make coverage` | The backend lines that no test runs (a report, no threshold). |
| `make fmt` | Formats and auto-fixes the code. |
| `make types` | Regenerates the OpenAPI schema and the visor's API types after an API change. |
| `make github-setup` | Creates the labels and the queue issue that agents work from (once; needs `gh`). |
| `make help` | Lists every target. |

## Python in VS Code

After `make setup`, open the repository root as a trusted workspace in VS Code. Install the
recommended extensions and select the Python interpreter in `backend/.venv`. The Astral ty
extension finds the locked executable there and provides Go to Definition, completions and
diagnostics. Ruff formats Python and sorts imports on save.

To reproduce the editor's diagnostics in a terminal:

```bash
cd backend
uv run --locked ty --version
uv run --locked ty check
```

This project requires Pyright in `make check` and the Backend CI check. From `backend/`, run
`uv run --locked pyright` to reproduce it. The separate `ty (informational)` CI job annotates the
pull request with the editor's findings.

When updating from Pylance, run `uv sync` in `backend/`, commit the updated `backend/uv.lock`
and reload the VS Code window. Copier keeps the project's saved `type_checker` answer.

## Deploy

There is none: NaIA runs only on your Mac. `make dev` starts it, and the API answers only to
`127.0.0.1` and `localhost`. Merging a pull request does not change the copy you are running; you
update it yourself (`git pull`, then `make setup` if dependencies changed).

**GitHub.** Protect `main`: require pull requests and the checks `Backend` and `Frontend`, and
allow auto-merge (Settings → General → "Allow auto-merge"). `make github-setup` creates the labels
and the queue issue of [Handing work to agents](#handing-work-to-agents).

## Handing work to agents

Every agent session starts from zero, so the agreement with all of them is written down:
`AGENTS.md` ("How the work flows", "Issues") says how work is chosen, what an agent decides alone
and records for you, the short list of things it asks first, and when it stops. Your side of it:

1. **Have the work written as issues.** Ask an agent ("write an issue for …"): it uses the
   `write-an-issue` skill. Each issue states its level, which says how much model it needs, and
   "Done when", which is what you will get. Read that part before approving.
2. **Approve.** Add the label `approved` (`gh issue edit <number> --add-label approved`, or on the
   issue's page) and list the issue in the pinned "Queue" issue, in the order you want. Without the
   label an issue is an idea that no session takes; `parked` says not now.
3. **Start a session on the next one.** Open the project with your agent, with a model that
   matches the issue's level, and say "take the next approved issue" or "take issue 12". One
   session per issue. A `demanding` issue starts with "plan issue 12"; the code comes after you
   have read the plan.
4. **Look at the result.** The pull request maps each criterion to its test, lists the
   "Decisions made" for you to disagree with, and ends with "How to see it". A session that could
   not finish says on the issue what it tried and what fails, and labels it `parked`: answer
   there, then take `parked` off for the next session.

Create the labels and the queue issue once per repository, with `gh` signed in:

```bash
make github-setup   # level:light, level:standard, level:demanding, approved, parked, queue, and the pinned "Queue" issue
```

It only creates what is missing, so it is safe to run again. New issues can also be written on
GitHub's page: the "Task" form asks for the same sections the agents write.

### Running the queue while you are away

The template ships no orchestrator and no always-on service: in a one-person project your
attention is the limit, not the number of agents. Two ways to keep the queue moving, both with
the `take-the-next-issue` skill as the whole prompt:

- **A cloud or background session per issue, started by hand.** Start one on this repository
  with the prompt "use the take-the-next-issue skill" (or "take issue 12"). It needs the
  repository, GitHub access that can read issues and open and merge pull requests, and an
  environment where `make setup` and `make check` pass: [Cloud sessions](#cloud-sessions) says how
  one prepares itself. Where `make check` cannot run, tell the session to open the pull request
  and stop instead of merging: merging deploys.
- **A scheduled session.** Your agent's scheduler, or a timer on a machine of yours that starts
  the agent without a terminal, runs the same prompt every few hours, with the levels that
  session may take ("take the next approved issue of level light or standard"). It takes one
  issue per run and ends.

Run one at a time: two sessions that both change the API collide on
the generated API files, and every merge is a deploy you want to be able to tell
apart. To stop it, turn the schedule off; or take `approved` off the issues, since a session that
finds nothing approved ends without doing anything; `parked` holds back a single issue. Give
these sessions GitHub access only: no cloud or database credentials. What needs them is on the
"Ask first" list of `AGENTS.md`, and a session that reaches it stops and writes to you on the issue.

### Cloud sessions

An agent can work on this repository from a session that runs in the cloud instead of on your
computer, so you can start a task from a phone and come back to a pull request. In Claude Code
(claude.ai/code) the repository prepares such a session by itself: `.claude/settings.json` has a
`SessionStart` hook that runs `scripts/cloud-setup.sh`, which does nothing on your computer.

| On your computer | In a cloud session |
| --- | --- |
| Playwright downloads its Chromium | The Chrome the image ships (`E2E_CHROME_PATH`): Playwright's download hosts are outside the default network allowlist. |
| Your npm | npm is updated to 11, which `frontend/.npmrc` needs. |
| `make setup` by hand | The script runs it and prints one line with the result; the agent fixes what it reports before the task. |
| `gh pr` and `gh issue` | The REST API through `gh api`: the session's GitHub access refuses the other one (`ship-a-change` has the calls). |

Once: connect GitHub to the cloud environment with access to this repository. The default
environment is enough (limited network access, package managers allowed). Never put a database
connection string or a deploy token in the environment: a session does not need them, and any
command it runs could read them. Another tool's cloud environment can run the same script as
its set-up step: `bash scripts/cloud-setup.sh --force`.

To let cloud sessions see production, give the environment a read-only Logfire API key (the
Logfire step of the deploy instructions says which) as a **network secret**, not as a variable:
type Bearer, header `Authorization`, allowed host `logfire-eu.pydantic.dev`. The cloud's proxy adds it
to the requests for that host after they leave the session, so the key itself is never inside it.

## Skills for coding agents

Codex and Claude Code find the same instructions and skills in this project. Codex reads
`AGENTS.md` and `.agents/skills/`; Claude Code reads `CLAUDE.md`, which imports `AGENTS.md`, and
`.claude/skills/`, a link to `.agents/skills/`. Open the project's folder in the Codex app, or run
`codex` or `claude` in it. `make check` fails if one of those files or the link goes missing.

Codex reads the first 32 KiB of `AGENTS.md` unless a setting says otherwise, and cuts a longer
file there. `.codex/config.toml` raises that to 64 KiB (`project_doc_max_bytes`), and `make check`
fails if `AGENTS.md` grows past it. Codex applies that file only in a project you trust: say yes
when it asks.

`.agents/skills/` gives agents the project's own procedures and links to the skills that FastAPI,
Typer and Logfire ship in their packages, so the guidance matches the
installed versions. More skills that fit this project live in other repositories; add the ones you
want with [`npx skills`](https://github.com/vercel-labs/skills) (it needs Node), which records the
commit of each in `skills-lock.json` (commit it). `--min-release-age=7` runs a release of the tool
that is at least 7 days old, as the rest of the project installs:

```bash
npx --min-release-age=7 skills add pydantic/skills --skill pydantic                # Pydantic models and validation
npx --min-release-age=7 skills add pydantic/skills --skill logfire-query           # query this project's traces
npx --min-release-age=7 skills add pydantic/skills --skill logfire-frontend        # browser errors and Web Vitals
npx --min-release-age=7 skills add microsoft/playwright-cli --skill playwright-cli # drive a browser from the agent
```

They are read as instructions: look at what a skill says before adding it.

## Commit style

This project uses `commit_style=gitmoji` for commit subjects, PR titles and final squash
subjects. Use one Unicode emoji followed by a space and an English imperative summary,
for example `🐛 Reject expired sessions`. The small category list is in `AGENTS.md`. Keep the summary descriptive by itself.
The `ship-a-change` skill carries the final PR title into the squash commit on `main`.
This convention does not automate versions or changelogs.

To use messages without emojis, run `copier update --defaults --data commit_style=plain` from a
clean worktree; to opt into emojis, use `--data commit_style=gitmoji`. Commit the saved answer in
`.copier-answers.yml` together with the generated instructions. Later updates keep that choice.
Older projects without the answer take `gitmoji`; pass `--data commit_style=plain` on their first
update to preserve plain messages. Existing commits are never rewritten.

## Template updates

This project was generated with [Copier](https://copier.readthedocs.io) from `full-stack-blueprint`.
To take later improvements: commit or stash your work, run `copier update --defaults`, resolve
conflicts, then `make setup && make check`. The template's release notes say what each version
changes (its repository is `_src_path` in `.copier-answers.yml`).

An update rewrites the lines the template improved and keeps your changes around them; it leaves
conflict markers only where both changed the same lines. Who owns what:

| | Files | On an update |
| --- | --- | --- |
| Yours alone | `project.mk` (your make targets and check steps); the lines between `<!-- project:start -->` and `<!-- project:end -->` in `README.md` and `AGENTS.md`; every file you add (routes, migrations, tests, screens, skills) | Never touched, never a conflict. |
| The template's | The rest of `README.md` and `AGENTS.md`, the `Makefile`, `scripts/`, `.github/`, the skills in `.agents/skills/` it shipped and the deploy files | Brought up to date. Put what is yours in the places above instead of editing these: an edit here conflicts when the template changes the same lines. |
| Shared | The code the project grows from (`backend/src/`, `frontend/src/`, the tests) and the dependency lists | Merged. The example route and page are meant to be replaced; raise a dependency's range only when the code needs it. |
