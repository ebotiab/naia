# Working through a Claude project, with NaIA keeping the approvals

🇪🇸 [Leer en español](README.es.md) · Change this page and its Spanish copy together.

What a repository needs so that a Claude project does its work and NaIA keeps the approvals.
A Claude project (claude.ai/code, "Projects", a public beta) is a conversation with a
coordinator that hands each piece of work to a thread of its own; a thread is a cloud session,
so it goes on with the laptop closed. The owner talks in the project and approves in NaIA.

NaIA has no code for this, and can have none today: nothing creates a project or reads its
state by program. What joins the two is GitHub. A thread opens a pull request, the pull request
waits at the same two gates as any other (`docs/design-gate/`, `docs/review-gate/`), and NaIA
reads it from GitHub like any other.

It is how the owner asks for Claude's work for now: his decision of 2026-12-11 ("What the
owner decided", below). "Ask for a change" and "Launch in Claude" (`docs/launch/`) stay as they
are. It was tried once, that day, on the throwaway repository `ebotiab/naia-sandbox`, with two
small changes: read "What this does not cover" before relying on it for more. Since 2026-12-14
NaIA's own repository has its project ("The project of NaIA's own repository", below): its first
thread prepared its machine and passed every check that day, and its first change went through
the review and the owner's approval with its pictures, and merged.

### In 30 seconds

- 💬 The owner asks for Claude's work by talking in the project. A coordinator hands each piece to a thread, a cloud session.
- 🔒 A thread's pull request waits at the same two gates as any other: the review and, if a screen changed, the owner's approval.
- 🧭 NaIA starts nothing in a project. It reads the pull request from GitHub and shows it under "Needs you" when it waits for him.

```mermaid
flowchart LR
  owner(["🙋 Owner"]) -- "talks" --> project["💬 Claude project"]
  project -- "one thread per piece" --> thread["🤖 Thread, in the cloud"]
  thread -- "pull request" --> gates[("🔒 GitHub: Review and Design")]
  gates -- "a screen changed" --> naia{{"🧭 NaIA: Needs you"}}
  naia -- "Approve and merge" --> merged(["✅ Merged"])
  gates -- "nothing to see" --> merged
```

| Piece | Where | What it is for |
| --- | --- | --- |
| The two gates | The repository: `main` requires `Design` and `Review` | They are what holds a change. A project's instructions are words, and a thread can pass over words |
| `AGENTS.md` and the skills | The repository | A thread reads them by itself: that is where it learns to ask for the review and to leave the design to the owner |
| `scripts/cloud-setup.sh` | The repository | Prepares the thread's machine. In a thread nothing runs it: the project's instructions must |
| The project | claude.ai/code, "Projects" | The conversation the owner asks in. One repository |
| A cloud environment of its own | The project's settings, "Environment" | The machine the threads run on, with nothing of the owner's in it |
| "Your computer" set to "Off" | The project's settings, "Environment" | Keeps every thread off the Mac, where it would act with the owner's `gh` sign-in. A new project has it "On" |
| The instructions | The project's settings | Who the owner is, the set-up command, and what the project must not do |
| The repository on NaIA's list | `~/.naia/projects.toml` | So that its pull requests show on the board and under "Needs you". No routine is needed |

## 1. The repository

- **Both gates, required on `main`.** `docs/design-gate/README.md` and
  `docs/review-gate/README.md` have what each needs. This is the part that matters: in the
  trial, the project's instructions said nothing about review, design or merging, and both
  pull requests went through both gates all the same, because GitHub would not merge without
  them. A repository without the gates has nothing that holds a change (see `ebotiab/enver`
  under "What this does not cover").
- **`AGENTS.md` and the skills** (`ship-a-change`, `get-it-reviewed`), as any project NaIA
  directs has them. A cloud thread loads `CLAUDE.md` and the repository's skills, so the rules
  written there reach it without a word in the project.
- **`scripts/cloud-setup.sh`**, which a project generated from the blueprint has. A cloud thread
  runs no hook of `.claude/settings.json`, so the `SessionStart` hook that prepares a cloud
  session does not run in one, and it loads no `.mcp.json` either. The instructions below run
  the script by hand.

## 2. The project

Create it at claude.ai/code, "Projects", "New project". It is made by hand: there is no API and
no command for it. Give it a name and nothing else: leave "What do you want to work on?" and
"Context" empty, so that the coordinator starts nothing before the settings below are in
place. They are in Project settings (the gear in the project's header), as they were seen on
2026-12-14.

- **Repository**: this one, and no other, under Environment, "Repositories in every thread".
- **Environment**: a new cloud environment for this project alone, under Environment, "Cloud
  environment", "Add cloud environment". As it is offered: network "Limited", package managers
  allowed, no secrets, no variables, no set-up script. The trial's is `sandbox-prueba`.
- **"Your computer"**: "Off", under Environment. It is a menu with "Off", "On" and "On, with
  worktrees"; a new project has it "On", and "Off" asks to confirm. A thread that runs on the
  Mac uses the owner's own `gh` sign-in, which can do what NaIA does for him: set `Design`,
  merge, change what `main` requires. A Claude cloud session could do none of the three when
  it was put to the test (`spike/phase-0/results.md`, check 1); that test was not repeated
  from a thread.
- **Connectors**: a thread gets every connector of the owner's account (mail, drive,
  databases). Turning one off inside a thread changes the account's default, for everything
  else he uses Claude for. The trial left them untouched and told the project to use none:
  that is a sentence, not a lock.
- **Model**: under General, "Models". The trial ran the coordinator and the threads on Opus
  5.5; a project made on 2026-12-14 came with Opus 5.5 for both, and "Medium" effort for the
  threads. One task takes another model when the owner asks for it in his message; nothing
  says that the coordinator chooses one by itself. Since 2026-12-23 the owner's choice is Opus
  5.6 for everything, and NaIA's project is set to it: choose it in a new project too.
- **Initial goal**: under Memory, one or two sentences on what the project is for, in the
  owner's own words. Optional. How to work goes in the instructions, not here.
- **Instructions**: under General, up to 16,000 characters. The trial's, whole, are below.
  Change the first paragraph to the owner's language, and the name of the file in `/tmp` to
  the project's.

```text
Talk to the owner in Spanish, in short, plain sentences: they decide what gets built and how it looks, and they do not read code.

The repository's SessionStart hook does not run in project threads. From the repository root, run this first, and again whenever the thread resumes after a pause:
  CLAUDE_ENV_FILE=/tmp/sandbox-env.sh bash scripts/cloud-setup.sh --force
Start every later command that uses make, uv, npm or the tests with:
  . /tmp/sandbox-env.sh &&
If the set-up says "NOT fully ready" and you cannot fix it, stop and say what is missing.

Work only on what the owner asks for in the project conversation. Do not add repositories or create scheduled tasks. Use no connector.
```

`--force` makes the script run wherever it is called, and `CLAUDE_ENV_FILE` is where it writes
the two variables the later commands need (`PATH`, with the tools it installed, and
`E2E_CHROME_PATH`, the browser the tests use). At a session's start Claude Code names that file
itself and loads it; in a thread each command loads it.

They say nothing about review, design or merging, on purpose: the threads took all of that from
the repository's `AGENTS.md` and skills.

### The project of NaIA's own repository

Made on 2026-12-14, at the owner's request and in his Chrome, with the name "NaIA": the
repository `ebotiab/naia` alone, a new environment `naia` as it is offered, "Your computer"
"Off", the models it came with, and an initial goal in his words of that day ("What the owner
decided").

The same day its first thread, "Comprobar arranque del entorno", prepared its machine as
the instructions below say and passed the whole of `make check` (15 steps, 290 browser tests)
in about 4 minutes, changing no file.

Then the first change made by a thread there, `ebotiab/naia#38`, which corrected these lines. It
went the whole way: the review, a finding fixed, the pictures, the owner's approval in NaIA and
the merge, with nothing asked of him but that approval.

| Time (UTC) | What happened |
| --- | --- |
| 12:58:02 | The owner's request, in the project's conversation |
| 13:02:50 | #38 opened from `claude/project-thread-t4ze8s` |
| 13:02:54 | The thread asked for the review, 4 seconds later, as the skill `get-it-reviewed` says |
| 13:04:30 | Codex found one thing: the introduction of this page still said that no thread had worked here |
| 13:04:42 | `Review`: failure |
| 13:04:44 | The thread pushed the fix, and asked for the review again 3 seconds later |
| 13:06:07 | Codex's verdict on the fix: no findings |
| 13:06:18 | `Review`: success |
| 13:07:04 | `Design`: pending, 4 of the guide's screens look different. #38 waited for the owner in NaIA |
| 13:19:39 | `Design`: success, approved by the owner in NaIA |
| 13:19:44 | #38 merged by itself, 17 minutes after it opened |

The push of the fix cancelled the browser tests still running on the first commit, so its
`Frontend` showed red; the tests of the last commit passed. That red is not a fault.

The same day, at his request, two other projects were deleted for good: "NaIA app"
(2026-12-09, where the idea of NaIA began, with no repository) and the trial's,
"naia-sandbox prueba" ("The trial", below). Deleting a project removes its conversation, its
threads and its memory, and leaves the branches and pull requests on GitHub as they are:
`ebotiab/naia-sandbox#66` is still open, with no thread behind it. The trial's environment,
`sandbox-prueba`, was not deleted.

Its instructions say more than the trial's. Their set-up lines were tried by that first thread;
what a thread does with the rest is still to be seen.

```text
This project is NaIA (repository ebotiab/naia): the owner's cockpit to direct AI coding agents across his projects. He decides what gets built and how it looks, and he does not read code. Talk to him in Spanish, in short, plain sentences: the conclusion first, no jargon, one decision at a time, and a small table or diagram when the matter has steps or branches.

WHERE NAIA IS GOING
What the owner said on 2026-12-14: Claude projects, like this one, already give him what he first wanted from NaIA, a place to write about anything in a project while the AI manages the sessions in the cloud, so he now sees that part of NaIA as unnecessary. Where he thinks NaIA can stay useful is as the one place that brings his Claude Code and his Codex subscriptions together and coordinates both. He has not asked to retire anything yet. docs/plan.md may not say this yet: when it disagrees with what he says in this conversation, his latest words win, and you tell him the document is behind.

SET-UP IN EVERY THREAD
The repository's SessionStart hook does not run in project threads. From the repository root, run this first, and again whenever the thread resumes after a pause:
  CLAUDE_ENV_FILE=/tmp/naia-env.sh bash scripts/cloud-setup.sh --force
Start every later command that uses make, uv, npm or the tests with:
  . /tmp/naia-env.sh &&
If the set-up says "NOT fully ready" and you cannot fix it, stop and say what is missing.

HOW THE WORK FLOWS
AGENTS.md and the repository's skills are the rules. Read AGENTS.md before anything else and follow it as written: one task per branch and per pull request, make check before the pull request, the ship-a-change skill to open it, and the get-it-reviewed skill right after opening it and after every push.
main requires four checks: Backend, Frontend, Design and Review. Never set Design or Review, never merge around them and never change what main requires. A change the owner would see on screen waits for his approval in NaIA ("Needs you"): tell him so in one sentence and end there. Everything else merges by itself once the checks pass.

WHAT HAS NO ISSUE HERE
A thread's work starts from the owner's words in this conversation, not from a GitHub issue. So, where a skill says to write on the issue:
- A question for him is asked in the thread: what happens, why it matters, the options with the recommended one first. Then wait.
- Work that is demanding by AGENTS.md's table (security or privacy, sign-in, who can read or change what, the data model of something new, a cross-cutting change, anything that acts for the owner): show him the plan in the thread and wait for his go-ahead before any code.
- A review that does not settle after the steps of get-it-reviewed: say what the reviewer holds, and stop.
- Anything noticed outside the task becomes a new issue with the write-an-issue skill, without the label approved.
The "Ask first" list in AGENTS.md applies as it is.

THREADS
One thread per independent piece of work. A follow-up goes to the thread that did the work. At most one thread at a time changes the API: the generated files collide between branches. Answer in the conversation, without a thread, when the answer only takes reading (what is pending, how something works, what a pull request waits for).
Threads use the project's model, Claude Opus 5.6 (claude-opus-5-6), for any task, light or demanding. The owner decided this on 2026-12-23: Fable is no longer needed for demanding work.

NOT HERE
- Cloud threads only. Never work on the owner's computer: there a thread would act with his own GitHub sign-in, and the NaIA he uses runs there.
- Use no connector (mail, calendar, databases, chat): nothing in this project needs one.
- Do not add repositories or create scheduled tasks unless he asks for it in this conversation.
- If something a thread needs is missing (a secret, a site the network blocks, a tool), say exactly what in the first message and stop. Do not substitute, mock or guess.
```

What is in them and not in the trial's: where NaIA is going, the two gates by name, and what
a thread does where a skill expects an issue (a question, a plan before `demanding` work, a
review that does not settle). Those three are the gap "Not tried" names below; the
instructions are a first answer to it, in words a thread can pass over.

## 3. NaIA's list

An entry for the repository in `~/.naia/projects.toml`, as for any project on the board
(`projects.example.toml`). It needs no `[project.claude]`: NaIA starts nothing in a Claude
project.

## What the owner does

| He wants to | Where | How |
| --- | --- | --- |
| Ask for a change | The project's conversation, on claude.ai or in the Claude app | In his own words. The coordinator opens a thread for each piece |
| Answer a thread's question | The project's conversation, or "Waiting on you" there | NaIA does not show it: a thread asks in the project, and makes no issue |
| See the work in progress | The project | Its threads are not under "Sessions" in NaIA, which lists only what NaIA started |
| Approve what changes on screen | NaIA, "Needs you" | "Approve and merge", as for any other change |
| See what merged | NaIA's board, or GitHub | A change with nothing to approve merges by itself once the review passes |

In short: he talks in the project, he approves in NaIA.

## What the owner decided

The investigation of 2026-12-11 recommended this for Claude's work. The same day, after the
trial, the owner decided, in his words:

> De momento creo que podemos empezar con la opción más simple que es tener las dos puertas,
> pero para el futuro podríamos investigar la posibilidad de NaIA como única puerta que pudiera
> interactuar con ambas suscripciones tal y como logro hacer desde sus apps y así simplificar
> la estrategia puesto que desde un mismo sitio podría lograr lo que antes tenía que hacer
> desde dos apps separadas.

His "puertas" are the places he asks for work from, one per subscription, not the gates
`Design` and `Review`. What follows from it:

| What | Where it stands |
| --- | --- |
| He asks for Claude's work in the repository's Claude project, and approves in NaIA | Today |
| He asks for Codex's work in NaIA, and approves in NaIA | Today, since 2026-12-15 (his choice that day, `docs/plan.md`): "Launch in Codex" on a ready `light` or `standard` task (`ebotiab/naia#29`, `docs/launch/README.md`), with Claude reviewing what Codex writes (`docs/review-gate/README.md`). Not tried from NaIA on the sandbox yet. Asking Codex in his own words is `ebotiab/naia#43`, not approved |
| NaIA as the one place to ask for both subscriptions' work | An idea to look into later. Not a task, not approved (`docs/plan.md`, the open question of that date) |
| "Ask for a change", "Launch in Claude" and "Sessions" | As they are. He did not ask to retire them |

On 2026-12-14, after trying projects, he said where NaIA goes from here, in his words:

> En Claude ahora existen los claude projects en modo beta. Y los estoy probando y me están
> gustando porque cumplen con lo que en un principio buscaba implementar en NaIA pero ahora ya
> veo innecesario: tener un sitio donde poder simplemente escribir sobre cualquier asunto
> relacionada a un proyecto y que fuera la misma IA quien gestionara las sesiones que se
> crearan (eligiendo el mejor contexto, modelo y modo para ello) para contestar y resolverlo,
> y todo desde un servidor externo en la nube en vez de desde mi portátil local. Por lo que
> ahora el enfoque por el que creo que NaIA podría seguir siendo útil sería el de unificar mi
> cuenta de claude code y codex en una única plataforma y poder coordinar ambos en un mismo
> lugar.

It is a direction, not a task: he asked to build nothing and to retire nothing.

| What | Where it stands |
| --- | --- |
| A place to write about anything in a project, with the AI handing the work to cloud sessions | The Claude project is that. No more of it is built in NaIA |
| "Ask for a change", "Launch in Claude" and "Sessions" | They work. They are the part he no longer sees as necessary, and he did not ask to retire them: that would be a task of its own, his to approve |
| NaIA as the one place that brings his Claude Code and Codex accounts together and coordinates both | The direction now. Still not a task: what to build for it is the investigation of `ebotiab/naia#35`, which he has not approved |
| A Claude project for NaIA's own repository | Made that day ("The project of NaIA's own repository", above) |

## What NaIA sees of a thread's work

A thread's pull request comes from a branch named `claude/project-thread-<code>`. It closes no
issue and carries no `naia:` mark: there was never a task on GitHub, a launch or a claim. Its
description has the sections `ship-a-change` asks for, and ends with the Claude app's own
signature line.

| What | What NaIA shows |
| --- | --- |
| The pull request | A change of Claude's (the branch starts with `claude/`), with no task behind it |
| It waits at the design gate | "Needs you", for the design, with "Approve and merge" |
| The thread | Nothing. No session is listed, and there is no "Open the session" |
| A question the thread asks | Nothing. It is in the project, not on GitHub |

## The trial

On 2026-12-11, in the project "naia-sandbox prueba" (deleted on 2026-12-14: what it showed is
on this page), set up as section 2 says. It was made in
the owner's Chrome, at his request. One request was sent in the project's conversation: two
small changes, each in its own thread and pull request. One was a footer line on the home
page, with the words "ask me which sentence first"; the other, the app's name in
`/api/healthz`.

| Time (UTC) | What happened |
| --- | --- |
| 12:35:08 | The request was sent. The coordinator opened two threads |
| about 12:35:45 | The footer thread's question reached the owner in the project's conversation and under "Waiting on you", and nowhere else: no issue was made |
| 12:36:39 | `ebotiab/naia-sandbox#65` (the name in `/api/healthz`) opened from `claude/project-thread-7uin9s` |
| 12:36:47 | The thread wrote `@codex review` on it, 8 seconds later, through the Claude app and as `ebotiab` |
| 12:36:49 | `Design`: success, "No visual or control-path change" |
| 12:38:00 | Codex's verdict: no findings |
| 12:38:13 | `Review`: success |
| 12:38:36 | #65 merged, 3 minutes and 28 seconds after the request |
| 12:38:40 | `ebotiab/naia-sandbox#66` (the footer; it touches `frontend/`) opened from `claude/project-thread-otzmam` |
| 12:38:46 | The thread wrote `@codex review` on it |
| 12:38:48 | `Design`: pending, "Waiting for the owner's approval" |
| 12:40:07 | `Review`: success. The pull request was marked to merge by itself, and GitHub held it for `Design` |

After that:

- A working copy of NaIA (`OverviewService`) showed #66 as needing the owner, for the design,
  as Claude's, with no issue.
- The coordinator's summary told the owner to approve the design in NaIA.
- #66 was left open for him.
- The project's usage read 5.2 M tokens, 5 M of them cache reads and 14.2 K written by the
  model. What share of the week's allowance that is could not be read.

Two things seen in passing. The Claude app adds its signature line under the two words
`@codex review`; Codex reviewed all the same. And the threads asked for the review 6 and 8
seconds after opening their pull requests, without a word about it in the project.

## What this does not cover

**Not tried.**

- A large job: the trial was two changes of a few lines.
- How much of a week's allowance a project takes.
- A question that needs an issue: the plan before any code (`propose-a-plan`), a question in
  the form NaIA shows as a card (`ask-the-owner`), and a review that does not settle
  (`get-it-reviewed`, step 5, which asks on the issue). A thread's pull request has no issue.
- A thread after a long pause.
- What a thread may do on GitHub by itself: set a status, merge while a gate waits, change what
  `main` requires. A Claude cloud session started by a routine could do none of it; no thread
  was asked to try. The trial shows only that GitHub held #66 for `Design`, and NaIA's own project #38.
- A scheduled task inside a project (scheduled tasks, formerly routines, are still a research
  preview). The trial's instructions forbid them.

**What Claude does not offer.**

- A project is a beta: what is written here was seen on 2026-12-11 and is Anthropic's to
  change.
- No API and no command creates a project, posts into one or reads its state. Claude Code
  2.1.341 has `/send-to-project`, which posts into a project only when the owner runs it and
  confirms: NaIA cannot use it.
- The owner's account settings on claude.ai cannot be opened through Claude in Chrome. That is
  why the share of the week's allowance was not read, and why what needs those settings is the
  owner's to do by hand.
- On 2026-12-14 the clicks and the typing of Claude in Chrome did not reach claude.ai's
  buttons at all: "New project", the gear and every menu stayed shut, whether the click named
  a place on the screen or the button itself. Filling a field through the extension's form
  tool worked, and so did pressing a button from a script in the page. The project of NaIA's
  own repository was made that way.

**Where there is no gate.** `ebotiab/enver` requires only `Backend` and `Frontend` on `main`:
its design gate is in `ebotiab/enver#156`, not merged. The project being tried there holds a
visible change with a written instruction, not with a gate. That is a different thing from what
this page describes.

**Codex.** A Claude project gives work to Claude only. Since 2026-12-15 the owner asks for
Codex's work in NaIA ("Launch in Codex", `docs/launch/README.md`), and Claude reviews what Codex
writes (`ebotiab/naia#28`). A launch from NaIA was not tried on the sandbox yet. ChatGPT also has its own coordinator, the dot, which by its pages
can create Codex cloud tasks with the computer off. Nothing there says that a dot watches
GitHub, follows `AGENTS.md` or opens pull requests by itself. It was not tried, and the owner
is asked before any trial of it.

## Sources

Read on 2026-12-11, and the first again on 2026-12-14:

- [Claude projects](https://code.claude.com/docs/en/claude-projects.md): the beta, threads as
  cloud sessions, what a cloud thread loads and what it does not, the connectors, no API. On
  2026-12-14 also: the settings a project has, 16,000 characters of instructions, the model of
  one task asked for in the message, and project memory, which every cloud thread reads.
- [Scheduled tasks](https://code.claude.com/docs/en/routines.md), formerly routines.
- [Dots](https://learn.chatgpt.com/docs/dots.md) and
  [their tasks and memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory.md).
- The trial itself: `ebotiab/naia-sandbox#65` and `ebotiab/naia-sandbox#66`, whose statuses and
  comments carry the times above.
