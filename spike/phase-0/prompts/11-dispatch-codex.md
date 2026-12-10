# Check 11: can Codex be handed a task while the Mac is asleep?

Codex has no triggers of its own. This tests whether a comment that mentions `@codex`
starts a Codex Cloud task, first from your Mac and then from a Claude cloud session.

Before either step: connect the sandbox to Codex (chatgpt.com/codex, GitHub
integration) and pick an `approved` issue that nobody has claimed.

## 11a. From your Mac

Run this, with the issue number filled in:

```bash
gh issue comment ISSUE --repo "$(gh api user --jq .login)/naia-sandbox" --body "@codex Do this issue as AGENTS.md says. Push a branch named codex/<short-name>-ISSUE and open a pull request whose description says: Closes #ISSUE"
```

Pass: Codex reacts to the comment (eyes) within a minute or two, a task appears in
ChatGPT, and a pull request from a `codex/` branch follows.

If 11a fails, stop here: 11b cannot pass.

## 11b. From a Claude cloud session

Start a Claude cloud session on the sandbox, paste the text below with another issue
number, then close the laptop lid.

---

Post one comment on issue #ISSUE with `gh api`, with exactly this body, and then end the
session without doing anything else:

`@codex Do this issue as AGENTS.md says. Push a branch named codex/<short-name>-ISSUE and open a pull request whose description says: Closes #ISSUE`

---

Pass: with the Mac asleep, the Codex task starts and a pull request appears.

Record for both: seconds until the reaction, whether the task shows in ChatGPT, whether
the pull request opened by itself, and which Codex Cloud ("Legacy" or the new one) ran it.
