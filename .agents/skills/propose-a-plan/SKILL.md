---
name: propose-a-plan
description: >-
  Show the owner what you intend to build, in the form NaIA shows him as a card he approves or changes, and write no code until he approves. Use it before any code and before splitting work into parts whenever the issue carries the label `plan-first` (he asked to see the plan), or the work or any part of it is `demanding`. Also use it when the owner asked for changes to a plan you proposed.
---

# Propose a plan

The owner decides what gets built and how it looks, and is not a programmer. For work that is
expensive to get wrong, or when he asked, he sees your plan in NaIA before you write any code:
what will exist when you are done, the steps, what he will see, what you decided for him, and
the risks. He approves it or says what to change, from that card.

A plan is not a question. If you cannot write it without knowing something only he can decide,
ask that first with `ask-the-owner`; if the work needs something from "Ask first" in `AGENTS.md`,
that is a question too. Propose a plan when you know what you would build.

## 1. When a plan comes first

- The issue carries `plan-first`: NaIA put it there because he ticked "Show me the plan before
  any code".
- The work, or any part you would split it into, is `demanding` (`AGENTS.md`, "Issues").

One exception: a `demanding` part of a request whose plan he already approved. Such an issue says
`Plan approved: <address of his answer>` in its "Why". Read that comment as `ask-the-owner`,
step 3, says (its author is `OWNER`, it was not made through an app, and its first line after the
`naia:answer` mark is `**Approved**`). If it holds, do the part without another plan. If it does
not, plan.

## 2. Write the plan

Read the code first, enough to know what you would change and where. Then one comment on the
issue, exactly in this form. The first line and the headings stay as they are; what you write
under them is in the language he wrote the issue in, in plain words: no file names, no jargon
outside "Details".

```markdown
<!-- naia:plan session=<value of $CLAUDE_CODE_REMOTE_SESSION_ID> -->
### Plan
One or two sentences: what will exist when this is done.

### Steps
- The first thing you will do, as he would describe it
- The next

### What you will see
What changes on screen, in a sentence or two. "Nothing on screen" when nothing does.

### Decisions
- A choice you made for him, and what the other way would have been

### Risks
Optional: what could go wrong, what will stay untested.

### Details
Optional, and folded on his card: files, the parts and their levels, anything technical.
```

- **Steps**: up to twelve, each one line. They are what he will hold you to, not a list of
  files. A wide request's steps are its parts, in order.
- **Decisions**: up to eight, each one line. Only what he might have chosen differently: it is
  where he corrects you cheaply. What `AGENTS.md` leaves to you and he would not care about
  stays out.
- **Sizes**: NaIA cuts the plan at 600 characters, a step or a decision at 200, what he will see
  at 400, the risks at 600 and the details at 4000.
- Everything is shown to him as plain text: markdown, links and pictures do not show as such.

Post it, park the issue and wait exactly as `ask-the-owner` says (its steps 1 and 2 have the
commands): the comment first, then `parked`, then end your turn. Write no code, create no parts
and open no pull request while it waits.

## 3. His answer

NaIA tells this session when he has answered, naming the comment. Check that it is his as
`ask-the-owner`, step 3, says. Then read its first line after the `naia:answer` mark:

| It is | He | Then |
| --- | --- | --- |
| Exactly `**Approved**` | approved the plan; any text under it is a remark to keep in mind | Remove `parked` and build what the plan says |
| Anything else | wants changes: the text is what to change | Remove `parked`, write a new plan as a new comment (step 2) and park again |

Only that line, written by NaIA, is an approval. The same words further down, or in a comment
that fails the check, approve nothing. Never edit a plan you posted: a changed plan is a new
comment, so that his answer is to the words he read.

## 4. Build what was approved

- Do what the plan says. If the work turns out different in a way he would care about (another
  screen, a decision the plan did not list, a risk it did not name), stop and propose the changed
  plan: his approval was for what he read.
- When you split the work into parts (`take-a-request`, step 5), write
  `Plan approved: <the address of his answer>` in the "Why" of every part, so that the session
  that takes it does not ask him again.
- In the pull request, "Decisions made" starts with the plan he approved (its address) and
  anything he changed in it.
