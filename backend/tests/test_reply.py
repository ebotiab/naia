"""The owner answers a session's question: his answer goes on the issue, and the session is told."""

import asyncio
import datetime as dt
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from naia.actions import ActionLog, Told, ToldOutcome
from naia.api.main import create_app
from naia.api.routes import get_action_log, get_overview_service, get_runner, get_sender
from naia.approve import ActionProblem
from naia.github import (
    Check,
    Comment,
    GitHubProblem,
    GitHubTimeout,
    Issue,
    PullRequest,
    Snapshot,
    Unlabeled,
)
from naia.overview import OverviewService
from naia.projects import Project
from naia.questions import seal_of
from naia.reply import compose, pass_comment, reply_to_question, tell_again
from naia.tell import message

NOW = dt.datetime(2026, 12, 10, 10, 0, tzinfo=dt.UTC)
PROJECT = Project(repo="o/r")
SESSION = "cse_015MWtKFqZhGTp9C5jVV6J3M"
QUESTION = f"""<!-- naia:question session={SESSION} -->
### Question
The week can start on Monday or on today. Which do you prefer?

### Options
- It starts on Monday (recommended)
- It starts on today
"""
MARK = "<!-- naia:answer question=41 -->"
DOUBT = "cannot tell whether your answer was written"


class GitHub:
    """Stands in for GitHub: issue #7 of o/r, parked, with a question; it records what is asked."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.labels = ["approved", "parked"]
        self.comments = [self.comment(41, QUESTION, minutes=-30)]
        self.unlabeled: list[Unlabeled] = []
        self.silent = False
        self.refuses = False
        self.answer: str | None = None
        self.next_id = 42
        #: What GitHub says of a comment read by its number.
        self.stored: dict[int, dict[str, Any]] = {}
        #: The repository's open pull requests, and what GitHub does when asked to merge one:
        #: `auto` (takes "merge when ready"), `now` (refuses that, merges at once), or neither.
        self.pulls: list[PullRequest] = []
        self.merges = "auto"
        self.pass_silent = False
        self.pass_refused = False

    @staticmethod
    def comment(number: int, body: str, *, minutes: int, by: str = "OWNER") -> Comment:
        return Comment(
            id=number, body=body, association=by, created_at=NOW + dt.timedelta(minutes=minutes)
        )

    async def fetch(self, repo: str) -> Snapshot:
        issue = Issue(
            number=7,
            title="Show the week",
            url="https://github.com/o/r/issues/7",
            labels=self.labels,
            open=True,
            claimed=True,
            comments=self.comments,
            unlabeled=self.unlabeled,
            updated_at=NOW,
            closed_at=None,
        )
        return Snapshot(repo=repo, issues=[issue], pulls=self.pulls, truncated=False)

    async def run(self, args: list[str]) -> str:
        self.calls.append(args)
        if args[:2] == ["pr", "merge"]:
            if self.merges == "auto" or (self.merges == "now" and "--auto" not in args):
                return ""
            raise GitHubProblem("GitHub answered: the pull request is not mergeable.")
        path = args[1]
        if path == "repos/o/r/issues/14/comments":
            if self.pass_refused:
                raise GitHubProblem("GitHub answered: Resource not accessible.")
            if self.pass_silent:
                raise GitHubTimeout("GitHub did not answer in 20 seconds.")
            number = self.next_id
            self.next_id += 1
            return json.dumps({"id": number, "author_association": "OWNER"})
        if path == "repos/o/r/issues/7/comments":
            if self.refuses:
                raise GitHubProblem("GitHub answered: Resource not accessible.")
            if self.silent:
                raise GitHubTimeout("GitHub did not answer in 20 seconds.")
            if self.answer is not None:
                return self.answer
            number = self.next_id
            self.next_id += 1
            return json.dumps({"id": number, "author_association": "OWNER"})
        if path.startswith("repos/o/r/issues/comments/"):
            number = int(path.rsplit("/", 1)[1])
            if number not in self.stored:
                raise GitHubProblem("GitHub answered: Not Found.")
            return json.dumps(self.stored[number])
        raise AssertionError(f"Unexpected call: {args}")

    def posted(self) -> list[str]:
        """The bodies of the comments NaIA wrote, each sent as plain text."""
        bodies = []
        for call in self.calls:
            if call[1] == "repos/o/r/issues/7/comments":
                assert call[2] == "-f", "His words must be sent as text (-f), never read as a file"
                assert call[3].startswith("body=")
                assert len(call) == 4
                bodies.append(call[3].removeprefix("body="))
        return bodies

    def answered(self, number: int = 42, *, via_app: bool = False, by: str = "OWNER") -> None:
        """His answer to question 41 is on the issue, as GitHub shows it."""
        body = f"{MARK}\n\n**It starts on Monday**"
        self.comments = [*self.comments, self.comment(number, body, minutes=-10, by=by)]
        self.stored[number] = {
            "id": number,
            "body": body,
            "author_association": by,
            "performed_via_github_app": {"slug": "claude"} if via_app else None,
        }


class Session:
    """Stands in for telling the session: it records what it was told."""

    def __init__(
        self, outcome: ToldOutcome = "delivered", problem: ActionProblem | None = None
    ) -> None:
        self.told: list[tuple[int, int, str | None]] = []
        self.kinds: list[str] = []
        self.outcome: ToldOutcome = outcome
        self.problem = problem

    async def tell(self, question: int, comment: int, session: str | None, kind: str) -> Told:
        self.told.append((question, comment, session))
        self.kinds.append(kind)
        if self.problem is not None:
            raise self.problem
        return Told(at=NOW, outcome=self.outcome)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> dt.datetime:
        return self.now


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


async def reply(
    github: GitHub,
    session: Session,
    log: ActionLog,
    *,
    question: int = 41,
    option: str | None = "It starts on Monday",
    text: str = "",
    clock: Clock | None = None,
    seal: str | None = None,
):
    return await reply_to_question(
        PROJECT,
        7,
        question,
        seal or seal_of(QUESTION),
        option,
        text,
        fetch=github.fetch,
        run=github.run,
        tell=session.tell,
        log=log,
        clock=clock or Clock(),
    )


async def again(github: GitHub, session: Session, log: ActionLog):
    return await tell_again(
        PROJECT, 7, fetch=github.fetch, run=github.run, tell=session.tell, log=log, clock=Clock()
    )


def test_an_answer_names_its_question_then_the_option_then_his_words() -> None:
    assert compose(41, "It starts on Monday", "But mark today.") == (
        f"{MARK}\n\n**It starts on Monday**\n\nBut mark today."
    )
    assert compose(41, None, "Neither: start on Sunday.") == f"{MARK}\n\nNeither: start on Sunday."
    assert compose(41, "It starts on today", "") == f"{MARK}\n\n**It starts on today**"


def test_an_option_cannot_notify_anyone_from_his_account() -> None:
    assert compose(41, "Ask @someone and @org/team", "") == (
        f"{MARK}\n\n**Ask @​someone and @​org/team**"
    )


async def test_his_answer_is_written_on_the_issue_and_the_session_is_told(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    replied = await reply(github, session, log, text="But mark today.")
    assert github.posted() == [compose(41, "It starts on Monday", "But mark today.")]
    assert session.told == [(41, 42, SESSION)]
    assert replied.comment == "https://github.com/o/r/issues/7#issuecomment-42"
    assert (replied.told.outcome, replied.told.at) == ("delivered", NOW)
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert (written.code, written.outcome, written.detail) == ("41", "done", {"comment": "42"})
    # The record says that he answered, not what: that is on GitHub.
    assert "Monday" not in written.model_dump_json()


@pytest.mark.parametrize("text", ["@/etc/passwd", "--repo evil/other", "true", "a=b&c=d"])
async def test_whatever_he_writes_is_sent_as_text(log: ActionLog, text: str) -> None:
    github = GitHub()
    await reply(github, Session(), log, option=None, text=text)
    assert github.posted() == [f"{MARK}\n\n{text}"]


async def test_an_answer_the_session_cannot_be_told_of_is_still_his_answer(log: ActionLog) -> None:
    github = GitHub()
    replied = await reply(github, Session(outcome="login"), log)
    assert len(github.posted()) == 1
    assert replied.told.outcome == "login"
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert written.outcome == "done"


async def test_a_tell_that_is_refused_does_not_undo_the_answer(log: ActionLog) -> None:
    github = GitHub()
    replied = await reply(github, Session(problem=ActionProblem(409, "A moment ago.")), log)
    assert len(github.posted()) == 1
    assert replied.told.outcome == "unknown"


def not_parked(github: GitHub) -> None:
    github.labels = ["approved"]


def no_question(github: GitHub) -> None:
    github.comments = [github.comment(40, "Tried three fixes.", minutes=-30)]


def asked_again(github: GitHub) -> None:
    github.comments = [*github.comments, github.comment(45, QUESTION, minutes=-5)]


def already_answered(github: GitHub) -> None:
    github.answered()


def went_on(github: GitHub) -> None:
    github.unlabeled = [Unlabeled(label="parked", at=NOW - dt.timedelta(minutes=5))]


def edited(github: GitHub) -> None:
    body = QUESTION.replace("It starts on Monday", "It starts on Sunday")
    github.comments = [github.comment(41, body, minutes=-30)]


def reworded(github: GitHub) -> None:
    """The same comment, the same options, another question: "yes" would now mean something else."""
    body = QUESTION.replace("Which do you prefer?", "Which do you dislike?")
    github.comments = [github.comment(41, body, minutes=-30)]


def asked_by_someone_else(github: GitHub) -> None:
    github.comments = [github.comment(41, QUESTION, minutes=-30, by="NONE")]


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (not_parked, "not waiting for an answer"),
        (no_question, "not waiting for an answer"),
        (went_on, "not waiting for an answer"),
        (asked_by_someone_else, "not waiting for an answer"),
        (asked_again, "asked something else"),
        (already_answered, "already answered"),
        (edited, "changed since you read it"),
        (reworded, "changed since you read it"),
    ],
)
async def test_what_changed_since_he_read_it_is_refused_and_nothing_is_written(
    log: ActionLog, change: Any, says: str
) -> None:
    github, session = GitHub(), Session()
    change(github)
    with pytest.raises(ActionProblem, match=says) as problem:
        await reply(github, session, log)
    assert problem.value.status == 409
    assert github.posted() == []
    assert session.told == []
    assert log.latest("reply", "o/r", 7) is None


async def test_an_issue_that_is_gone_is_refused(log: ActionLog) -> None:
    github = GitHub()
    with pytest.raises(ActionProblem) as problem:
        await reply_to_question(
            PROJECT,
            8,
            41,
            seal_of(QUESTION),
            None,
            "Yes",
            fetch=github.fetch,
            run=github.run,
            tell=Session().tell,
            log=log,
            clock=Clock(),
        )
    assert problem.value.status == 409
    assert github.posted() == []


async def test_github_not_reading_is_said_before_anything_is_written(log: ActionLog) -> None:
    github = GitHub()

    async def fails(repo: str) -> Snapshot:
        raise GitHubProblem("GitHub is limiting requests for now.")

    with pytest.raises(ActionProblem, match="limiting requests") as problem:
        await reply_to_question(
            PROJECT,
            7,
            41,
            seal_of(QUESTION),
            None,
            "Yes",
            fetch=fails,
            run=github.run,
            tell=Session().tell,
            log=log,
            clock=Clock(),
        )
    assert problem.value.status == 502
    assert github.posted() == []


async def test_two_presses_write_one_answer(log: ActionLog) -> None:
    github, session, clock = GitHub(), Session(), Clock()
    await reply(github, session, log, clock=clock)
    clock.now += dt.timedelta(seconds=30)
    # GitHub may not show the first one yet: the record does.
    with pytest.raises(ActionProblem, match="already answered") as problem:
        await reply(github, session, log, clock=clock)
    assert problem.value.status == 409
    assert len(github.posted()) == 1
    assert len(session.told) == 1


async def test_an_answer_still_being_sent_is_not_sent_again(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    log.start("reply", "o/r", 7, "41", NOW - dt.timedelta(seconds=30))
    with pytest.raises(ActionProblem, match="a moment ago"):
        await reply(github, session, log)
    assert github.posted() == []


async def test_after_a_refusal_he_can_answer_again_at_once(log: ActionLog) -> None:
    github, session, clock = GitHub(), Session(), Clock()
    github.refuses = True
    with pytest.raises(ActionProblem, match="did not take your answer") as problem:
        await reply(github, session, log, clock=clock)
    assert problem.value.status == 502
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert written.outcome == "failed"
    assert session.told == []
    github.refuses = False
    clock.now += dt.timedelta(seconds=5)
    await reply(github, session, log, clock=clock)
    assert len(session.told) == 1


async def test_github_not_answering_is_a_doubt_and_the_session_is_not_told(log: ActionLog) -> None:
    github, session, clock = GitHub(), Session(), Clock()
    github.silent = True
    with pytest.raises(ActionProblem, match=DOUBT) as problem:
        await reply(github, session, log, clock=clock)
    assert problem.value.status == 502
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert written.outcome == "unknown"
    assert session.told == []
    # A doubt is not sent again by a second press a moment later.
    clock.now += dt.timedelta(seconds=30)
    with pytest.raises(ActionProblem, match="a moment ago"):
        await reply(github, session, log, clock=clock)
    assert len(github.posted()) == 1


@pytest.mark.parametrize("answer", ["", "[]", '{"id": "42"}', '{"id": true}', '{"id": 0}', "null"])
async def test_an_answer_of_githubs_that_names_no_comment_is_a_doubt(
    log: ActionLog, answer: str
) -> None:
    github, session = GitHub(), Session()
    github.answer = answer
    with pytest.raises(ActionProblem, match=DOUBT):
        await reply(github, session, log)
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert written.outcome == "unknown"
    assert session.told == []


# Telling the session again.


async def test_telling_again_checks_that_the_answer_is_his_and_tells_the_session(
    log: ActionLog,
) -> None:
    github, session = GitHub(), Session()
    github.answered()
    told = await again(github, session, log)
    assert github.calls == [["api", "repos/o/r/issues/comments/42"]]
    assert session.told == [(41, 42, SESSION)]
    assert told.outcome == "delivered"


async def test_an_answer_a_session_wrote_for_him_is_not_his(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    github.answered(via_app=True)
    with pytest.raises(ActionProblem, match="not written by you") as problem:
        await again(github, session, log)
    assert problem.value.status == 409
    assert session.told == []


async def test_an_answer_whose_text_changed_is_not_his_answer(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    github.answered()
    github.stored[42]["body"] = "Something else"
    with pytest.raises(ActionProblem, match="not written by you"):
        await again(github, session, log)
    assert session.told == []


@pytest.mark.parametrize("stored", ["[]", "null", "not json"])
async def test_a_comment_github_describes_oddly_is_not_his_answer(
    log: ActionLog, stored: str
) -> None:
    github, session = GitHub(), Session()
    github.answered()

    async def run(args: list[str]) -> str:
        return stored

    with pytest.raises(ActionProblem, match="not written by you"):
        await tell_again(
            PROJECT, 7, fetch=github.fetch, run=run, tell=session.tell, log=log, clock=Clock()
        )
    assert session.told == []


async def test_telling_again_uses_the_record_while_github_does_not_show_the_answer_yet(
    log: ActionLog,
) -> None:
    github, session = GitHub(), Session()
    await reply(github, session, log)
    github.stored[42] = {
        "id": 42,
        "body": compose(41, "It starts on Monday", ""),
        "author_association": "OWNER",
        "performed_via_github_app": None,
    }
    await again(github, session, log)
    assert session.told == [(41, 42, SESSION), (41, 42, SESSION)]


@pytest.mark.parametrize("change", [not_parked, no_question, went_on])
async def test_there_is_nobody_to_tell_when_the_task_does_not_wait(
    log: ActionLog, change: Any
) -> None:
    github, session = GitHub(), Session()
    github.answered()
    change(github)
    with pytest.raises(ActionProblem) as problem:
        await again(github, session, log)
    assert problem.value.status == 409
    assert session.told == []


async def test_a_question_he_has_not_answered_has_nothing_to_tell(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    with pytest.raises(ActionProblem, match="no answer of yours") as problem:
        await again(github, session, log)
    assert problem.value.status == 409
    assert github.calls == []


async def test_a_double_press_on_telling_again_is_said(log: ActionLog) -> None:
    github = GitHub()
    github.answered()
    with pytest.raises(ActionProblem, match="A moment ago"):
        await again(github, Session(problem=ActionProblem(409, "A moment ago.")), log)


# The routes.


class Cli:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    async def send(self, session: str, text: str) -> str:
        self.sent.append((session, text))
        return '{"ok": true}'


class World:
    def __init__(self, tmp_path: Path) -> None:
        self.github = GitHub()
        self.cli = Cli()
        self.log = ActionLog(tmp_path / "naia.db")
        projects = tmp_path / "projects.toml"
        projects.write_text('[[project]]\nrepo = "o/r"\n', encoding="utf-8")
        self.service = OverviewService(
            projects, fetch=self.github.fetch, clock=lambda: NOW, log=self.log
        )
        self.app = create_app()
        self.app.dependency_overrides[get_overview_service] = lambda: self.service
        self.app.dependency_overrides[get_action_log] = lambda: self.log
        self.app.dependency_overrides[get_runner] = lambda: self.github.run
        self.app.dependency_overrides[get_sender] = lambda: self.cli.send

    def http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app),
            base_url="http://localhost",
            headers={"X-NaIA-Token": self.app.state.owner_token},
        )


BODY = {
    "repo": "o/r",
    "issue": 7,
    "question": 41,
    "seal": seal_of(QUESTION),
    "option": "It starts on Monday",
    "text": "",
}


async def test_the_route_answers_with_where_the_answer_is_and_what_the_session_was_told(
    tmp_path: Path,
) -> None:
    world = World(tmp_path)
    async with world.http() as client:
        answer = await client.post("/api/reply", json=BODY)
    assert answer.status_code == 200
    assert answer.json() == {
        "comment": "https://github.com/o/r/issues/7#issuecomment-42",
        "told": {"at": "2026-12-10T10:00:00Z", "outcome": "delivered"},
    }
    assert world.cli.sent == [(SESSION, message(7, 42))]


async def test_after_an_answer_the_board_is_read_again(tmp_path: Path) -> None:
    world = World(tmp_path)
    async with world.http() as client:
        await client.get("/api/overview")
        await client.post("/api/reply", json=BODY)
        overview = (await client.get("/api/overview")).json()
    task = overview["projects"][0]["tasks"][0]
    # GitHub does not show the answer yet; NaIA's record does, and the session was told.
    assert (task["state"], task["reason"]) == ("in_progress", None)
    assert task["told"]["outcome"] == "delivered"


@pytest.mark.parametrize(
    "change",
    [
        {"option": None, "text": ""},
        {"option": None, "text": "   "},
        {"text": "a\x00b"},
        {"option": "x" * 121},
        {"option": ""},
        {"question": 0},
        {"seal": "not a seal"},
        {"seal": ""},
        {"issue": 0},
        {"repo": "not a repo"},
        {"text": "x" * 10_001},
        {"head": "main"},
        {"head": "A" * 40},
        {"head": "a" * 39},
    ],
)
async def test_an_answer_that_is_not_one_is_refused_before_anything_is_read(
    tmp_path: Path, change: dict[str, Any]
) -> None:
    world = World(tmp_path)
    async with world.http() as client:
        answer = await client.post("/api/reply", json=BODY | change)
    assert answer.status_code == 422
    assert world.github.calls == []
    assert world.cli.sent == []


async def test_a_repository_that_is_not_his_is_not_answered(tmp_path: Path) -> None:
    world = World(tmp_path)
    async with world.http() as client:
        answer = await client.post("/api/reply", json=BODY | {"repo": "o/other"})
        told = await client.post("/api/tell", json={"repo": "o/other", "issue": 7})
    assert (answer.status_code, told.status_code) == (404, 404)
    assert world.github.calls == []


async def test_a_refusal_reaches_the_visor_as_one_sentence(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.github.answered()
    async with world.http() as client:
        answer = await client.post("/api/reply", json=BODY)
    assert answer.status_code == 409
    assert "already answered" in answer.json()["detail"]


async def test_the_tell_route_tells_the_session_again(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.github.answered()
    async with world.http() as client:
        answer = await client.post("/api/tell", json={"repo": "o/r", "issue": 7})
    assert answer.status_code == 200
    assert answer.json() == {"at": "2026-12-10T10:00:00Z", "outcome": "delivered"}
    assert world.cli.sent == [(SESSION, message(7, 42))]


@pytest.mark.parametrize(
    ("path", "body"), [("/api/reply", BODY), ("/api/tell", {"repo": "o/r", "issue": 7})]
)
@pytest.mark.parametrize(
    "headers",
    [
        {"X-NaIA-Token": ""},
        {"X-NaIA-Token": "wrong"},
        {"Origin": "https://evil.example"},
    ],
)
async def test_only_the_visor_may_answer_or_tell(
    tmp_path: Path, path: str, body: dict[str, Any], headers: dict[str, str]
) -> None:
    world = World(tmp_path)
    world.github.answered()
    async with world.http() as client:
        answer = await client.post(path, json=body, headers=headers)
    assert answer.status_code == 403
    assert world.github.calls == []
    assert world.cli.sent == []


async def test_something_nobody_foresaw_while_writing_is_a_doubt_not_a_line_left_open(
    log: ActionLog,
) -> None:
    github, session = GitHub(), Session()

    async def breaks(args: list[str]) -> str:
        raise RuntimeError("boom")

    with pytest.raises(ActionProblem, match=DOUBT):
        await reply_to_question(
            PROJECT,
            7,
            41,
            seal_of(QUESTION),
            None,
            "Yes",
            fetch=github.fetch,
            run=breaks,
            tell=session.tell,
            log=log,
            clock=Clock(),
        )
    written = log.latest("reply", "o/r", 7)
    assert written is not None
    assert written.outcome == "unknown"
    assert session.told == []


async def test_telling_again_says_when_github_cannot_be_read(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    github.answered()
    del github.stored[42]
    with pytest.raises(ActionProblem, match="Not Found") as problem:
        await again(github, session, log)
    assert problem.value.status == 502
    assert session.told == []


async def test_a_reworded_question_is_refused_even_for_his_own_words(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    reworded(github)
    with pytest.raises(ActionProblem, match="changed since you read it"):
        await reply(github, session, log, option=None, text="Yes")
    assert github.posted() == []


async def test_presses_at_the_same_moment_write_one_answer(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    results = await asyncio.gather(
        *(reply(github, session, log) for _ in range(3)), return_exceptions=True
    )
    assert len(github.posted()) == 1
    assert len(session.told) == 1
    assert sum(isinstance(result, ActionProblem) for result in results) == 2


# An answer mark a session wrote with his login is not his answer.


async def test_an_answer_a_session_wrote_does_not_keep_him_from_answering(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    github.answered(via_app=True)
    github.next_id = 43
    replied = await reply(github, session, log)
    assert github.posted() == [compose(41, "It starts on Monday", "")]
    assert session.told == [(41, 43, SESSION)]
    assert replied.comment.endswith("#issuecomment-43")


async def test_an_answer_naia_cannot_check_is_taken_as_his(log: ActionLog) -> None:
    # GitHub lists an answer and will not show it: better to refuse than to answer twice.
    github, session = GitHub(), Session()
    github.answered()
    del github.stored[42]
    with pytest.raises(ActionProblem, match="already answered"):
        await reply(github, session, log)
    assert github.posted() == []


async def test_telling_again_names_the_answer_naia_wrote_not_another_on_the_issue(
    log: ActionLog,
) -> None:
    github, session = GitHub(), Session()
    github.answered(via_app=True)
    github.next_id = 43
    await reply(github, session, log)
    github.stored[43] = {
        "id": 43,
        "body": compose(41, "It starts on Monday", ""),
        "author_association": "OWNER",
        "performed_via_github_app": None,
    }
    github.calls.clear()
    await again(github, session, log)
    assert github.calls == [["api", "repos/o/r/issues/comments/43"]]
    assert session.told[-1] == (41, 43, SESSION)


# A plan is answered like a question, with two answers NaIA words itself: approve, or change.

PLAN = f"""<!-- naia:plan session={SESSION} -->
### Plan
Each workout gets a "Share" button.

### Steps
- Keep which workouts are shared
- Add the button
"""


def planned() -> GitHub:
    github = GitHub()
    github.comments = [github.comment(41, PLAN, minutes=-30)]
    return github


async def answer_plan(
    github: GitHub, session: Session, log: ActionLog, *, approve: bool, text: str = ""
):
    return await reply_to_question(
        PROJECT,
        7,
        41,
        seal_of(PLAN),
        None,
        text,
        approve=approve,
        fetch=github.fetch,
        run=github.run,
        tell=session.tell,
        log=log,
        clock=Clock(),
    )


APPROVED_MARK = "<!-- naia:answer question=41 approved -->"


def test_an_approval_is_said_in_the_mark_and_again_in_words_for_a_reader() -> None:
    assert compose(41, None, "", approve=True) == f"{APPROVED_MARK}\n\n**Approved**"
    assert compose(41, None, "Keep it small.", approve=True) == (
        f"{APPROVED_MARK}\n\n**Approved**\n\nKeep it small."
    )


@pytest.mark.parametrize(
    "forged",
    [
        compose(41, None, "**Approved**"),
        compose(41, None, "approved"),
        compose(41, None, APPROVED_MARK),
        compose(41, "Approved", ""),
        compose(41, "approved -->", "Go ahead"),
    ],
    ids=[
        "his bold words",
        "his plain word",
        "his copy of the mark",
        "an option",
        "an option like the mark",
    ],
)
def test_nothing_he_or_a_session_wrote_can_pass_for_naias_approval(forged: str) -> None:
    # The approval is the word in the first line, which NaIA alone writes: his words and a
    # question's option always come after it.
    assert forged.splitlines()[0] == MARK
    assert forged.splitlines()[0] != compose(41, None, "", approve=True).splitlines()[0]


async def test_approving_a_plan_writes_approved_and_tells_the_session(log: ActionLog) -> None:
    github, session = planned(), Session()
    await answer_plan(github, session, log, approve=True)
    assert github.posted() == [f"{APPROVED_MARK}\n\n**Approved**"]
    assert session.told == [(41, 42, SESSION)]
    assert session.kinds == ["plan"]


async def test_asking_for_changes_to_a_plan_writes_his_words_and_no_approval(
    log: ActionLog,
) -> None:
    github, session = planned(), Session()
    await answer_plan(github, session, log, approve=False, text="Make the link expire.")
    assert github.posted() == [f"{MARK}\n\nMake the link expire."]
    assert "Approved" not in github.posted()[0]


async def test_changes_whose_words_say_approved_are_still_changes(log: ActionLog) -> None:
    github, session = planned(), Session()
    await answer_plan(github, session, log, approve=False, text="**Approved**")
    assert github.posted() == [f"{MARK}\n\n**Approved**"]
    assert "approved -->" not in github.posted()[0]


async def test_a_questions_session_is_told_as_a_question(log: ActionLog) -> None:
    github, session = GitHub(), Session()
    await reply(github, session, log)
    assert session.kinds == ["question"]


async def test_telling_again_about_an_approved_plan_finds_his_approval(log: ActionLog) -> None:
    github, session = planned(), Session()
    body = f"{APPROVED_MARK}\n\n**Approved**"
    github.comments = [*github.comments, github.comment(42, body, minutes=-10)]
    github.stored[42] = {
        "id": 42,
        "body": body,
        "author_association": "OWNER",
        "performed_via_github_app": None,
    }
    await again(github, session, log)
    assert session.told == [(41, 42, SESSION)]
    assert session.kinds == ["plan"]


async def test_a_plan_takes_no_option_and_a_question_no_approval(log: ActionLog) -> None:
    github, session = planned(), Session()
    with pytest.raises(ActionProblem, match="changed since you read it") as problem:
        await reply_to_question(
            PROJECT,
            7,
            41,
            seal_of(PLAN),
            "Keep which workouts are shared",
            "",
            fetch=github.fetch,
            run=github.run,
            tell=session.tell,
            log=log,
            clock=Clock(),
        )
    assert problem.value.status == 409
    asking = GitHub()
    with pytest.raises(ActionProblem, match="not a plan") as other:
        await reply_to_question(
            PROJECT,
            7,
            41,
            seal_of(QUESTION),
            None,
            "",
            approve=True,
            fetch=asking.fetch,
            run=asking.run,
            tell=session.tell,
            log=log,
            clock=Clock(),
        )
    assert other.value.status == 409
    assert github.posted() == asking.posted() == []
    assert session.told == []


async def test_a_plan_changes_wanted_with_no_words_is_refused(log: ActionLog) -> None:
    github, session = planned(), Session()
    with pytest.raises(ActionProblem, match="what to change") as problem:
        await answer_plan(github, session, log, approve=False, text="")
    assert problem.value.status == 409
    assert github.posted() == []


async def test_the_route_approves_a_plan(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.github.comments = [world.github.comment(41, PLAN, minutes=-30)]
    body = {"repo": "o/r", "issue": 7, "question": 41, "seal": seal_of(PLAN), "approve": True}
    async with world.http() as client:
        answer = await client.post("/api/reply", json=body)
    assert answer.status_code == 200
    assert world.github.posted() == [f"{APPROVED_MARK}\n\n**Approved**"]


async def test_the_route_refuses_an_answer_that_says_nothing_at_all(tmp_path: Path) -> None:
    world = World(tmp_path)
    body = {"repo": "o/r", "issue": 7, "question": 41, "seal": seal_of(QUESTION), "approve": False}
    async with world.http() as client:
        answer = await client.post("/api/reply", json=body)
    assert answer.status_code == 422
    assert world.github.calls == []


REVIEW = f"""<!-- naia:review session={SESSION} -->
### Review
The reviewer still objects to one thing after three tries.

### What I think
The list is never empty there.
"""
HEAD = "a" * 40
PASS = f"<!-- naia:pass head={HEAD} -->\nPassed by the owner in NaIA: merge it as it is."
MERGE = ["pr", "merge", "14", "--repo", "o/r", "--squash"]
PINNED = ["--match-head-commit", HEAD]


def reviewed(review: str = "failure") -> GitHub:
    """Issue #7 parked on a review question, with its pull request #14 at HEAD."""
    github = GitHub()
    github.comments = [github.comment(41, REVIEW, minutes=-30)]
    github.pulls = [
        PullRequest(
            number=14,
            title="Show the week",
            url="https://github.com/o/r/pull/14",
            branch="claude/week-7",
            head=HEAD,
            author="ebotiab",
            draft=False,
            created_at=NOW,
            updated_at=NOW,
            closes=[7],
            checks=[Check(name="Backend", state="success"), Check(name="Review", state=review)],  # type: ignore[arg-type]
        )
    ]
    return github


async def answer_review(
    github: GitHub,
    session: Session,
    log: ActionLog,
    *,
    approve: bool = True,
    text: str = "",
    head: str | None = HEAD,
    clock: Clock | None = None,
):
    return await reply_to_question(
        PROJECT,
        7,
        41,
        seal_of(REVIEW),
        None,
        text,
        approve=approve,
        head=head,
        fetch=github.fetch,
        run=github.run,
        tell=session.tell,
        log=log,
        clock=clock or Clock(),
    )


def passes(github: GitHub) -> list[str]:
    """The bodies of the comments NaIA wrote on the pull request, each sent as plain text."""
    bodies = []
    for call in github.calls:
        if call[1] == "repos/o/r/issues/14/comments":
            assert call[2] == "-f"
            assert len(call) == 4
            bodies.append(call[3].removeprefix("body="))
    return bodies


def merges(github: GitHub) -> list[list[str]]:
    return [call for call in github.calls if call[:2] == ["pr", "merge"]]


def test_a_pass_names_the_commit_in_its_first_line() -> None:
    assert pass_comment(HEAD) == PASS


async def test_merge_it_as_it_is_passes_the_commit_merges_answers_and_tells(
    log: ActionLog,
) -> None:
    github, session = reviewed(), Session()
    await answer_review(github, session, log)
    assert passes(github) == [PASS]
    assert merges(github) == [[*MERGE, "--auto", *PINNED]]
    assert github.posted() == [f"{APPROVED_MARK}\n\n**Passed: merge it as it is**"]
    # In that order: the pass, the merge, his answer; the session is told last.
    wrote = [call[1] for call in github.calls if call[0] == "pr" or call[1].endswith("/comments")]
    assert wrote == ["repos/o/r/issues/14/comments", "merge", "repos/o/r/issues/7/comments"]
    assert (session.told, session.kinds) == ([(41, 43, SESSION)], ["review"])
    done = log.latest("pass", "o/r", 14)
    assert done is not None
    assert (done.code, done.outcome, done.detail["comment"]) == (HEAD, "done", "42")


async def test_what_to_do_instead_is_his_words_and_passes_nothing(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    await answer_review(github, session, log, approve=False, text="Fix it as it says.")
    assert github.posted() == [f"{MARK}\n\nFix it as it says."]
    assert (passes(github), merges(github)) == ([], [])
    assert log.latest("pass", "o/r", 14) is None
    assert session.kinds == ["review"]


async def test_a_review_answered_with_nothing_is_refused(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    with pytest.raises(ActionProblem, match="Say what to do") as problem:
        await answer_review(github, session, log, approve=False)
    assert problem.value.status == 409
    assert github.posted() == passes(github) == []


def moved_on(github: GitHub) -> None:
    github.pulls = [github.pulls[0].model_copy(update={"head": "b" * 40})]


def no_pull(github: GitHub) -> None:
    github.pulls = []


@pytest.mark.parametrize(
    ("change", "head", "says"),
    [
        (moved_on, HEAD, "updated after you looked"),
        (no_pull, HEAD, "no change to merge"),
        (lambda github: None, None, "Look at the change again"),
    ],
    ids=["a new commit", "no pull request", "no commit named"],
)
async def test_a_pass_of_something_he_did_not_see_is_refused_and_nothing_is_written(
    log: ActionLog, change: Any, head: str | None, says: str
) -> None:
    github, session = reviewed(), Session()
    change(github)
    with pytest.raises(ActionProblem, match=says) as problem:
        await answer_review(github, session, log, head=head)
    assert problem.value.status == 409
    assert github.posted() == passes(github) == merges(github) == []
    assert session.told == []
    assert log.latest("pass", "o/r", 14) is None


async def test_a_change_the_reviewer_passed_meanwhile_is_merged_without_a_pass(
    log: ActionLog,
) -> None:
    github, session = reviewed("success"), Session()
    await answer_review(github, session, log)
    assert passes(github) == []
    assert len(merges(github)) == 1
    assert len(github.posted()) == 1


async def test_when_github_merges_at_once_it_is_asked_to(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    github.merges = "now"
    await answer_review(github, session, log)
    assert merges(github) == [[*MERGE, "--auto", *PINNED], [*MERGE, *PINNED]]
    assert len(github.posted()) == 1


async def test_a_merge_github_refuses_keeps_the_pass_and_writes_it_once(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    github.merges = "never"
    with pytest.raises(ActionProblem, match="did not merge") as problem:
        await answer_review(github, session, log)
    assert problem.value.status == 502
    assert (passes(github), github.posted(), session.told) == ([PASS], [], [])
    failed = log.latest("pass", "o/r", 14)
    assert failed is not None
    assert (failed.outcome, failed.detail["comment"]) == ("failed", "42")

    # He presses again: the pass is there, only the merge and the answer are missing.
    github.merges = "auto"
    await answer_review(github, session, log)
    assert passes(github) == [PASS]
    assert len(github.posted()) == 1
    assert len(session.told) == 1


async def test_a_pass_github_refuses_merges_nothing(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    github.pass_refused = True
    with pytest.raises(ActionProblem, match="did not take your pass") as problem:
        await answer_review(github, session, log)
    assert problem.value.status == 502
    assert (merges(github), github.posted(), session.told) == ([], [], [])
    refused = log.latest("pass", "o/r", 14)
    assert refused is not None
    assert refused.outcome == "failed"


async def test_a_pass_in_doubt_is_not_written_again_at_once(log: ActionLog) -> None:
    github, session, clock = reviewed(), Session(), Clock()
    github.pass_silent = True
    with pytest.raises(ActionProblem, match="cannot tell whether") as problem:
        await answer_review(github, session, log, clock=clock)
    assert problem.value.status == 502
    assert merges(github) == []
    github.pass_silent = False
    with pytest.raises(ActionProblem, match="a moment ago") as again_:
        await answer_review(github, session, log, clock=clock)
    assert again_.value.status == 409
    assert len(passes(github)) == 1
    # Later it is his to try again: a second pass of the same commit changes nothing.
    clock.now += dt.timedelta(minutes=3)
    await answer_review(github, session, log, clock=clock)
    assert len(passes(github)) == 2
    assert len(github.posted()) == 1


async def test_two_presses_at_the_same_moment_pass_once(log: ActionLog) -> None:
    github, session = reviewed(), Session()
    results = await asyncio.gather(
        answer_review(github, session, log),
        answer_review(github, session, log),
        return_exceptions=True,
    )
    assert sum(isinstance(result, ActionProblem) for result in results) == 1
    assert (len(passes(github)), len(merges(github)), len(github.posted())) == (1, 1, 1)


async def test_a_pass_of_another_commit_earlier_does_not_count_for_this_one(
    log: ActionLog,
) -> None:
    github, session = reviewed(), Session()
    earlier = log.start("pass", "o/r", 14, "b" * 40, NOW - dt.timedelta(hours=1))
    log.finish(earlier, "done", {"comment": "30"}, NOW - dt.timedelta(hours=1))
    await answer_review(github, session, log)
    assert passes(github) == [PASS]


def test_a_reviews_session_is_sent_to_its_skill() -> None:
    told = message(7, 43, "review")
    assert "issue #7" in told
    assert "comment 43" in told
    assert "get-it-reviewed" in told


async def test_the_route_passes_the_commit_the_visor_showed(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.github.comments = [world.github.comment(41, REVIEW, minutes=-30)]
    world.github.pulls = reviewed().pulls
    body = BODY | {"option": None, "approve": True, "seal": seal_of(REVIEW), "head": "b" * 40}
    async with world.http() as client:
        moved = await client.post("/api/reply", json=body)
        passed = await client.post("/api/reply", json=body | {"head": HEAD})
    assert moved.status_code == 409
    assert "updated after you looked" in moved.json()["detail"]
    assert passed.status_code == 200
    assert passes(world.github) == [PASS]


async def test_an_answer_github_refuses_after_the_merge_is_written_on_the_next_press(
    log: ActionLog,
) -> None:
    github, session = reviewed(), Session()
    github.refuses = True
    with pytest.raises(ActionProblem, match="did not take your answer"):
        await answer_review(github, session, log)
    assert (len(passes(github)), len(merges(github)), session.told) == (1, 1, [])
    # The change is passed and its merge asked for: only his answer is missing.
    github.refuses = False
    await answer_review(github, session, log)
    # Two tries at his answer (the first refused), and still one pass and one merge.
    assert (len(passes(github)), len(merges(github)), len(github.posted())) == (1, 1, 2)
    assert len(session.told) == 1


async def test_a_merge_refused_for_a_change_the_reviewer_passed_claims_no_pass(
    log: ActionLog,
) -> None:
    github, session = reviewed("success"), Session()
    github.merges = "never"
    with pytest.raises(ActionProblem, match="did not merge") as problem:
        await answer_review(github, session, log)
    assert "Your pass is written" not in problem.value.message
    assert passes(github) == []


@pytest.mark.parametrize("printed", ["{}", "not json", json.dumps({"id": "42"})])
async def test_a_pass_github_does_not_name_is_a_doubt(log: ActionLog, printed: str) -> None:
    github, session = reviewed(), Session()
    real = github.run

    async def run(args: list[str]) -> str:
        if args[1] == "repos/o/r/issues/14/comments":
            github.calls.append(args)
            return printed
        return await real(args)

    with pytest.raises(ActionProblem, match="cannot tell whether your pass") as problem:
        await reply_to_question(
            PROJECT, 7, 41, seal_of(REVIEW), None, "", approve=True, head=HEAD,
            fetch=github.fetch, run=run, tell=session.tell, log=log, clock=Clock(),
        )  # fmt: skip
    assert problem.value.status == 502
    assert (merges(github), github.posted()) == ([], [])
    doubt = log.latest("pass", "o/r", 14)
    assert doubt is not None
    assert doubt.outcome == "unknown"


@pytest.mark.parametrize(("breaks_at", "outcome"), [("pass", "unknown"), ("merge", "failed")])
async def test_something_nobody_foresaw_while_passing_leaves_no_line_open(
    log: ActionLog, breaks_at: str, outcome: str
) -> None:
    github, session = reviewed(), Session()
    real = github.run

    async def run(args: list[str]) -> str:
        passing = args[1] == "repos/o/r/issues/14/comments"
        if (breaks_at == "pass" and passing) or (breaks_at == "merge" and args[0] == "pr"):
            raise RuntimeError("boom")
        return await real(args)

    with pytest.raises((ActionProblem, RuntimeError)):
        await reply_to_question(
            PROJECT, 7, 41, seal_of(REVIEW), None, "", approve=True, head=HEAD,
            fetch=github.fetch, run=run, tell=session.tell, log=log, clock=Clock(),
        )  # fmt: skip
    left = log.latest("pass", "o/r", 14)
    assert left is not None
    assert left.outcome == outcome
    assert (github.posted(), session.told) == ([], [])
