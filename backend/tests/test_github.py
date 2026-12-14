"""Reading a repository through the GitHub CLI.

`snapshot-naia-sandbox.json` is a real answer of `gh api graphql`, recorded on 2026-12-09 from
ebotiab/naia-sandbox: two pull requests wait for the Design gate (#14, #20) and two of Dependabot
have failing checks (#2, #3). The tests of `run_gh` run a real process: a stand-in `gh` script
placed first on PATH.
"""

import datetime as dt
import json
import time
from pathlib import Path
from typing import Any

import pytest

from naia import github
from naia.github import (
    GitHubProblem,
    PullRequest,
    download_gh,
    fetch_snapshot,
    parse_snapshot,
    run_gh,
)

FIXTURE = Path(__file__).parent / "fixtures" / "snapshot-naia-sandbox.json"


def recorded() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_a_pull_request_carries_its_branch_its_issue_and_its_checks() -> None:
    snapshot = parse_snapshot("ebotiab/naia-sandbox", recorded())
    pull = next(p for p in snapshot.pulls if p.number == 14)
    assert pull.branch == "claude/green-heading-7"
    assert len(pull.head) == 40
    assert set(pull.head) <= set("0123456789abcdef")
    assert pull.closes == [7]
    assert pull.author == "ebotiab"
    assert pull.url == "https://github.com/ebotiab/naia-sandbox/pull/14"
    assert pull.updated_at == dt.datetime(2026, 12, 9, 15, 11, 44, tzinfo=dt.UTC)
    states = {check.name: check.state for check in pull.checks}
    assert states["Design"] == "pending"
    assert states["Frontend"] == "success"
    # A skipped check run did not fail: it counts as passed, as it does for GitHub's own merge rule.
    assert states["Backend · format, lint, types, contract, tests"] == "success"
    assert {state for name, state in states.items() if name != "Design"} == {"success"}


def test_a_failed_check_is_a_failure() -> None:
    snapshot = parse_snapshot("ebotiab/naia-sandbox", recorded())
    dependabot = next(p for p in snapshot.pulls if p.number == 2)
    assert dependabot.author == "dependabot"
    assert dependabot.closes == []
    assert {check.name: check.state for check in dependabot.checks}["Backend"] == "failure"


def test_issues_carry_their_labels_and_whether_a_session_claimed_them() -> None:
    snapshot = parse_snapshot("ebotiab/naia-sandbox", recorded())
    issues = {issue.number: issue for issue in snapshot.issues}
    assert issues[7].open
    assert issues[7].claimed
    assert issues[7].labels == ["level:light", "approved"]
    assert issues[6].open
    assert not issues[6].claimed
    assert not issues[5].open
    assert issues[5].closed_at == dt.datetime(2026, 12, 9, 12, 28, 19, tzinfo=dt.UTC)
    assert not snapshot.truncated


def test_more_than_one_page_is_marked_as_truncated() -> None:
    payload = recorded()
    payload["data"]["repository"]["open"]["pageInfo"]["hasNextPage"] = True
    assert parse_snapshot("ebotiab/naia-sandbox", payload).truncated


def test_a_commit_with_no_checks_at_all_has_an_empty_list() -> None:
    payload = recorded()
    pull = payload["data"]["repository"]["pullRequests"]["nodes"][0]
    pull["commits"]["nodes"][0]["commit"]["statusCheckRollup"] = None
    number = pull["number"]
    snapshot = parse_snapshot("ebotiab/naia-sandbox", payload)
    assert next(p for p in snapshot.pulls if p.number == number).checks == []


def test_a_check_that_ran_twice_appears_once_with_its_worst_result() -> None:
    # The same job can run for two events of one commit (seen in enver: "Tell the owner" twice).
    payload = recorded()
    pull = payload["data"]["repository"]["pullRequests"]["nodes"][0]
    pull["commits"]["nodes"][0]["commit"]["statusCheckRollup"] = {
        "contexts": {
            "nodes": [
                {
                    "__typename": "CheckRun",
                    "name": "Notify",
                    "status": "COMPLETED",
                    "conclusion": "SUCCESS",
                },
                {
                    "__typename": "CheckRun",
                    "name": "Backend",
                    "status": "COMPLETED",
                    "conclusion": "SUCCESS",
                },
                {
                    "__typename": "CheckRun",
                    "name": "Notify",
                    "status": "IN_PROGRESS",
                    "conclusion": None,
                },
                {
                    "__typename": "CheckRun",
                    "name": "Backend",
                    "status": "COMPLETED",
                    "conclusion": "FAILURE",
                },
                {
                    "__typename": "CheckRun",
                    "name": "Notify",
                    "status": "COMPLETED",
                    "conclusion": "SKIPPED",
                },
            ]
        }
    }
    number = pull["number"]
    snapshot = parse_snapshot("ebotiab/naia-sandbox", payload)
    checks = next(p for p in snapshot.pulls if p.number == number).checks
    assert [(check.name, check.state) for check in checks] == [
        ("Notify", "pending"),
        ("Backend", "failure"),
    ]


def test_a_pull_request_whose_author_is_gone_still_parses() -> None:
    payload = recorded()
    payload["data"]["repository"]["pullRequests"]["nodes"][0]["author"] = None
    snapshot = parse_snapshot("ebotiab/naia-sandbox", payload)
    assert snapshot.pulls[0].author == ""


@pytest.mark.parametrize(
    "payload",
    [
        {"data": {"repository": None}},
        {"errors": [{"message": "Something went wrong"}]},
        {"data": {"repository": {"open": {"nodes": [{"number": "seven"}]}}}},
        [],
    ],
)
def test_an_answer_in_another_shape_is_a_problem_not_a_crash(payload: Any) -> None:
    with pytest.raises(GitHubProblem):
        parse_snapshot("ebotiab/naia-sandbox", payload)


async def test_fetch_asks_for_the_repository_by_owner_and_name() -> None:
    asked: list[list[str]] = []

    async def run(args: list[str]) -> str:
        asked.append(args)
        return FIXTURE.read_text(encoding="utf-8")

    snapshot = await fetch_snapshot("ebotiab/naia-sandbox", run)
    assert snapshot.repo == "ebotiab/naia-sandbox"
    (args,) = asked
    assert args[:2] == ["api", "graphql"]
    assert "owner=ebotiab" in args
    assert "name=naia-sandbox" in args


async def test_fetch_turns_an_answer_that_is_not_json_into_a_problem() -> None:
    async def run(args: list[str]) -> str:
        return "<html>Bad gateway</html>"

    with pytest.raises(GitHubProblem):
        await fetch_snapshot("ebotiab/naia-sandbox", run)


@pytest.fixture
def fake_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder first on PATH: the test writes the `gh` it wants there."""
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    return tmp_path


def script(folder: Path, body: str) -> None:
    gh = folder / "gh"
    gh.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    gh.chmod(0o755)


async def test_run_gh_returns_what_the_cli_printed(fake_gh: Path) -> None:
    script(fake_gh, 'echo "$1 $2"')
    assert await run_gh(["api", "graphql"]) == "api graphql\n"


async def test_without_the_cli_the_problem_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(GitHubProblem, match="GitHub CLI"):
        await run_gh(["api", "graphql"])


async def test_a_cli_that_cannot_be_run_is_a_problem_not_a_crash(fake_gh: Path) -> None:
    script(fake_gh, "echo never")
    (fake_gh / "gh").chmod(0o644)
    with pytest.raises(GitHubProblem, match="GitHub CLI"):
        await run_gh(["api", "graphql"])


async def test_signed_out_the_problem_says_to_sign_in(fake_gh: Path) -> None:
    script(fake_gh, 'echo "To get started with GitHub CLI, please run:  gh auth login" >&2; exit 4')
    with pytest.raises(GitHubProblem, match="gh auth login"):
        await run_gh(["api", "graphql"])


async def test_a_repository_github_does_not_know_is_named(fake_gh: Path) -> None:
    script(
        fake_gh, "echo \"gh: Could not resolve to a Repository with the name 'a/b'.\" >&2; exit 1"
    )
    with pytest.raises(GitHubProblem, match="cannot see"):
        await run_gh(["api", "graphql"])


async def test_a_cli_that_does_not_answer_in_time_is_stopped(
    fake_gh: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script(fake_gh, "sleep 5")
    monkeypatch.setattr(github, "TIMEOUT", 0.2)
    with pytest.raises(GitHubProblem, match="did not answer"):
        await run_gh(["api", "graphql"])


async def test_download_gh_writes_what_gh_prints(fake_gh: Path, tmp_path: Path) -> None:
    script(fake_gh, 'printf "%s|%s" "$1" "$2"')
    to = tmp_path / "artifact.zip"
    await download_gh(["api", "repos/o/n/actions/artifacts/7/zip"], to)
    assert to.read_bytes() == b"api|repos/o/n/actions/artifacts/7/zip"


async def test_download_gh_leaves_no_file_when_gh_fails(fake_gh: Path, tmp_path: Path) -> None:
    script(fake_gh, 'printf "half a file"; echo "HTTP 404: Not Found" >&2; exit 1')
    to = tmp_path / "artifact.zip"
    with pytest.raises(GitHubProblem, match="404"):
        await download_gh(["api", "repos/o/n/actions/artifacts/7/zip"], to)
    assert not to.exists()


def test_an_issue_carries_its_comments_with_who_wrote_them_and_when() -> None:
    payload = recorded()
    node = next(n for n in payload["data"]["repository"]["open"]["nodes"] if n["number"] == 7)
    node["comments"]["nodes"] = [
        {
            "databaseId": 41,
            "body": "<!-- naia:question session=cse_015MWtKFqZhGTp9C5jVV6J3M -->\n### Question\nWhich?",
            "authorAssociation": "OWNER",
            "createdAt": "2026-12-10T09:00:00Z",
        },
        {
            "databaseId": 42,
            "body": "Me too!",
            "authorAssociation": "NONE",
            "createdAt": "2026-12-10T09:05:00Z",
        },
    ]
    issue = next(i for i in parse_snapshot("ebotiab/naia-sandbox", payload).issues if i.number == 7)
    assert [(c.id, c.association) for c in issue.comments] == [(41, "OWNER"), (42, "NONE")]
    assert issue.comments[0].created_at == dt.datetime(2026, 12, 10, 9, 0, tzinfo=dt.UTC)
    assert issue.comments[1].body == "Me too!"
    # No comment of these is a claim.
    assert not issue.claimed


def test_an_issue_carries_the_labels_taken_off_it() -> None:
    payload = recorded()
    node = next(n for n in payload["data"]["repository"]["open"]["nodes"] if n["number"] == 7)
    node["timelineItems"] = {
        "nodes": [{"createdAt": "2026-12-10T09:30:00Z", "label": {"name": "parked"}}]
    }
    issue = next(i for i in parse_snapshot("ebotiab/naia-sandbox", payload).issues if i.number == 7)
    assert [(u.label, u.at) for u in issue.unlabeled] == [
        ("parked", dt.datetime(2026, 12, 10, 9, 30, tzinfo=dt.UTC))
    ]


def test_a_closed_issue_is_read_without_label_events() -> None:
    snapshot = parse_snapshot("ebotiab/naia-sandbox", recorded())
    assert all(issue.unlabeled == [] for issue in snapshot.issues if not issue.open)


def test_the_query_asks_for_what_a_question_needs() -> None:
    for field in ("databaseId", "authorAssociation", "createdAt", "UNLABELED_EVENT"):
        assert field in github.QUERY


def test_an_open_issue_carries_what_it_says() -> None:
    payload = recorded()
    node = next(n for n in payload["data"]["repository"]["open"]["nodes"] if n["number"] == 7)
    node["body"] = "## Parts\n\n- [ ] #8 one"
    issue = next(i for i in parse_snapshot("ebotiab/naia-sandbox", payload).issues if i.number == 7)
    assert issue.body == "## Parts\n\n- [ ] #8 one"
    # The recorded answer has no bodies, and a closed issue is asked for none.
    assert all(i.body == "" for i in parse_snapshot("ebotiab/naia-sandbox", recorded()).issues)
    assert " body\n" in github.QUERY


BADGE = "**<sub><sub>![P2 Badge](https://img.shields.io/badge/P2-yellow?style=flat)</sub></sub>  "


def thread(body: str, *, login: str = "chatgpt-codex-connector", kind: str = "Bot") -> Any:
    return {
        "isOutdated": False,
        "comments": {"nodes": [{"author": {"login": login, "__typename": kind}, "body": body}]},
    }


def with_threads(*threads: Any) -> PullRequest:
    payload = recorded()
    node = payload["data"]["repository"]["pullRequests"]["nodes"][0]
    node["reviewThreads"] = {"nodes": list(threads)}
    return parse_snapshot("ebotiab/naia-sandbox", payload).pulls[0]


def test_a_pull_request_carries_what_the_reviewer_found() -> None:
    pull = with_threads(
        thread(BADGE + "Return zero for an empty message list**\n\nWhen `texts` is empty…"),
        thread("Sort messages by descending length\nThe rest."),
    )
    assert pull.findings == [
        "Return zero for an empty message list",
        "Sort messages by descending length",
    ]


def test_only_the_reviewers_own_threads_that_still_apply_are_findings() -> None:
    outdated = thread(BADGE + "Fixed since**") | {"isOutdated": True}
    pull = with_threads(
        outdated,
        thread("A person's remark", login="ebotiab", kind="User"),
        thread("A user named like it", kind="User"),
        thread("Another bot's", login="dependabot"),
        {"isOutdated": False, "comments": {"nodes": []}},
        {"isOutdated": False, "comments": {"nodes": [{"author": None, "body": "Gone"}]}},
        thread(BADGE + "  **"),
        thread(BADGE + "The one that counts**"),
    )
    assert pull.findings == ["The one that counts"]


def test_findings_are_cut_to_size() -> None:
    pull = with_threads(*(thread(f"Finding {n} " + "x" * 300) for n in range(12)))
    assert len(pull.findings) == github.FINDINGS == 8
    assert all(len(finding) == github.FINDING == 200 for finding in pull.findings)
    assert pull.findings[0].endswith("…")


HEAD = "a" * 40
WRITTEN = "2026-12-11T16:10:00Z"
FOUND = f"""<!-- naia:verdict head={HEAD} findings -->
### Verdict
Two faults in how the total is counted.

### Findings
- **An empty list crashes the total**: `backend/src/app/totals.py:12`. `max()` of nothing
  raises; the route answers 500.
- Sorted the   wrong way round

### Details
- **Not a finding**: what was read.
"""


def said(body: str = FOUND, **changed: Any) -> dict[str, Any]:
    """A comment of a pull request, as `VERDICTS` shapes what the REST API tells of it."""
    comment = {
        "app": "claude",
        "type": "User",
        "association": "OWNER",
        "created_at": WRITTEN,
        "updated_at": WRITTEN,
        "body": body,
    }
    return comment | changed


class Rest:
    """Stands in for `gh api` reading a pull request through the REST API."""

    def __init__(self, *comments: dict[str, Any], opened: str = "") -> None:
        self.comments = comments
        self.opened = opened
        self.asked: list[list[str]] = []

    async def run(self, args: list[str]) -> str:
        self.asked.append(args)
        if args[1].endswith("/comments"):
            return "".join(json.dumps(comment) + "\n" for comment in self.comments)
        return self.opened + "\n"


@pytest.mark.parametrize(
    ("printed", "app"),
    [("chatgpt-codex-connector", "chatgpt-codex-connector"), ("claude", "claude"), ("", None)],
    ids=["a Codex task", "a Claude session", "the owner's own gh"],
)
async def test_github_says_which_app_a_pull_request_was_opened_through(
    printed: str, app: str | None
) -> None:
    rest = Rest(opened=printed)
    assert await github.opened_through("o/r", 60, rest.run) == app
    # The pull request read as an issue: the one answer that names the app.
    assert rest.asked == [
        ["api", "repos/o/r/issues/60", "--jq", '.performed_via_github_app.slug // ""']
    ]


async def test_what_claude_found_in_a_commit_is_read_from_its_verdict() -> None:
    rest = Rest(said("Looks good to me."), said())
    assert await github.claudes_findings("o/r", 60, HEAD, rest.run) == [
        "An empty list crashes the total",
        "Sorted the wrong way round",
    ]
    assert rest.asked == [
        ["api", "repos/o/r/issues/60/comments", "--paginate", "--jq", github.VERDICTS]
    ]


@pytest.mark.parametrize(
    "changed",
    [
        {"app": "chatgpt-codex-connector"},
        {"app": None},
        {"type": "Bot"},
        {"association": "NONE"},
        {"updated_at": "2026-12-11T16:12:00Z"},
        {"body": FOUND.replace(HEAD, "b" * 40)},
        {"body": FOUND.replace(" findings -->", " clean -->")},
        {"body": "As asked:\n" + FOUND},
    ],
    ids=[
        "through the writer's app",
        "through no app",
        "a bot",
        "a stranger",
        "edited",
        "another commit",
        "a clean verdict",
        "not the first line",
    ],
)
async def test_only_claudes_untouched_verdict_on_that_commit_is_read(
    changed: dict[str, Any],
) -> None:
    assert await github.claudes_findings("o/r", 60, HEAD, Rest(said(**changed)).run) == []


async def test_what_two_verdicts_found_is_shown_once_and_cut_to_size() -> None:
    long = "\n".join(f"- **Finding {n} {'x' * 300}**" for n in range(12))
    more = f"<!-- naia:verdict head={HEAD} findings -->\n### Findings\n{long}\n"
    found = await github.claudes_findings("o/r", 60, HEAD, Rest(said(), said(), said(more)).run)
    assert found[:2] == ["An empty list crashes the total", "Sorted the wrong way round"]
    assert len(found) == github.FINDINGS
    assert len(found[2]) == github.FINDING
    assert found[2].endswith("…")


async def test_a_verdict_of_any_size_and_shape_is_read_at_once() -> None:
    # An agent wrote it: a line built to make a careless pattern run for minutes must not.
    awkward = "# a" + " " * 8_000 + "b"
    body = f"<!-- naia:verdict head={HEAD} findings -->\n{awkward}\n### Findings ###\n- **Real**\n"
    body += "- " + "*" * 8_000 + "\n" + "x" * 500_000 + "\n- **Past what is read**\n"
    started = time.monotonic()
    found = await github.claudes_findings("o/r", 60, HEAD, Rest(said(body)).run)
    assert time.monotonic() - started < 1
    assert found[0] == "Real"
    assert "Past what is read" not in found


async def test_an_answer_that_is_not_a_list_of_comments_has_no_findings() -> None:
    async def run(args: list[str]) -> str:
        return '{"message": "Not Found"}\nnot json\n[1]\n'

    assert await github.claudes_findings("o/r", 60, HEAD, run) == []


def test_a_pull_request_read_without_threads_has_no_findings() -> None:
    assert parse_snapshot("ebotiab/naia-sandbox", recorded()).pulls[0].findings == []
    assert "reviewThreads" in github.QUERY


def test_an_issue_says_whether_someone_is_assigned_to_it() -> None:
    payload = recorded()
    nodes = payload["data"]["repository"]["open"]["nodes"]
    next(n for n in nodes if n["number"] == 6)["assignees"] = {"totalCount": 1}
    next(n for n in nodes if n["number"] == 7)["assignees"] = {"totalCount": 0}
    issues = {i.number: i for i in parse_snapshot("ebotiab/naia-sandbox", payload).issues}
    assert issues[6].assigned
    assert not issues[7].assigned
    # The recorded answer has no assignees: nobody is.
    assert not any(i.assigned for i in parse_snapshot("ebotiab/naia-sandbox", recorded()).issues)
    assert "assignees(first: 1) { totalCount }" in github.QUERY
