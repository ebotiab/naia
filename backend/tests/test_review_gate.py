"""The review gate's rules: what status a pull request's last commit gets.

The rules are one `jq` program inside the workflow (docs/review-gate/review-gate.yml). These
tests run that very program on written cases, so the file a project copies is the file tested.
"""

import json
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / "docs" / "review-gate" / "review-gate.yml"
#: Where this repository runs its own copies of the gate's two workflows.
INSTALLED = ROOT / ".github" / "workflows"

HEAD = "a" * 40
OTHER = "b" * 40
REVIEWER = "chatgpt-codex-connector"
#: The apps a pull request is opened through, as GitHub names them: a Codex cloud task's, and a
#: Claude cloud session's. The owner's own `gh` opens one through none.
CODEX, CLAUDE = REVIEWER, "claude"

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")


def rules() -> str:
    """The program, as the workflow holds it between its two marks."""
    text = WORKFLOW.read_text()
    inside = text.split("# rules:start\n", 1)[1].split("# rules:end", 1)[0]
    return textwrap.dedent(inside)


def decide(
    comments: list[dict[str, Any]] | None = None,
    /,
    *,
    base: str = "main",
    commits: list[dict[str, Any]] | None = None,
    author: str = "ebotiab",
    branch: str = "claude/thing-7",
    retargeted_at: str | None = None,
    app: str | None = CLAUDE,
    failed_before: bool = False,
) -> dict[str, str]:
    case = {
        "default": "main",
        "pull": {
            "state": "open",
            "base": base,
            "head": HEAD,
            "author": author,
            "branch": branch,
            "retargeted_at": retargeted_at,
            "app": app,
            "failed_before": failed_before,
        },
        "commits": commits if commits is not None else [{"login": "ebotiab", "verified": False}],
        "comments": comments or [],
    }
    done = subprocess.run(  # noqa: S603
        [shutil.which("jq") or "jq", "-c", rules()],
        input=json.dumps(case),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


def state(
    commit: str = HEAD,
    *,
    findings: bool = False,
    status: str = "completed",
    security: bool | None = None,
    security_status: str | None = None,
    security_commit: str | None = None,
) -> str:
    return json.dumps(
        {
            "code_review": {
                "commit_sha": commit,
                "has_any_findings": findings,
                "has_unresolved_findings": findings,
                "status": status,
            },
            "security_review": {
                "commit_sha": security_commit,
                "has_any_findings": security,
                "has_unresolved_findings": None,
                "status": security_status,
            },
        },
        separators=(",", ":"),
    )


def verdict(line: str | None = None, **changed: Any) -> dict[str, Any]:
    """The reviewer's summary comment, as GitHub's two APIs describe it together."""
    body = (
        "<!-- codex-pull-request-review-summary -->\n"
        f"<!-- codex-review-state:v1 {line if line is not None else state()} -->\n\n"
        "<details>\n<summary><strong>Codex Review Summary</strong>: ✅ Completed</summary>\n"
    )
    comment = {
        "login": f"{REVIEWER}[bot]",
        "type": "Bot",
        "association": "NONE",
        "app": REVIEWER,
        "created_at": "2026-12-10T15:59:46Z",
        "updated_at": "2026-12-10T16:01:02Z",
        "editors": [REVIEWER, REVIEWER],
        "body": body,
    }
    return comment | changed


def passed(head: str = HEAD, **changed: Any) -> dict[str, Any]:
    """The owner's pass, as NaIA writes it on the pull request."""
    comment = {
        "login": "ebotiab",
        "type": "User",
        "association": "OWNER",
        "app": None,
        "created_at": "2026-12-10T17:00:00Z",
        "updated_at": "2026-12-10T17:00:00Z",
        "editors": [],
        "body": f"<!-- naia:pass head={head} -->\nPassed by the owner in NaIA.",
    }
    return comment | changed


def read_by_claude(result: str = "clean", head: str = HEAD, **changed: Any) -> dict[str, Any]:
    """The verdict of the reviewer of what Codex writes: a Claude session's comment.

    A cloud session writes with the owner's login, through Claude's app (`review-a-change`).
    """
    comment = {
        "login": "ebotiab",
        "type": "User",
        "association": "OWNER",
        "app": CLAUDE,
        "created_at": "2026-12-10T16:10:00Z",
        "updated_at": "2026-12-10T16:10:00Z",
        "editors": [],
        "body": f"<!-- naia:verdict head={head} {result} -->\n### Verdict\nRead by Claude.",
    }
    return comment | changed


def test_a_pull_request_nobody_reviewed_waits() -> None:
    assert decide() == {"state": "pending", "description": "Waiting for the reviewer"}


def test_a_clean_verdict_on_the_head_commit_passes() -> None:
    assert decide([verdict()]) == {
        "state": "success",
        "description": "The reviewer found nothing",
    }


def test_a_verdict_with_findings_fails() -> None:
    assert decide([verdict(state(findings=True))]) == {
        "state": "failure",
        "description": "The reviewer found problems",
    }


def test_findings_resolved_by_hand_are_still_findings() -> None:
    line = json.loads(state(findings=True))
    line["code_review"]["has_unresolved_findings"] = False
    assert decide([verdict(json.dumps(line))])["state"] == "failure"


def test_security_findings_fail_too() -> None:
    assert decide([verdict(state(security=True))])["state"] == "failure"


@pytest.mark.parametrize(
    "line",
    [
        state(OTHER),
        state(status="in_progress"),
        "{not json",
        '"a string"',
        '{"code_review":"completed"}',
        state().replace('"has_any_findings":false', '"has_any_findings":"false"', 1),
    ],
    ids=[
        "another commit",
        "still running",
        "not json",
        "not an object",
        "no fields",
        "not a boolean",
    ],
)
def test_a_verdict_that_does_not_speak_of_this_commit_decides_nothing(line: str) -> None:
    assert decide([verdict(line)])["state"] == "pending"


def test_the_newest_verdict_counts() -> None:
    older, newer = verdict(state(findings=True)), verdict()
    assert decide([older, newer])["state"] == "success"
    assert decide([newer, older])["state"] == "failure"


@pytest.mark.parametrize(
    "changed",
    [
        {"editors": [REVIEWER, "ebotiab"]},
        {"editors": None},
        {"type": "User"},
        {"app": "claude"},
        {"app": None},
        {"login": "ebotiab"},
    ],
    ids=["edited by another", "edits unknown", "a user", "another app", "no app", "another login"],
)
def test_only_the_reviewers_own_untouched_comment_is_a_verdict(changed: dict[str, Any]) -> None:
    assert decide([verdict(**changed)])["state"] == "pending"


def test_the_marks_must_open_the_comment() -> None:
    quoted = verdict()
    quoted["body"] = "Here is what you asked for:\n" + quoted["body"]
    assert decide([quoted])["state"] == "pending"


def test_a_pull_request_into_another_branch_never_passes() -> None:
    assert decide([verdict(), passed()], base="claude/other") == {
        "state": "pending",
        "description": "It does not go into main",
    }


DEPENDABOT: dict[str, Any] = {
    "author": "dependabot[bot]",
    "branch": "dependabot/npm_and_yarn/frontend/vite-8",
}
BOT_COMMIT = {"login": "dependabot[bot]", "verified": True}


def test_a_dependency_update_is_not_reviewed() -> None:
    assert decide(commits=[BOT_COMMIT, BOT_COMMIT], **DEPENDABOT) == {
        "state": "success",
        "description": "A dependency update: not reviewed",
    }


@pytest.mark.parametrize(
    "opened",
    [{"author": "ebotiab"}, {"branch": "claude/dependabot/thing"}],
    ids=["opened by someone else", "from another branch"],
)
def test_dependabots_commits_in_someone_elses_pull_request_are_reviewed(
    opened: dict[str, Any],
) -> None:
    assert decide(commits=[BOT_COMMIT], **(DEPENDABOT | opened))["state"] == "pending"


def test_a_security_review_still_running_is_waited_for() -> None:
    running = state(security_status="in_progress", security_commit=HEAD)
    assert decide([verdict(running)])["state"] == "pending"
    # One that finished, on this commit, with nothing found, does not hold the change.
    done = state(security=False, security_status="completed", security_commit=HEAD)
    assert decide([verdict(done)])["state"] == "success"
    # One that finished on an earlier commit says nothing about this one.
    stale = state(security=False, security_status="completed", security_commit=OTHER)
    assert decide([verdict(stale)])["state"] == "pending"


MOVED = "2026-12-10T16:30:00Z"


def test_a_verdict_given_before_the_pull_request_was_moved_to_main_decides_nothing() -> None:
    # It was about the difference against another branch: what that branch held was not read.
    assert decide([verdict()], retargeted_at=MOVED) == {
        "state": "pending",
        "description": "Moved to main after its review: only the owner can pass it",
    }
    assert decide([passed()], retargeted_at="2026-12-10T17:30:00Z")["state"] == "pending"


def test_a_review_asked_for_after_the_move_counts() -> None:
    later = verdict(created_at="2026-12-10T16:40:00Z", updated_at="2026-12-10T16:42:00Z")
    assert decide([later], retargeted_at=MOVED)["state"] == "success"
    assert decide([passed()], retargeted_at=MOVED)["state"] == "success"


@pytest.mark.parametrize(
    "commits",
    [
        [{"login": "dependabot[bot]", "verified": True}, {"login": "ebotiab", "verified": True}],
        [{"login": "dependabot[bot]", "verified": False}],
        [{"login": None, "verified": True}],
        [],
    ],
    ids=["a commit of someone else", "not verified", "no author", "no commits"],
)
def test_a_dependency_update_someone_else_touched_is_reviewed(
    commits: list[dict[str, Any]],
) -> None:
    assert decide(commits=commits, **DEPENDABOT)["state"] == "pending"


def test_the_owners_pass_on_this_commit_passes_it() -> None:
    assert decide([verdict(state(findings=True)), passed()]) == {
        "state": "success",
        "description": "Passed by the owner in NaIA",
    }


@pytest.mark.parametrize(
    "changed",
    [
        {"body": f"<!-- naia:pass head={OTHER} -->\nPassed by the owner in NaIA."},
        {"body": f"Fine.\n<!-- naia:pass head={HEAD} -->"},
        {"app": "claude"},
        {"updated_at": "2026-12-10T17:05:00Z"},
        {"editors": ["ebotiab"]},
        {"editors": None},
        {"association": "COLLABORATOR"},
        {"association": "NONE"},
    ],
    ids=[
        "another commit",
        "not the first line",
        "through an app",
        "edited",
        "edited, by GitHub's list",
        "edits unknown",
        "a collaborator",
        "a stranger",
    ],
)
def test_only_the_owners_own_unedited_pass_counts(changed: dict[str, Any]) -> None:
    assert decide([passed(**changed)])["state"] == "pending"


# What Codex writes, Claude reads: the reviewer is never the writer.

WAITING_FOR_CLAUDE = {"state": "pending", "description": "Written by Codex: waiting for Claude"}


def test_the_app_a_codex_task_opens_a_pull_request_through_is_the_one_the_rules_name() -> None:
    # What GitHub answered for a pull request a Codex cloud task opened (2026-12-11).
    seen = json.loads(
        (ROOT / "backend/tests/fixtures/codex/github-pull-request-as-issue.json").read_text()
    )
    assert seen["performed_via_github_app"]["slug"] == CODEX
    assert f'$app == "{CODEX}"' in rules()


def test_what_codex_wrote_is_not_passed_by_codex() -> None:
    assert decide([verdict()], app=CODEX, branch="codex/thing-7") == WAITING_FOR_CLAUDE
    # Nor failed by it: its findings are not what the writer waits for.
    assert decide([verdict(state(findings=True))], app=CODEX) == WAITING_FOR_CLAUDE


def test_the_branchs_name_does_not_say_who_wrote() -> None:
    # Whoever writes chooses it.
    assert decide([verdict()], app=CODEX, branch="claude/thing-7") == WAITING_FOR_CLAUDE
    assert decide([verdict()], app=CLAUDE, branch="codex/thing-7")["state"] == "success"


def test_what_codex_wrote_passes_when_claude_found_nothing() -> None:
    assert decide([verdict(), read_by_claude()], app=CODEX) == {
        "state": "success",
        "description": "Written by Codex: Claude found nothing",
    }


def test_what_codex_wrote_fails_when_claude_found_something() -> None:
    assert decide([verdict(), read_by_claude("findings")], app=CODEX) == {
        "state": "failure",
        "description": "Written by Codex: Claude found problems",
    }


def test_claudes_verdict_on_an_earlier_commit_decides_nothing() -> None:
    assert decide([read_by_claude(head=OTHER)], app=CODEX) == WAITING_FOR_CLAUDE
    assert decide([read_by_claude("findings", head=OTHER)], app=CODEX) == WAITING_FOR_CLAUDE


def test_one_verdict_with_findings_for_this_commit_is_enough_to_fail() -> None:
    # Two sessions can read the same commit. A finding is fixed with a commit, not outvoted.
    clean, found = read_by_claude(), read_by_claude("findings")
    assert decide([clean, found], app=CODEX)["state"] == "failure"
    assert decide([found, clean], app=CODEX)["state"] == "failure"


# Dependabot, like the owner's own `gh`, opens a pull request through no app.
@pytest.mark.parametrize("app", [CLAUDE, None], ids=["claude", "no app"])
def test_claude_cannot_pass_what_codex_did_not_write(app: str | None) -> None:
    # A Claude session's own pull request most of all: it would be reviewing itself.
    assert decide([read_by_claude()], app=app) == {
        "state": "pending",
        "description": "Waiting for the reviewer",
    }
    assert decide([read_by_claude("findings")], app=app)["state"] == "pending"


# Dependabot, like the owner's own `gh`, opens a pull request through no app.
@pytest.mark.parametrize("app", [CLAUDE, None], ids=["claude", "no app"])
def test_what_codex_did_not_write_is_still_read_by_codex(app: str | None) -> None:
    assert decide([verdict()], app=app)["state"] == "success"
    assert decide([verdict(state(findings=True))], app=app)["state"] == "failure"


def test_the_owner_can_pass_what_codex_wrote() -> None:
    assert decide([read_by_claude("findings"), passed()], app=CODEX) == {
        "state": "success",
        "description": "Passed by the owner in NaIA",
    }


@pytest.mark.parametrize(
    "changed",
    [
        {"app": CODEX},
        {"app": None},
        {"app": "github-actions"},
        {"type": "Bot"},
        {"association": "COLLABORATOR"},
        {"association": "NONE"},
        {"updated_at": "2026-12-10T16:12:00Z"},
        {"editors": ["ebotiab"]},
        {"editors": None},
        {"body": f"Here it is:\n<!-- naia:verdict head={HEAD} clean -->"},
        {"body": f"<!-- naia:verdict head={HEAD} clean and more -->"},
        {"body": f"<!-- naia:verdict head={HEAD} -->"},
        {"body": f"<!-- naia:verdict head={HEAD[:12]} clean -->"},
        {"body": f"<!-- naia:pass head={HEAD} -->"},
    ],
    ids=[
        "through the writer's app",
        "through no app",
        "through another app",
        "a bot",
        "a collaborator",
        "a stranger",
        "edited",
        "edited, by GitHub's list",
        "edits unknown",
        "not the first line",
        "more words",
        "no result",
        "a short commit",
        "a pass through an app",
    ],
)
def test_only_an_untouched_verdict_through_claudes_app_counts(changed: dict[str, Any]) -> None:
    assert decide([read_by_claude(**changed)], app=CODEX) == WAITING_FOR_CLAUDE


FOUND_BY_CLAUDE = {"state": "failure", "description": "Written by Codex: Claude found problems"}


def test_a_commit_claude_failed_stays_failed_when_the_verdict_is_edited_or_deleted() -> None:
    # The writer comments with the owner's login too, so it can edit or delete the verdict. The
    # gate's own earlier failure of this commit cannot be taken back, and it remembers.
    edited = read_by_claude("findings", updated_at="2026-12-10T16:12:00Z", editors=["ebotiab"])
    assert decide([edited], app=CODEX, failed_before=True) == FOUND_BY_CLAUDE
    assert decide([], app=CODEX, failed_before=True) == FOUND_BY_CLAUDE


def test_a_second_reading_of_a_commit_claude_failed_does_not_pass_it() -> None:
    # Else deleting a verdict and waiting for the next reviewer would be a way through.
    assert decide([read_by_claude()], app=CODEX, failed_before=True) == FOUND_BY_CLAUDE
    edited = read_by_claude("findings", updated_at="2026-12-10T16:12:00Z", editors=["ebotiab"])
    assert decide([edited, read_by_claude()], app=CODEX, failed_before=True) == FOUND_BY_CLAUDE


def test_a_verdict_edited_before_the_gate_ever_failed_the_commit_leaves_it_waiting() -> None:
    # The seconds between a verdict and the gate's run: nothing passes, and nothing is known.
    edited = read_by_claude("findings", updated_at="2026-12-10T16:12:00Z", editors=["ebotiab"])
    assert decide([edited], app=CODEX) == WAITING_FOR_CLAUDE


def test_the_owner_can_pass_a_commit_claude_failed() -> None:
    assert decide([passed()], app=CODEX, failed_before=True)["state"] == "success"


def test_codex_can_read_again_a_commit_it_failed_in_what_it_did_not_write() -> None:
    # As before: asking Codex again about the same commit brings its verdict again.
    assert decide([verdict()], app=CLAUDE, failed_before=True)["state"] == "success"


def test_the_workflow_asks_github_what_it_said_of_this_commit_before() -> None:
    steps = WORKFLOW.read_text()
    assert 'gh api "repos/$REPO/commits/$head/statuses" --paginate' in steps
    assert '.creator.login == "github-actions[bot]"' in steps
    assert 'failed_before: ($failed != "")' in steps


def test_claudes_verdict_from_before_the_pull_request_was_moved_to_main_decides_nothing() -> None:
    # It read the difference against another branch. A later one read this one.
    assert decide([read_by_claude()], app=CODEX, retargeted_at=MOVED) == WAITING_FOR_CLAUDE
    later = read_by_claude(created_at="2026-12-10T16:40:00Z", updated_at="2026-12-10T16:40:00Z")
    assert decide([read_by_claude(), later], app=CODEX, retargeted_at=MOVED)["state"] == "success"


def test_what_codex_wrote_into_another_branch_never_passes() -> None:
    assert decide([read_by_claude()], app=CODEX, base="codex/other")["state"] == "pending"


def test_a_pull_request_opened_through_an_app_nobody_reviews_for_waits_for_the_owner() -> None:
    # Neither agent's verdict is known to be another's there.
    waiting = {
        "state": "pending",
        "description": "Opened through github-actions: only the owner can pass it",
    }
    assert decide([verdict(), read_by_claude()], app="github-actions") == waiting
    assert decide([verdict(), passed()], app="github-actions")["state"] == "success"


def test_the_workflow_asks_github_who_opened_the_pull_request() -> None:
    # The pull request read as an issue is the one answer that names the app.
    steps = WORKFLOW.read_text()
    assert 'gh api "repos/$REPO/issues/$PR" --jq \'.performed_via_github_app.slug // ""\'' in steps
    assert 'app: (if $opened == "" then null else $opened end)' in steps


@pytest.mark.parametrize("name", ["review-gate.yml", "review-nudge.yml"])
def test_this_repository_runs_the_workflows_as_they_are_documented(name: str) -> None:
    # NaIA has the gate itself: what runs here is, byte for byte, the file a project copies.
    assert (INSTALLED / name).read_bytes() == (WORKFLOW.parent / name).read_bytes()


def test_the_gate_wakes_with_this_repositorys_own_checks() -> None:
    # `workflows: [CI, …]` in the gate names a workflow by its name. Here that is ci.yml, which
    # must run on every pull request: one filtered by branch or path would leave some pull
    # requests with no `Review` at all, waiting for ever.
    ci = (INSTALLED / "ci.yml").read_text()
    assert "\nname: CI\n" in ci
    assert "\non:\n  pull_request:\n  push:\n" in ci


def test_the_workflow_starts_on_what_a_public_repository_allows() -> None:
    # GitHub refuses `pull_request_target` on a public repository by default: the run never
    # starts (seen on the sandbox, 2026-12-10). The project's checks starting and ending say
    # the same thing, and a comment says the rest.
    triggers = WORKFLOW.read_text().split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert "  workflow_run:" in triggers
    assert "  issue_comment:" in triggers
    assert "pull_request_target:" not in triggers


def test_the_gate_runs_after_the_workflow_that_tells_of_a_move() -> None:
    nudge = (WORKFLOW.parent / "review-nudge.yml").read_text()
    assert "\nname: Review nudge\n" in nudge
    assert "    types: [edited]" in nudge
    # It can do nothing: whatever a pull request makes of it, it grants nothing.
    assert "\npermissions: {}\n" in nudge
    assert "    workflows: [CI, Review nudge]" in WORKFLOW.read_text()
