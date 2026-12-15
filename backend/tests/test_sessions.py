"""GET /api/sessions: the sessions NaIA launched, and whether each still works, from the board."""

import datetime as dt
from pathlib import Path

import httpx

from naia.actions import ActionLog, Outcome
from naia.api.main import create_app
from naia.api.routes import get_action_log, get_overview_service
from naia.github import Check, GitHubProblem, Issue, PullRequest, Snapshot
from naia.overview import OverviewService

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.UTC)
PROJECTS = (
    '[[project]]\nrepo = "o/app"\nname = "App"\n\n'
    '[project.claude]\nkeychain = "naia-o-app"\n\n'
    '[[project]]\nrepo = "o/broken"\n\n'
    '[[project]]\nrepo = "o/many"\n'
)


def issue(
    number: int,
    *,
    labels: list[str],
    open_: bool = True,
    claimed: bool = False,
    updated: dt.timedelta = dt.timedelta(minutes=5),
    body: str = "",
) -> Issue:
    return Issue(
        number=number,
        title=f"Task {number}",
        url=f"https://github.com/o/app/issues/{number}",
        labels=labels,
        open=open_,
        claimed=claimed,
        body=body,
        updated_at=NOW - updated,
        closed_at=None if open_ else NOW - dt.timedelta(hours=1),
    )


def pull(number: int, closes: int, checks: list[Check]) -> PullRequest:
    return PullRequest(
        number=number,
        title=f"Pull {number}",
        url=f"https://github.com/o/app/pull/{number}",
        branch=f"claude/thing-{closes}",
        head="a" * 40,
        author="ebotiab",
        draft=False,
        created_at=NOW - dt.timedelta(minutes=20),
        updated_at=NOW - dt.timedelta(minutes=10),
        closes=[closes],
        checks=checks,
    )


def parts(*numbers: int) -> str:
    """The list a session writes on a request it split (the `take-a-request` skill), in order.

    The session that split it does the first part itself; each other part gets its own session.
    """
    return "### Parts\n\n" + "".join(f"- [ ] #{number} Part {number}\n" for number in numbers)


GREEN = [Check(name="Backend", state="success"), Check(name="Design", state="pending")]


async def fetch(repo: str) -> Snapshot:
    if repo == "o/broken":
        raise GitHubProblem("GitHub could not be read.")
    if repo == "o/many":
        # More open issues than NaIA reads: #41, the first part of #40, is not among those read.
        return Snapshot(
            repo=repo,
            issues=[
                issue(40, labels=["request"], body=parts(41, 42)),
                issue(42, labels=["approved"]),
            ],
            pulls=[],
            truncated=True,
        )
    return Snapshot(
        repo=repo,
        issues=[
            issue(1, labels=["approved"], claimed=True),  # in progress
            issue(2, labels=["approved"]),  # checking: its pull request runs
            issue(3, labels=["approved"], open_=False),  # done
            issue(4, labels=["approved"], claimed=True, updated=dt.timedelta(hours=8)),  # stalled
            issue(5, labels=["approved", "parked"]),  # blocked
            issue(6, labels=["approved"]),  # green, waiting at the gate
            issue(7, labels=["approved"]),  # ready: launched just now
            issue(8, labels=["approved"]),  # ready: launched long ago, never taken
            # Requests split into their parts. #11 is no longer among the open issues: it is done.
            issue(9, labels=["request"], body=parts(11, 10)),  # first part done, #10 still open
            issue(10, labels=["approved"]),  # a later part, not taken yet
            issue(12, labels=["request"], body=parts(13, 14)),  # first part under way
            issue(13, labels=["approved"], claimed=True),
            issue(14, labels=["approved"]),
            issue(15, labels=["request"], body=parts(5, 10)),  # first part blocked (#5)
        ],
        pulls=[
            pull(20, 2, [Check(name="Backend", state="pending")]),
            pull(60, 6, GREEN),
        ],
        truncated=False,
    )


def setup(tmp_path: Path) -> tuple[httpx.AsyncClient, ActionLog]:
    projects = tmp_path / "projects.toml"
    projects.write_text(PROJECTS, encoding="utf-8")
    log = ActionLog(tmp_path / "naia.db")
    service = OverviewService(projects, fetch, clock=lambda: NOW, log=log)
    app = create_app()
    app.dependency_overrides[get_overview_service] = lambda: service
    app.dependency_overrides[get_action_log] = lambda: log
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")
    return client, log


def launched(
    log: ActionLog,
    repo: str,
    number: int,
    *,
    ago: dt.timedelta = dt.timedelta(minutes=5),
    outcome: Outcome = "done",
) -> None:
    action = log.start("launch", repo, number, "c0de", NOW - ago)
    if outcome == "started":
        return
    detail = (
        {"session_id": f"s{number}", "session_url": f"https://claude.ai/code/s{number}"}
        if outcome == "done"
        else {"problem": "no answer"}
    )
    log.finish(action, outcome, detail, NOW - ago)


async def test_the_launches_are_listed_newest_first_with_their_task(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/app", 1, ago=dt.timedelta(hours=2))
    launched(log, "o/app", 2, ago=dt.timedelta(minutes=30))
    async with client:
        response = await client.get("/api/sessions")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    newest, oldest = response.json()
    assert newest == {
        "project": "App",
        "repo": "o/app",
        "issue": {"number": 2, "url": "https://github.com/o/app/issues/2"},
        "title": "Task 2",
        "launched_at": "2026-12-10T11:30:00Z",
        "session_url": "https://claude.ai/code/s2",
        "engine": "claude",
        "status": "working",
    }
    assert (oldest["issue"]["number"], oldest["title"], oldest["status"]) == (
        1,
        "Task 1",
        "working",
    )


async def test_each_status_comes_from_the_task_on_the_board(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/app", 3)  # done
    launched(log, "o/app", 4)  # stalled
    launched(log, "o/app", 5)  # blocked
    launched(log, "o/app", 6)  # waiting at the gate
    launched(log, "o/app", 7)  # ready, a moment ago
    launched(log, "o/app", 8, ago=dt.timedelta(hours=1))  # ready, never taken
    launched(log, "o/app", 9)  # split into parts, its first part done
    launched(log, "o/app", 12)  # split into parts, its first part under way
    launched(log, "o/app", 15)  # split into parts, its first part blocked
    launched(log, "o/app", 99)  # closed long ago: no longer on the board
    async with client:
        body = (await client.get("/api/sessions")).json()
    status = {session["issue"]["number"]: session["status"] for session in body}
    assert status == {
        3: "finished",
        4: "needs_you",
        5: "needs_you",
        6: "finished",
        7: "working",
        8: "needs_you",
        9: "finished",
        12: "working",
        15: "needs_you",
        99: "finished",
    }
    off_board = next(session for session in body if session["issue"]["number"] == 99)
    assert off_board["title"] is None
    assert off_board["issue"]["url"] == "https://github.com/o/app/issues/99"


async def test_what_naia_cannot_tell_is_unknown(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/app", 1, outcome="unknown")
    launched(log, "o/app", 2, outcome="started")
    launched(log, "o/broken", 3)  # the project cannot be read
    launched(log, "o/gone", 4)  # no longer in the list
    async with client:
        body = (await client.get("/api/sessions")).json()
    assert [(s["repo"], s["issue"]["number"], s["status"]) for s in body] == [
        ("o/gone", 4, "unknown"),
        ("o/broken", 3, "unknown"),
        ("o/app", 2, "unknown"),
        ("o/app", 1, "unknown"),
    ]
    assert body[0]["project"] == "o/gone"
    assert body[3]["session_url"] is None


async def test_a_first_part_github_did_not_give_is_unknown(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/many", 40)
    async with client:
        body = (await client.get("/api/sessions")).json()
    assert [(s["issue"]["number"], s["title"], s["status"]) for s in body] == [
        (40, "Task 40", "unknown")
    ]


async def test_a_refused_launch_started_no_session(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/app", 1, outcome="failed")
    launched(log, "o/app", 2)
    async with client:
        body = (await client.get("/api/sessions")).json()
    assert [session["issue"]["number"] for session in body] == [2]


async def test_no_launch_is_an_empty_list(tmp_path: Path) -> None:
    client, _ = setup(tmp_path)
    async with client:
        response = await client.get("/api/sessions")
    assert response.json() == []


async def test_another_page_may_not_read_the_sessions(tmp_path: Path) -> None:
    client, log = setup(tmp_path)
    launched(log, "o/app", 1)
    async with client:
        foreign = await client.get("/api/sessions", headers={"Origin": "https://evil.example"})
        same_site = await client.get("/api/sessions", headers={"Sec-Fetch-Site": "same-site"})
    assert (foreign.status_code, same_site.status_code) == (403, 403)
