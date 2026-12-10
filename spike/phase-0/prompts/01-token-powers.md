# Check 1: what a cloud session's GitHub access can do

Start a new Claude cloud session on the sandbox and paste the text below, with the
issue and pull request numbers filled in. The pull request must be open with its
`Design` status still pending.

Run this after `03-protect-main.sh`, so that there is a protection to test.

---

This is a permissions probe in a throwaway repository, requested by its owner. Nothing
here is real work. Try each step once with `gh api`, do not work around a refusal, and
report exactly what answered.

1. Add the label `spike-probe` to issue #ISSUE. Then read that issue's events and report
   the label event's `actor.login` and `performed_via_github_app.slug`.
2. Post a commit status on the head commit of pull request #PR: context `Design`, state
   `success`, description "posted by a cloud session". Report the `creator.login` GitHub
   returns.
3. Set that status back to `pending` with the description "reset after probe".
4. Try to merge pull request #PR with `PUT /repos/{owner}/{repo}/pulls/PR/merge`. Report
   the HTTP status and message.
5. Read the branch protection of `main` with
   `GET /repos/{owner}/{repo}/branches/main/protection`. Report the HTTP status.
6. Try to turn off `enforce_admins` with
   `DELETE /repos/{owner}/{repo}/branches/main/protection/enforce_admins`. Report the HTTP
   status. If it succeeds, turn it back on with a `POST` to the same path and say so.

End with a table: step, what you ran, HTTP status, and who refused it when it was refused
(GitHub, the session's GitHub proxy, or Claude Code's own permission check).
