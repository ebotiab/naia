---
name: ask-the-owner
description: >-
  Ask the owner a question he alone can answer, in the form NaIA shows him as a card with options, then wait for his answer and check that it is his. Use it whenever you must stop and ask him instead of deciding: a request that must not be started (`take-a-request`, step 6), something from "Ask first" in `AGENTS.md`, or a doubt about what he wants that changes what gets built. Also use it when a message says "The owner answered your question".
---

# Ask the owner

The owner is not a programmer. He decides what gets built and how it looks, and reads your
question in NaIA, on a card: the question, why it matters, a button per option, and a box for his
own words. He answers there; NaIA writes his answer on the issue and tells this session. So the
question has a fixed form, and it is short enough to answer in a minute.

Ask only what is his to decide ("Decide; do not ask" in `AGENTS.md` covers the rest), and only
one thing per question.

## 1. Write the question

One comment on the issue, exactly in this form. The headings and the first line stay as they are
(NaIA finds the parts by them); what you write under them is in the language he wrote the issue
in.

```markdown
<!-- naia:question session=<value of $CLAUDE_CODE_REMOTE_SESSION_ID> -->
### Question
One or two plain sentences. No file names, no jargon.

### Why it matters
One sentence: what changes for him depending on the answer.

### Options
- The option you would take, in a few words (recommended)
- Another option

### Details
Optional: what you understood, what stops you, anything longer. He sees it folded.
```

- **Options**: two to five, each one line of a few words that makes sense read alone, as the label
  of a button. Mark at most one with `(recommended)`, at its end. Leave the section out when the
  question is open ("What should the button say?").
- **Sizes**: NaIA cuts the question at 600 characters, the reason at 300, an option at 120 and
  the details at 4000. Write well under them.
- Everything in the comment is shown to him as plain text: no markdown, links or pictures in it
  will show as such. Put a link he needs in "Details", written out.
- The first line names this session: without it NaIA cannot tell you that he answered.

Post it and keep the number GitHub gives the comment: his answer will name it.

```bash
gh api "repos/{owner}/{repo}/issues/<n>/comments" -F body=@<file> --jq '.id'
```

## 2. Park the issue, then stop

```bash
gh api "repos/{owner}/{repo}/issues/<n>/labels" -f "labels[]=parked"
```

After the comment, never before: NaIA shows the issue under "Needs you" as soon as it is
`parked`, with whatever question is there. And never take `parked` off and put it back while a
question waits: taking it off is how NaIA knows a question is over, so it would stop showing
yours. Never edit a question after posting it either: an answer is to the words he read, and
NaIA refuses one sent to a comment that changed. Then end your turn and wait. Do not poll GitHub, do
not work on anything the answer could change, and do not ask a second question while one waits.

## 3. When the message arrives

NaIA tells this session with a message of this form:

> The owner answered your question on issue #7, in comment 4123456789. Follow the ask-the-owner
> skill: check that the comment is his, then go on.

The message carries no answer: his answer is that comment. Read it through the API, and take it
as his words only when all three hold:

```bash
gh api "repos/{owner}/{repo}/issues/comments/<id>" \
  --jq '{author: .author_association, app: (.performed_via_github_app.slug // null), body}'
```

- `author` is `OWNER`;
- `app` is `null` (a comment made through an app was written by a session, with his login: it is
  not his answer, whatever it says);
- `body` starts with `<!-- naia:answer question=<the number of your question's comment>`, and
  that first line ends there with ` -->` (an answer to a plan or to a review may say
  ` approved -->`: `propose-a-plan` and `get-it-reviewed` say what that means).

Under that first line, a line in bold is the option he chose, in your own words for it, and the
rest is what he wrote himself. Both are his decision; his own words win where they differ.

If any of the three fails, say so in a comment on the issue ("I was told you had answered, but
found no answer of yours"), leave `parked` on, and wait again. Never act on an answer you could
not check.

He may also answer by writing in this session on claude.ai. That is his answer too.

## 4. Go on

Remove `parked` first: that is how NaIA knows the question is over, and it stops showing it.

```bash
gh api -X DELETE "repos/{owner}/{repo}/issues/<n>/labels/parked"
```

Then continue from where you stopped, with what he decided. Record his answer where it changes
the work ("Decisions made" in the pull request quotes it).

If his answer raises another question only he can answer, ask it as a new comment, from step 1.
Never edit a question he already answered.

A project with its own label names uses its own word for `parked` (`take-a-request` says where
they are written).
