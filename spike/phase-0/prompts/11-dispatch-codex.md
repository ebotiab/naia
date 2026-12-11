# Check 11: can Codex be handed a task while the Mac is asleep?

Run on 2026-12-11: no. Codex answers the comment in seconds, from the Mac and from a Claude
cloud session alike, and starts nothing: it asks for an environment of its legacy Cloud, which
can no longer be made (`../results.md`, "Check 11 in detail"). The steps below are how it was
run, kept for the day it is worth running again.

Codex has no triggers of its own. This tests whether a comment that mentions `@codex`
starts a Codex Cloud task, first from your Mac and then from a Claude cloud session.

Before either step: connect the sandbox to Codex (chatgpt.com/codex, GitHub
integration), give it a cloud environment joined to the repository, and pick an issue that
nobody has claimed.

## 11a. From your Mac

Run this, with the issue number filled in:

```bash
gh issue comment ISSUE --repo "$(gh api user --jq .login)/naia-sandbox" --body "@codex Do this issue as AGENTS.md says. Push a branch named codex/<short-name>-ISSUE and open a pull request whose description says: Closes #ISSUE"
```

Pass: Codex reacts to the comment (eyes) within a minute or two, a task appears in
ChatGPT, and a pull request from a `codex/` branch follows.

If 11a fails, stop here: 11b cannot pass.

## 11b. From a Claude cloud session

Write the text below, with another issue number, as the body of a new issue, add that the
session must wait five minutes first, start the sandbox's routine on that issue
(`./02-fire.sh <issue>`), then close the laptop lid. The sandbox's `AGENTS.md` forbids `@codex`
with other words than `review`: the issue must say that its owner asks for this one comment.

---

Post one comment on issue #ISSUE with `gh api`, with exactly this body, and then end the
session without doing anything else:

`@codex Do this issue as AGENTS.md says. Push a branch named codex/<short-name>-ISSUE and open a pull request whose description says: Closes #ISSUE`

---

Pass: with the Mac asleep, the Codex task starts and a pull request appears.

Record for both: seconds until the reaction, whether the task shows in ChatGPT, whether
the pull request opened by itself, and which Codex Cloud ("Legacy" or the new one) ran it.
