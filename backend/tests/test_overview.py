"""GET /api/overview: every project's tasks in one answer, whatever GitHub does."""

import datetime as dt
import json
from pathlib import Path

import httpx
import pytest

from naia.actions import ActionLog, Kind, Outcome
from naia.api.main import create_app
from naia.api.routes import get_overview_service
from naia.board import Task
from naia.github import Check, Comment, GitHubProblem, Issue, PullRequest, Runner, Snapshot
from naia.overview import OverviewService
from naia.settings import Settings

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
TWO = '[[project]]\nrepo = "o/works"\n\n[[project]]\nrepo = "o/broken"\nname = "Broken"\n'


class GitHub:
    """Stands in for GitHub: one approved issue in every repository but o/broken."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    async def fetch(self, repo: str) -> Snapshot:
        self.asked.append(repo)
        if repo == "o/broken":
            raise GitHubProblem(
                "The GitHub CLI is not signed in. Run `gh auth login` in a terminal."
            )
        issue = Issue(
            number=3,
            title="Add a thing",
            url=f"https://github.com/{repo}/issues/3",
            labels=["approved"],
            open=True,
            claimed=False,
            updated_at=NOW - dt.timedelta(minutes=5),
            closed_at=None,
        )
        return Snapshot(repo=repo, issues=[issue], pulls=[], truncated=True)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> dt.datetime:
        return self.now


def projects_file(tmp_path: Path, content: str | None) -> Path:
    path = tmp_path / "projects.toml"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    return path


def http(service: OverviewService) -> httpx.AsyncClient:
    app = create_app()
    app.dependency_overrides[get_overview_service] = lambda: service
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def test_a_project_that_cannot_be_read_does_not_hide_the_others(tmp_path: Path) -> None:
    service = OverviewService(projects_file(tmp_path, TWO), GitHub().fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["problem"] is None
    assert body["read_at"] == "2026-12-09T15:00:00Z"
    works, broken = body["projects"]
    assert (works["name"], works["repo"], works["url"]) == (
        "works",
        "o/works",
        "https://github.com/o/works",
    )
    assert works["problem"] is None
    assert works["truncated"] is True
    assert [(task["id"], task["state"]) for task in works["tasks"]] == [("o/works#3", "ready")]
    assert broken["name"] == "Broken"
    assert (
        broken["problem"] == "The GitHub CLI is not signed in. Run `gh auth login` in a terminal."
    )
    assert broken["tasks"] == []
    assert broken["truncated"] is False


async def test_an_unexpected_error_in_one_project_does_not_blank_the_rest(tmp_path: Path) -> None:
    github = GitHub()

    async def fetch(repo: str) -> Snapshot:
        if repo == "o/broken":
            raise RuntimeError("a bug nobody foresaw")
        return await github.fetch(repo)

    service = OverviewService(projects_file(tmp_path, TWO), fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    works, broken = response.json()["projects"]
    assert [task["id"] for task in works["tasks"]] == ["o/works#3"]
    assert broken["tasks"] == []
    assert "unexpected" in broken["problem"]
    assert "nobody foresaw" not in broken["problem"]


async def test_github_is_asked_again_only_after_thirty_seconds_or_on_refresh(
    tmp_path: Path,
) -> None:
    github, clock = GitHub(), Clock()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/works"\n'), github.fetch, clock=clock
    )
    await service.overview()
    clock.now += dt.timedelta(seconds=29)
    await service.overview()
    assert github.asked == ["o/works"]
    clock.now += dt.timedelta(seconds=2)
    await service.overview()
    assert github.asked == ["o/works", "o/works"]
    async with http(service) as client:
        await client.get("/api/overview")
        assert len(github.asked) == 2
        await client.get("/api/overview", params={"refresh": "true"})
    assert len(github.asked) == 3


async def test_a_failed_read_is_tried_again_on_the_next_request(tmp_path: Path) -> None:
    github = GitHub()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/broken"\n'), github.fetch, clock=Clock()
    )
    await service.overview()
    await service.overview()
    assert github.asked == ["o/broken", "o/broken"]


async def test_states_follow_the_clock_even_from_the_cache(tmp_path: Path) -> None:
    # A snapshot kept for a few seconds is judged with the time of each request, not of the read.
    github, clock = GitHub(), Clock()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/works"\n'),
        github.fetch,
        ttl=dt.timedelta(days=30),
        clock=clock,
    )
    first = await service.overview()
    clock.now += dt.timedelta(days=1)
    second = await service.overview()
    assert (first.read_at, second.read_at) == (NOW, NOW + dt.timedelta(days=1))
    assert github.asked == ["o/works"]


async def test_a_projects_file_that_cannot_be_used_is_said_not_thrown(tmp_path: Path) -> None:
    path = projects_file(tmp_path, '[[project]]\nrepo = "no-slash"\n')
    service = OverviewService(path, GitHub().fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["projects"] == []
    assert str(path) in body["problem"]
    assert body["projects_file"] == str(path)


async def test_no_projects_file_yet_is_no_projects_and_no_problem(tmp_path: Path) -> None:
    service = OverviewService(projects_file(tmp_path, None), GitHub().fetch, clock=Clock())
    overview = await service.overview()
    assert (overview.projects, overview.problem) == ([], None)


def test_the_app_reads_the_owners_file_from_the_settings(tmp_path: Path) -> None:
    # conftest points the setting at a file of this test; the default is the owner's own.
    service = create_app().state.overview
    assert isinstance(service, OverviewService)
    assert service.projects_file == tmp_path / "projects.toml"
    assert Settings.model_fields["projects_file"].default == Path("~/.naia/projects.toml")


# A parked task whose session asked a question: what NaIA's record adds to what GitHub shows.

QUESTION = "<!-- naia:question session=cse_015MWtKFqZhGTp9C5jVV6J3M -->\n### Question\nWhich?\n"


def parked(*, answered: bool = False) -> Snapshot:
    comments = [
        Comment(id=41, body=QUESTION, association="OWNER", created_at=NOW - dt.timedelta(hours=1))
    ]
    if answered:
        comments.append(
            Comment(
                id=42,
                body="<!-- naia:answer question=41 -->\n\nThe first.",
                association="OWNER",
                created_at=NOW - dt.timedelta(minutes=50),
            )
        )
    issue = Issue(
        number=7,
        title="Show the week",
        url="https://github.com/o/r/issues/7",
        labels=["approved", "parked"],
        open=True,
        claimed=True,
        comments=comments,
        updated_at=NOW - dt.timedelta(minutes=50),
        closed_at=None,
    )
    return Snapshot(repo="o/r", issues=[issue], pulls=[], truncated=False)


def waiting_service(
    tmp_path: Path, log: ActionLog, *, answered: bool = False, run: Runner | None = None
) -> OverviewService:
    async def fetch(repo: str) -> Snapshot:
        return parked(answered=answered)

    file = projects_file(tmp_path, '[[project]]\nrepo = "o/r"\n')
    return OverviewService(file, fetch, clock=Clock(), log=log, run=run)


async def waiting_task(tmp_path: Path, log: ActionLog, *, answered: bool = False) -> Task:
    service = waiting_service(tmp_path, log, answered=answered)
    return (await service.overview()).projects[0].tasks[0]


class Comments:
    """Stands in for reading one comment through GitHub's REST API."""

    def __init__(self, *, via_app: bool = False, fails: bool = False) -> None:
        self.asked: list[str] = []
        self.via_app = via_app
        self.fails = fails

    async def run(self, args: list[str]) -> str:
        self.asked.append(args[1])
        if self.fails:
            raise GitHubProblem("GitHub is limiting requests for now.")
        return json.dumps(
            {
                "author_association": "OWNER",
                "performed_via_github_app": {"slug": "claude"} if self.via_app else None,
                "body": "<!-- naia:answer question=41 -->\n\nThe first.",
            }
        )


def wrote(
    log: ActionLog,
    kind: Kind,
    outcome: Outcome | None,
    detail: dict[str, str],
    ago: int,
    code: str = "41",
) -> None:
    """A line of the record about issue 7, started `ago` minutes before NOW."""
    at = NOW - dt.timedelta(minutes=ago)
    action = log.start(kind, "o/r", 7, code, at)
    if outcome is not None:
        log.finish(action, outcome, detail, at)


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


async def test_a_question_waits_for_him_with_nothing_in_the_record(
    tmp_path: Path, log: ActionLog
) -> None:
    task = await waiting_task(tmp_path, log)
    assert (task.state, task.reason, task.told, task.session_url) == (
        "needs_you",
        "blocked",
        None,
        None,
    )
    assert task.question is not None
    assert task.question.answered_at is None


async def test_an_answer_naia_just_wrote_counts_before_github_shows_it(
    tmp_path: Path, log: ActionLog
) -> None:
    wrote(log, "reply", "done", {"comment": "42"}, ago=1)
    task = await waiting_task(tmp_path, log)
    assert (task.state, task.reason) == ("needs_you", "unheard")
    assert task.question is not None
    assert task.question.answered_at == NOW - dt.timedelta(minutes=1)


@pytest.mark.parametrize(
    ("outcome", "code"), [("failed", "41"), ("unknown", "41"), (None, "41"), ("done", "40")]
)
async def test_an_answer_that_was_not_written_or_was_to_another_question_does_not_count(
    tmp_path: Path, log: ActionLog, outcome: Outcome | None, code: str
) -> None:
    wrote(log, "reply", outcome, {}, ago=1, code=code)
    task = await waiting_task(tmp_path, log)
    assert (task.state, task.reason) == ("needs_you", "blocked")


async def test_a_session_told_a_moment_ago_is_taken_to_be_working_again(
    tmp_path: Path, log: ActionLog
) -> None:
    wrote(log, "tell", "done", {"told": "delivered"}, ago=5)
    task = await waiting_task(tmp_path, log, answered=True)
    assert (task.state, task.reason) == ("in_progress", None)
    assert task.told is not None
    assert (task.told.outcome, task.told.at) == ("delivered", NOW - dt.timedelta(minutes=5))


async def test_a_session_told_long_ago_that_did_not_go_on_needs_him_again(
    tmp_path: Path, log: ActionLog
) -> None:
    wrote(log, "tell", "done", {"told": "delivered"}, ago=31)
    task = await waiting_task(tmp_path, log, answered=True)
    assert (task.state, task.reason) == ("needs_you", "unheard")
    assert task.told is not None
    assert task.told.outcome == "delivered"


@pytest.mark.parametrize(
    ("outcome", "detail", "shown"),
    [
        ("failed", {"told": "login", "error": "Session expired."}, "login"),
        ("failed", {"told": "gone"}, "gone"),
        ("unknown", {"told": "unknown"}, "unknown"),
        # Cut short before the line was finished: NaIA cannot tell.
        (None, {}, "unknown"),
    ],
)
async def test_an_answer_the_session_did_not_hear_of_says_why(
    tmp_path: Path, log: ActionLog, outcome: Outcome | None, detail: dict[str, str], shown: str
) -> None:
    wrote(log, "tell", outcome, detail, ago=2)
    task = await waiting_task(tmp_path, log, answered=True)
    assert (task.state, task.reason) == ("needs_you", "unheard")
    assert task.told is not None
    assert task.told.outcome == shown


async def test_telling_about_an_earlier_question_says_nothing_of_this_one(
    tmp_path: Path, log: ActionLog
) -> None:
    wrote(log, "tell", "done", {"told": "delivered"}, ago=5, code="12")
    task = await waiting_task(tmp_path, log, answered=True)
    assert (task.state, task.reason, task.told) == ("needs_you", "unheard", None)


async def test_an_answered_question_with_no_tell_at_all_is_unheard(
    tmp_path: Path, log: ActionLog
) -> None:
    task = await waiting_task(tmp_path, log, answered=True)
    assert (task.state, task.reason, task.told) == ("needs_you", "unheard", None)


async def test_the_page_of_the_session_naia_launched_comes_with_the_question(
    tmp_path: Path, log: ActionLog
) -> None:
    page = "https://claude.ai/code/session_01"
    wrote(log, "launch", "done", {"session_id": "cse_01", "session_url": page}, ago=90, code="9f")
    assert (await waiting_task(tmp_path, log)).session_url == page


@pytest.mark.parametrize(
    ("outcome", "page"),
    [("done", "https://evil.example/session"), ("unknown", "https://claude.ai/code/session_01")],
)
async def test_a_page_that_is_not_claudes_or_of_a_launch_in_doubt_is_not_shown(
    tmp_path: Path, log: ActionLog, outcome: Outcome, page: str
) -> None:
    wrote(log, "launch", outcome, {"session_url": page}, ago=90, code="9f")
    assert (await waiting_task(tmp_path, log)).session_url is None


# "You answered" is said only when he did: an answer on GitHub is read once, to see whose it is.


async def test_an_answer_on_github_is_checked_once_and_then_believed(
    tmp_path: Path, log: ActionLog
) -> None:
    comments = Comments()
    service = waiting_service(tmp_path, log, answered=True, run=comments.run)
    first = (await service.overview()).projects[0].tasks[0]
    second = (await service.overview(refresh=True)).projects[0].tasks[0]
    assert (first.reason, second.reason) == ("unheard", "unheard")
    assert comments.asked == ["repos/o/r/issues/comments/42"]


async def test_an_answer_a_session_wrote_leaves_the_question_waiting_for_him(
    tmp_path: Path, log: ActionLog
) -> None:
    comments = Comments(via_app=True)
    service = waiting_service(tmp_path, log, answered=True, run=comments.run)
    task = (await service.overview()).projects[0].tasks[0]
    assert (task.state, task.reason) == ("needs_you", "blocked")
    assert task.question is not None
    assert task.question.answered_at is None


async def test_the_answer_naia_wrote_itself_needs_no_check(tmp_path: Path, log: ActionLog) -> None:
    wrote(log, "reply", "done", {"comment": "42"}, ago=50)
    comments = Comments()
    service = waiting_service(tmp_path, log, answered=True, run=comments.run)
    assert (await service.overview()).projects[0].tasks[0].reason == "unheard"
    assert comments.asked == []


async def test_an_answer_that_cannot_be_checked_now_is_believed_and_checked_again(
    tmp_path: Path, log: ActionLog
) -> None:
    comments = Comments(fails=True)
    service = waiting_service(tmp_path, log, answered=True, run=comments.run)
    assert (await service.overview()).projects[0].tasks[0].reason == "unheard"
    await service.overview(refresh=True)
    assert len(comments.asked) == 2


# What the reviewer found, on the card of a review that did not settle: Claude's words when
# Codex wrote the change, read from the pull request and never from the writer.

HEAD = "c" * 40


class Reviewed:
    """Stands in for GitHub's REST API about one pull request that failed its review."""

    def __init__(
        self, opened: str = "chatgpt-codex-connector", *, fails: bool = False, unknown: bool = False
    ) -> None:
        self.opened = opened
        self.fails = fails
        #: GitHub will not say which app opened it.
        self.unknown = unknown
        self.asked: list[str] = []

    async def fetch(self, repo: str) -> Snapshot:
        pull = PullRequest(
            number=60,
            title="Count the total",
            url="https://github.com/o/r/pull/60",
            branch="codex/total-9",
            head=HEAD,
            author="ebotiab",
            draft=False,
            created_at=NOW - dt.timedelta(minutes=20),
            updated_at=NOW - dt.timedelta(minutes=5),
            closes=[],
            checks=[Check(name="Backend", state="success"), Check(name="Review", state="failure")],
            findings=["What Codex wrote of its own change"],
        )
        return Snapshot(repo=repo, issues=[], pulls=[pull], truncated=False)

    async def run(self, args: list[str]) -> str:
        self.asked.append(args[1])
        if args[1].endswith("/comments"):
            if self.fails:
                raise GitHubProblem("GitHub is limiting requests for now.")
            verdict = {
                "app": "claude",
                "type": "User",
                "association": "OWNER",
                "created_at": "2026-12-09T14:50:00Z",
                "updated_at": "2026-12-09T14:50:00Z",
                "body": f"<!-- naia:verdict head={HEAD} findings -->\n### Findings\n"
                "- **An empty list crashes the total**: the route answers 500.\n",
            }
            return json.dumps(verdict) + "\n"
        if self.unknown:
            raise GitHubProblem("GitHub is limiting requests for now.")
        return self.opened + "\n"

    def service(self, tmp_path: Path, clock: Clock | None = None) -> OverviewService:
        file = projects_file(tmp_path, '[[project]]\nrepo = "o/r"\n')
        return OverviewService(file, self.fetch, clock=clock or Clock(), run=self.run)


async def test_a_change_codex_wrote_shows_what_claude_found(tmp_path: Path) -> None:
    github = Reviewed()
    task = (await github.service(tmp_path).overview()).projects[0].tasks[0]
    assert (task.review, task.findings) == ("problems", ["An empty list crashes the total"])
    assert github.asked == ["repos/o/r/issues/60", "repos/o/r/issues/60/comments"]


@pytest.mark.parametrize("opened", ["claude", ""], ids=["a Claude session", "the owner"])
async def test_a_change_codex_did_not_write_shows_what_codex_found(
    tmp_path: Path, opened: str
) -> None:
    github = Reviewed(opened)
    task = (await github.service(tmp_path).overview()).projects[0].tasks[0]
    assert task.findings == ["What Codex wrote of its own change"]
    assert github.asked == ["repos/o/r/issues/60"]


async def test_who_opened_a_change_is_asked_once_and_its_verdict_once_per_reading(
    tmp_path: Path,
) -> None:
    github, clock = Reviewed(), Clock()
    service = github.service(tmp_path, clock)
    await service.overview()
    await service.overview()
    assert github.asked == ["repos/o/r/issues/60", "repos/o/r/issues/60/comments"]
    # A later reading asks for the verdict again: a second one may have been written.
    clock.now += dt.timedelta(minutes=1)
    await service.overview()
    assert github.asked[2:] == ["repos/o/r/issues/60/comments"]


async def test_a_verdict_that_cannot_be_read_shows_nothing_of_the_writers(tmp_path: Path) -> None:
    github = Reviewed(fails=True)
    task = (await github.service(tmp_path).overview()).projects[0].tasks[0]
    assert (task.review, task.findings) == ("problems", [])


async def test_a_change_whose_writer_github_will_not_name_shows_nothing_and_is_asked_again(
    tmp_path: Path,
) -> None:
    # What the board read could be Codex's words about its own change.
    github = Reviewed(unknown=True)
    service = github.service(tmp_path)
    task = (await service.overview()).projects[0].tasks[0]
    assert (task.review, task.findings) == ("problems", [])
    github.unknown = False
    task = (await service.overview()).projects[0].tasks[0]
    assert task.findings == ["An empty list crashes the total"]


async def test_without_a_way_to_ask_github_the_board_shows_what_it_read(tmp_path: Path) -> None:
    github = Reviewed()
    file = projects_file(tmp_path, '[[project]]\nrepo = "o/r"\n')
    task = (
        (await OverviewService(file, github.fetch, clock=Clock()).overview()).projects[0].tasks[0]
    )
    assert task.findings == ["What Codex wrote of its own change"]
    assert github.asked == []
