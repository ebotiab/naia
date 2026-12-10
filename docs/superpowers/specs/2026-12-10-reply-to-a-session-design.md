# Answer a session's question from NaIA: design

Date: 2026-12-10. First of four pieces that make NaIA usable for complex work (the owner agreed
the order the same day: answer a session, review a plan before code, model by level, parts that
advance alone with an independent review). Seeing the sessions is issue #10, already in a pull
request of its own (#11).

## Intent

A session that must not decide alone stops, labels its issue `parked` and writes its question
there (`take-a-request`, step 6). Today the owner reads it on GitHub and answers on claude.ai.
He should read it in NaIA, in plain words, answer with one press or a sentence, and the session
should go on. He is not a programmer: the question reaches him as a decision card (`docs/plan.md`,
"Arquitectura recomendada", item 9), never as raw agent text he has to decode.

## Goals

- A parked task whose session asked in the agreed form shows, in "Needs you": the question, why
  it matters, the options with the recommended one marked, and a box for his own words.
- His answer is written on the issue, as a comment of his, and the session is told to read it.
- When the session cannot be told (his Claude login for cloud sessions expired, the session is
  gone, no answer came), NaIA says which, in one sentence, and what he can do. His answer is
  never lost: it is on the issue.
- A session can ask again; each question is answered once.

## Non-goals

- Writing to a session that did not ask (steering a working session, stopping it). Later, from
  the sessions screen.
- Starting a fresh session on a task whose session is gone. The claim protocol makes a second
  session yield (`docs/launch/README.md`), so it needs a change to the saved routine prompt. A
  separate issue, written with this piece and not approved by it.
- Reading a session's transcript or state from claude.ai: there is no official way.
- Codex sessions.

## Anti-goals

- NaIA must never create a cloud session while trying to write to one. `claude --cloud <arg>`
  creates a session when `<arg>` is not an id, so only a strictly validated id is ever passed.
- Agent-written text must never become markup, a link or an instruction in the visor.
- The owner's answer must never be posted twice, and nothing is sent again by NaIA on its own.

## Constraints

- Official ways only, with his subscription login: `claude -p "<message>" --cloud <session id>
  --output-format json` (`spike/phase-0/results.md`, check 5: works at once and after 3 h 40 min
  idle; 12 h, 48 h and ended sessions are untested). The permission expires on its own and then
  answers `{"ok": false, "error": "Session expired. Please run /login to sign in again."}` while
  `claude auth status` still says signed in: only the send itself can tell.
- The CLI's own pages (code.claude.com/docs/en/claude-code-on-the-web and `/cli-reference`, read
  2026-12-10): with a session id (`session_…` or `cse_…`) or a claude.ai/code address, `--cloud`
  with `-p` queues a message into that session; with anything else it creates a new session for
  the current repository. With `--output-format json` it prints `{ok, session_id, url}`, or
  `{ok: false, session_id, error}` "when the session is missing or archived" (the errors read
  "Session not found: <id>" and "cloud session <id> is archived and cannot accept new
  messages"); configuration errors go to stderr with no JSON.
- GitHub is the source of truth: whether a question was asked and whether it was answered are
  read from the issue's comments every time. NaIA's record only adds what GitHub cannot know:
  whether the session was told.
- `AGENTS.md`, "This project": `require_owner` on routes that change things; an action is
  recorded before and after and never retried in doubt; what the owner reads is one plain
  sentence in both languages; the look waits at the design gate.
- Another pull request (#11) changes the API. When it merges first: merge `main`, `make types`.

## Approaches

1. **Send his words straight to the session with the CLI, nothing on GitHub.** Shortest. But
   the answer lives only in a session NaIA cannot read: if the send fails or the session is gone
   the answer is lost, and nobody can later see what he decided. Rejected.
2. **Write his answer on the issue and wait for the session to notice.** An idle session does
   not poll GitHub: it would never go on. Rejected.
3. **Write his answer on the issue, then tell the session to read it (chosen).** The answer is
   durable and public where the task lives; the message to the session is one fixed line that
   carries no words of his, like a launch (`issue=<n> launch=<code>`); a failed send leaves a
   state NaIA can show and the owner can repair ("Tell the session again"). Costs two calls and
   a state between them.

The owner chose scope ("only answering when a session asks") and left the how to the builder;
approach 3 is the builder's call.

## The design

### How a session asks: the `ask-the-owner` skill

New skill `.agents/skills/ask-the-owner/SKILL.md`. `take-a-request` step 6 uses it instead of
describing the comment itself; `AGENTS.md` ("This project") says a session that parks an issue to
ask the owner something writes it with this skill. The saved routine prompt does not change.

The comment, written by the session (so its author is the owner's login, through the Claude
GitHub App):

```markdown
<!-- naia:question session=<value of $CLAUDE_CODE_REMOTE_SESSION_ID> -->
### Question
One or two plain sentences, in the language the owner wrote the request in.

### Why it matters
One sentence: what changes for him depending on the answer.

### Options
- The first option, a few words (recommended)
- The second option

### Details
Optional. What you understood, what stops you, anything longer.
```

The headings are fixed and in English (they are markers); the text under them is in his
language. Two to five options, at most one `(recommended)`. "Options" may be missing when the
question is open. The skill also says: label `parked` after the comment, then stop and wait.
A message then says the owner answered, and names his comment by its number. Before going on,
the session reads that comment through the REST API and takes it as his words only when its
`author_association` is `OWNER` and `performed_via_github_app` is null (a session's own comments
come through the Claude app, so no session can write his answer for him; `take-a-request`,
step 2, draws the same line). Then it removes `parked` and goes on. One question per comment; a
new question is a new comment, and a comment that was answered is never edited into another.

### Reading it: `github.py` and a new pure module `questions.py`

- The snapshot's query reads, for open issues, each of the last 15 comments' `databaseId`,
  `body`, `authorAssociation` and `createdAt` (today: `body` only), and the issue's last label
  removals (`timelineItems`, `UNLABELED_EVENT`: the label's name and when). `Issue` gains
  `comments: list[Comment]` and `unlabeled: list[Unlabeled]`; `claimed` is derived as before.
- A question belongs to the parking it was asked in: it counts only when no blocked label was
  removed after it. A session that goes on removes `parked`, which closes its question for good,
  however it was answered (in NaIA or on claude.ai). An issue parked again later without a new
  question (a "When to stop" note) shows the card it shows today.
- `questions.py`, pure functions: `latest_question(comments) -> Question | None`.
  - Only comments whose `authorAssociation` is `OWNER` count, for questions and for answers. On a
    public repository anyone can comment; nobody else can be `OWNER`. (GraphQL does not say
    whether a comment came through an app, so the owner's own hand-written comments and his
    sessions' comments are told apart by the markers alone.)
  - The question is the newest such comment whose body starts with `<!-- naia:question`.
    `session` is taken from the marker only when it matches `^(cse|session)_[A-Za-z0-9]{8,64}$`; else None.
  - Sections are split on lines that start with `### `. Limits, cut with "…": question 600
    characters, why 300, an option 120, five options, details 4000. Without a "Question" section
    the whole body after the marker is the question's text (cut at 2000) and there are no
    options: the card still shows it and still takes an answer.
  - It is answered when a later `OWNER` comment starts with `<!-- naia:answer question=<its
    databaseId> -->`. `answered_at` is that comment's time and `answer` its `databaseId`.
    GraphQL cannot tell that such a comment is really his and not a session's: that is checked
    where it matters, before a session is told (below) and by the session itself (the skill).
  - An option's label is one line, its spaces tidied. It is shown as text and, when chosen,
    quoted in his answer with every `@` made harmless (a zero-width space after it), so an
    agent's words can never notify someone from his account.
- `Question` (in the API): `id` (the comment's `databaseId`), `asked_at`, `text`, `why`,
  `options: [{label, recommended}]`, `details`, `can_tell` (a session id is known), and
  `answered_at`. The session id itself stays in the backend.

### The task's state: `board.py`, `overview.py`

- `Task.question: Question | None`, set for an issue with a blocked label.
- Blocked, question not answered: `needs_you`, reason `blocked` (as today).
- Blocked, question answered: `needs_you` with the new reason `unheard` ("you answered, and the
  session has not gone on"). The overview then looks at NaIA's record, as it does for launches:
  - GitHub can lag a moment behind a comment NaIA just wrote. A `reply` of that question that
    is `done` in the record counts as answered too, so the card never asks again for what he
    just answered.
  - When the latest `tell` of that question was delivered less than `TOLD_WINDOW` (30 minutes)
    ago, the task shows as `in_progress` instead, with `Task.told` (when, and outcome): it
    leaves "Needs you", and its card on the board says he answered and Claude goes on.
    Otherwise it stays `unheard` and `Task.told` says what happened to the last send, if any.
- When the session removes `parked`, the task is derived as before and the question is no longer
  shown.

### Answering: `reply.py`, `POST /api/reply`

Body: `repo`, `issue`, `question` (the id the visor showed), `option` (the label he chose, as
the visor showed it, or null), `text` (his words; may be empty when an option is chosen; same
limits and character rule as a request). `require_owner`.

1. Read the repository fresh. 409, one plain sentence, when the issue is not parked, its latest
   question is not the one shown (the session asked again), it is already answered, or `option`
   is not one of the question's options as they read now (a comment can be edited: what he
   chose must be what is quoted).
2. Record: `log.latest("reply", repo, issue)` with the same question id, not `failed`, started
   less than two minutes ago: 409 (pressed twice). Else `log.start("reply", repo, issue,
   code=<question id>)`. No `await` between the look and the line.
3. Post the comment with `gh api repos/{repo}/issues/{n}/comments -f body=…` (`-f`, never `-F`):

   ```markdown
   <!-- naia:answer question=<id> -->
   **<the chosen option's label>**

   <his words>
   ```

   A timeout is a doubt (`unknown`, 502, "NaIA cannot tell whether your answer was written; look
   at the board before sending it again"): the next read of GitHub settles it, since an answer
   that was written is found there. A refusal is `failed`, 502.
4. Tell the session (below), naming the comment GitHub just made. Whatever comes of it, the
   route answers 200 with `Replied`:
   `comment` (its link, built from the repository and the id GitHub returned) and `told`
   (`outcome` and, when not delivered, nothing else: the visor words each outcome).
5. `service.forget(repo)`.

### Telling the session: `tell.py`, `POST /api/tell`

`tell_session(project, issue, session_id, *, send, log, clock)`, used by the reply and by
"Tell the session again" (`POST /api/tell`: `repo`, `issue`; `require_owner`; it re-reads the
issue, and 409s unless its latest question is answered and still parked). That route first
reads the answer comment through the REST API (`repos/{repo}/issues/comments/{id}`) and refuses,
409, unless it is the owner's and was not made through an app: NaIA says "the owner answered"
only when he did.

- The session id: the question marker's; when it has none, the `session_id` of the latest `done`
  launch of that issue in NaIA's record. Both must match `^(cse|session)_[A-Za-z0-9]{8,64}$`. None:
  outcome `no_session`, nothing sent.
- Record first: kind `tell`, `number` the issue, `code` the question id. A `tell` of the same
  issue started less than a minute ago and not `failed`: 409 (pressed twice).
- The send, injected as `Sender = Callable[[str, str], Awaitable[SendAnswer]]` so tests never
  run the CLI. The real one runs, with `asyncio.create_subprocess_exec` (no shell), in an empty
  directory NaIA owns (`~/.naia/tell/`, so no project's settings or hooks load) and for at most
  60 seconds:

  `claude --safe-mode -p "<message>" --cloud <session id> --output-format json`

  The binary is `NAIA_CLAUDE_CLI` when set, else `claude` on the `PATH`, else
  `~/.local/bin/claude` (launchd gives the installed copy a short `PATH`, and "Update NaIA" does
  not rewrite it). The message is fixed text with one number in it:
  `The owner answered your question on issue #<n>, in comment <id>. Follow the ask-the-owner
  skill: check that the comment is his, then go on.` Two numbers and no words of anyone's.
- Outcomes, each recorded (`done`, `failed` or `unknown`, with `{"told": <outcome>}`; the
  CLI's own error text is kept cut to 200 characters, it holds no secret):

  | Outcome | When | What the owner reads |
  | --- | --- | --- |
  | `delivered` | exit 0 and `{"ok": true}` | "Sent. Claude goes on with the task." |
  | `login` | `ok` false and the error names an expired session, a login or signing in | His permission to talk to Claude's sessions ran out: run `claude auth login` in Terminal, then "Tell the session again" |
  | `gone` | `ok` false and the error says the session is archived or not found | The session has ended, so it cannot go on with the task |
  | `refused` | `ok` false, anything else | Claude did not deliver it. Open the session on claude.ai |
  | `unknown` | timeout, a crash, output that is not that JSON | NaIA cannot tell whether the session got it |
  | `no_cli` | the binary is not found | Claude Code is not installed where NaIA can find it |
  | `no_session` | no valid session id | NaIA does not know which session asked. Open the task on GitHub |

  `--safe-mode` together with `--cloud` is not verified yet: see "Not verified". If it turns
  out to break the send, drop it; the empty directory stays.
- A well-formed id that names no session answers "Session not found", by the CLI's pages; it
  does not create one. The empty directory is a second guard: it is no repository, so there is
  nothing to create a session for.

### The visor

- `DecisionCard`, reason `blocked` with a question: under the title, "Claude stopped and asks:",
  the question, why it matters; the options as a choice of one (radio buttons that look like the
  sketch's rows, "Recommended" on one); a text box "Or answer in your own words"; one button
  "Send answer" (enabled once an option is chosen or something is written); the details folded.
  Choosing is not sending: one press of "Send answer" sends, so a slip on an option does nothing.
  Everything the session wrote is rendered as text.
- After sending, the overview refreshes, as after every change. Delivered: the task leaves
  "Needs you" and stands on the board under "In progress", where its card says "You answered.
  Claude goes on with it." Not delivered: the card stays, now as `unheard`.
- Reason `unheard`: what happened to the last send (per the table), "Tell the session again",
  and "Open session" when the record has the session's page.
- Reason `blocked` without a question (a project that has not taken the skill yet, or a "When to
  stop" note): the card as it is today.
- New component files under `frontend/src/reply/`; data through `$api`; texts in `en.ts` and
  `es.ts`; pictures in `frontend/e2e/screens.spec.ts`: a question with options, an open
  question, and an `unheard` card with the expired-login sentence.

### Guides

- `docs/launch/README.md`: "When a session asks instead of starting" describes the new flow, the
  login that expires and how to renew it; step 4 adds `ask-the-owner` to the skills a project
  copies. A project without it keeps working as today.
- `AGENTS.md`, "This project": `reply.py`, `tell.py`, `questions.py` in "Where the code is"; the
  rule that a parked question is written with `ask-the-owner`; the lesson about never passing
  `claude --cloud` anything but a validated id.

## Not verified, to be said in the pull request

- The whole loop against a real session (question, answer, the session going on), and the
  answer for an id that names no session. Both use the owner's login and the first his quota:
  he is asked before they are run, on the sandbox repository. The pull request is not marked
  complete before the first has run, or says plainly that it has not.
- `--safe-mode` together with `--cloud`, and the answers for a session that ended or was
  archived: their words come from the CLI's pages, not from a run (phase 0, check 5, never ran
  those cases).
- A message to a session idle for more than 3 h 40 min.

## Left to the builder

Names inside modules, the exact wording of each sentence (plain, both languages), the layout
within the existing look, and how the tests are split.

## Changed after the independent review (2026-12-10)

- **An answer is to the words he read.** `Question.seal` is a digest of the question's comment;
  `POST /api/reply` carries it and answers 409 when the comment was edited since, whatever was
  chosen. The visor's control is keyed by the question and its seal, so a choice never carries
  over to another wording.
- **"You answered" is said only when he did.** A session could write an answer mark with his
  login. The overview reads an answer found on the issue once through REST (kept per comment)
  and, when it was made through an app, shows the question as still waiting; `reply.py` does
  the same before refusing "already answered", and "Tell the session again" names the answer
  NaIA wrote before any other on the issue.
- `Question.can_tell` was not built (the outcome `no_session` says it); `Task.session_url` was
  added for "Open session".
- Left as they are, and said in the pull request: only the last 15 comments of an issue are
  read; a `gh` failure that names no HTTP status is recorded as a clear "no"; a reply recorded
  as done is believed even if he later deletes the comment on GitHub.
