# Review a plan before any code: design

Date: 2026-12-10. Second of four pieces that make NaIA usable for complex work. It stands on the
first (`2026-12-10-reply-to-a-session-design.md`, pull request #14): a plan is a longer question,
asked and answered the same way.

## Intent

`AGENTS.md` asks that the plan of a `demanding` task be reviewed by the owner before any code.
Nothing in NaIA does that: a session either starts or refuses. The owner, who is not a
programmer, should see what a session intends to build, in plain words, and approve it or say
what to change with one press or a sentence; the session then goes on with that.

## Scope, as the owner chose it

A session shows its plan first (a) whenever the work, or any part of it, is `demanding`, and
(b) whenever he asked for it: a box "Show me the plan first" in "Ask for a change".

## Goals

- A parked task whose session proposed a plan shows it in "Needs you": what will exist when it is
  done, the steps, what he will see on screen, what the session decided for him, and the risks.
- He approves it, or says what to change, from the card. Approving and changing are different
  presses; neither happens by accident.
- After his changes the session writes a new plan, and he sees that one. No code before an
  approval.
- A part of a wide request that was planned and approved is not planned again by the session
  that takes it later.

## Non-goals

- Diagrams or pictures in a plan. A session's text is shown as text (the first piece's rule);
  drawing what a session describes safely is its own piece of work.
- Choosing the model that plans (the third piece).
- A plan for work he did not mark and that is not `demanding`.

## Approaches

1. **A separate "plans" mechanism** (its own routes, record kinds and screen). More code and a
   second way of doing what answering a question already does. Rejected.
2. **A plan is a kind of question (chosen).** The same comment-and-answer loop, with a second
   form (`<!-- naia:plan … -->`) that NaIA shows differently, and two fixed answers that NaIA
   itself words: approve, or change. Everything the first piece guarantees carries over: only the
   owner's comments count, the answer is to the words he read (the seal), it is written once,
   the session checks the answer is his.

## The design

### How a session proposes a plan

New skill `.agents/skills/propose-a-plan/SKILL.md`; the waiting, the check that the answer is
his and going on are `ask-the-owner`'s steps 2 to 4, which it points to.

```markdown
<!-- naia:plan session=<value of $CLAUDE_CODE_REMOTE_SESSION_ID> -->
### Plan
One or two plain sentences: what will exist when this is done.

### Steps
- The first thing you will do, in plain words
- The next

### What you will see
What changes on screen, in a sentence or two. "Nothing on screen" when nothing does.

### Decisions
- A choice you made for him, and what the other way would have been

### Risks
Optional: what could go wrong, what stays untested.

### Details
Optional: files, parts and their levels, anything technical. He sees it folded.
```

His answer's first line after the mark is `**Approved**` when he approved (his words, if any,
follow it), or his words alone when he wants changes. On changes the session writes a new plan
comment and parks again; it never edits a plan.

When to use it, written in `take-a-request` (step 3 gets a fourth row, "Plan first") and in
`AGENTS.md`, "This project":

- the issue carries the label `plan-first` (NaIA puts it there when he ticked the box), or
- the work, or any part it would be split into, is `demanding`.

Then the session writes the plan before any code and before splitting into parts. Once it is
approved, each part it creates says `Plan approved: <address of his answer>` in its "Why"; the
session that later takes a `demanding` part reads that comment through REST, as
`ask-the-owner` step 3 does, and plans again only when it is not his.

"Not to be started" (step 6) stays for what a plan cannot settle: something from "Ask first", or
a request whose purpose is in doubt.

### NaIA's side

- `projects.py`: `Labels.plan: str = "plan-first"`.
- `ask.py`, `POST /api/ask`: `plan: bool = False`; when true the issue also gets that label
  (made when missing, like `request`).
- `questions.py`: a comment that starts with `<!-- naia:plan` is a question of `kind` `plan`
  (`Question.kind: "question" | "plan"`), with `text` (the "Plan" section), `steps`, `shows`,
  `decisions`, `risks`, `details`. Limits: plan 600 characters, a step or a decision 200, twelve
  steps, eight decisions, what you will see 400, risks 600. No options: NaIA's own two answers.
- `reply.py`, `POST /api/reply`: `approve: bool = False`. For a plan: `option` must be null, and
  the answer is `approve`, his words, or both; for a question `approve` is refused. The comment
  is the answer mark, then `**Approved**` when approved, then his words.
- The visor: the card says "Claude proposes a plan", then the plan as a short text, the steps as
  a numbered list, "What you will see", "Decided for you", "Risks"; two choices worded by NaIA,
  "Approve the plan" and "Change something" (which asks for his words); one "Send answer".
  "Ask for a change" gets the box "Show me the plan before any code". Pictures in
  `screens.spec.ts`: a plan on its card, and the box.
- Guides: `docs/launch/README.md` (the flow, the `plan-first` label, the skill among those a
  project copies).

## Verified, and not

A real session proposed a plan, was asked for a change, proposed again and built only after the
approval (2026-12-10; `docs/launch/README.md` has the times). Not tried: a plan for work split
into parts, and a part that carries `Plan approved:`.

## Changed after the independent review (2026-12-10)

- **The approval moved into the answer's mark** (`<!-- naia:answer question=N approved -->`).
  As first designed, a line `**Approved**` under the mark approved; his own words, or an
  option a session had named "Approved" on a question, produced the same comment. The first
  line is NaIA's alone, so the word there cannot be forged; `**Approved**` stays under it for
  a person reading GitHub, and decides nothing.
- **A plan's session is told with its own message**, which names `propose-a-plan`, step 3, and
  "build only if he approved": the question's message sent it to a skill whose last step is
  "go on".
- **What does not show is said.** `Question.cut` is true when anything the session wrote was
  cut, was beyond the count, stood before the first heading, under a heading the form lacks, or
  was a line of a list that is no item; the card then asks him to read it whole on GitHub.
  Lists are read with `-`, `*`, `+`, `1.` or `1)`.
- "Show me the plan first" is kept with his words when the dialog closes, and when GitHub makes
  the issue without the `plan-first` label no session is started.
- Not built: a seal of the plan in the approval, so that a plan edited after his approval could
  be told from the one he read. The skill forbids editing a plan; nothing checks it.
