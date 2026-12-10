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
COPY = ROOT / ".github" / "workflows" / "review-gate.yml"

HEAD = "a" * 40
OTHER = "b" * 40
REVIEWER = "chatgpt-codex-connector"

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")


def rules() -> str:
    """The program, as the workflow holds it between its two marks."""
    text = WORKFLOW.read_text()
    inside = text.split("# rules:start\n", 1)[1].split("# rules:end", 1)[0]
    return textwrap.dedent(inside)


def decide(
    comments: list[dict[str, Any]] | None = None,
    *,
    base: str = "main",
    commits: list[dict[str, Any]] | None = None,
) -> dict[str, str]:
    case = {
        "default": "main",
        "pull": {"state": "open", "base": base, "head": HEAD},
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
                "commit_sha": None,
                "has_any_findings": security,
                "has_unresolved_findings": None,
                "status": None,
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


def test_a_dependency_update_is_not_reviewed() -> None:
    bot = {"login": "dependabot[bot]", "verified": True}
    assert decide(commits=[bot, bot]) == {
        "state": "success",
        "description": "A dependency update: not reviewed",
    }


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
    assert decide(commits=commits)["state"] == "pending"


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


def test_the_workflow_in_use_is_the_one_documented() -> None:
    assert COPY.read_bytes() == WORKFLOW.read_bytes()
