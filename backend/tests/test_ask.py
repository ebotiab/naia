"""The owner says what he wants in his own words: NaIA makes a task of it and starts a session."""

import datetime as dt
import json
from pathlib import Path

import httpx
import pytest

from naia.actions import ActionLog, Launched
from naia.api.main import create_app
from naia.api.routes import (
    get_fire_client,
    get_overview_service,
    get_runner,
    get_secret_reader,
)
from naia.approve import ActionProblem
from naia.ask import ask_claude
from naia.github import GitHubProblem, GitHubTimeout, Snapshot
from naia.overview import OverviewService
from naia.projects import ClaudeRoutine, Labels, Project

NOW = dt.datetime(2026, 12, 10, 10, 0, tzinfo=dt.UTC)
PROJECT = Project(repo="o/r", claude=ClaudeRoutine(keychain="naia-test"))
WORDS = (
    "Show the week on the first screen.\n\nI want to see what is planned without opening the board."
)
SESSION_URL = "https://claude.ai/code/session_01"


class GitHub:
    """Stands in for the GitHub CLI: it records what was asked and answers like the API."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.labels = {"approved", "request"}
        self.refuses_issues = False
        #: GitHub makes the issue and the answer never arrives.
        self.silent = False
        #: GitHub makes the issue without its labels (no right to label).
        self.drops_labels = False
        self.answer: str | None = None
        self.next_number = 31

    async def run(self, args: list[str]) -> str:
        self.calls.append(args)
        path = args[1]
        if path.startswith("repos/o/r/labels/"):
            if path.removeprefix("repos/o/r/labels/") not in self.labels:
                raise GitHubProblem("GitHub answered: Not Found.")
            return "{}"
        if path == "repos/o/r/labels":
            self.labels.add(self.fields(args)["name"])
            return "{}"
        if path == "repos/o/r/issues":
            if self.refuses_issues:
                raise GitHubProblem("GitHub answered: Issues are disabled for this repository.")
            if self.answer is not None:
                return self.answer
            number = self.next_number
            self.next_number += 1
            if self.silent:
                raise GitHubTimeout("GitHub did not answer in 20 seconds.")
            names = [] if self.drops_labels else self.fields(args)["labels[]"].split(",")
            return json.dumps(
                {
                    "number": number,
                    "html_url": f"https://github.com/o/r/issues/{number}",
                    "labels": [{"name": name} for name in names],
                }
            )
        raise AssertionError(f"Unexpected call: {args}")

    @staticmethod
    def fields(args: list[str]) -> dict[str, str]:
        """The `-f name=value` pairs of a call; a name given twice keeps every value, comma-joined."""
        found: dict[str, str] = {}
        for flag, pair in zip(args[2::2], args[3::2], strict=True):
            assert flag == "-f", (
                f"{flag}: a field must be sent as it is written (-f), never read as a file or a number"
            )
            name, _, value = pair.partition("=")
            found[name] = f"{found[name]},{value}" if name in found else value
        return found

    def issues_made(self) -> list[dict[str, str]]:
        return [self.fields(call) for call in self.calls if call[1] == "repos/o/r/issues"]


class Claude:
    """Stands in for starting a session: it records the issues it was fired on."""

    def __init__(self, problem: ActionProblem | None = None) -> None:
        self.fired: list[int] = []
        self.problem = problem

    async def fire(self, issue: int) -> Launched:
        self.fired.append(issue)
        if self.problem is not None:
            raise self.problem
        return Launched(at=NOW, session_url=SESSION_URL, outcome="done")


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> dt.datetime:
        return self.now


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


async def ask(
    github: GitHub,
    claude: Claude,
    log: ActionLog,
    text: str = WORDS,
    project: Project = PROJECT,
    clock: Clock | None = None,
):
    return await ask_claude(
        project, text, run=github.run, fire=claude.fire, log=log, clock=clock or Clock()
    )


async def test_his_words_become_an_approved_task_and_a_session_starts_on_it(
    log: ActionLog,
) -> None:
    github, claude = GitHub(), Claude()
    asked = await ask(github, claude, log)
    assert github.issues_made() == [
        {
            "title": "Show the week on the first screen.",
            # His words, whole and unchanged: the session reads them from the issue.
            "body": WORDS,
            # He asked for it himself: that is his approval. `request` tells the session these
            # are his own words, to be turned into a proper task before any code.
            "labels[]": "approved,request",
        }
    ]
    assert (asked.issue.number, asked.issue.url) == (31, "https://github.com/o/r/issues/31")
    assert claude.fired == [31]
    assert asked.launched is not None
    assert asked.launched.session_url == SESSION_URL
    assert asked.problem is None
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert (written.outcome, written.detail["issue"]) == ("done", "31")
    # The record says that he asked and what came of it, not what he wrote: that is on GitHub.
    assert "week" not in written.model_dump_json()


@pytest.mark.parametrize(
    ("text", "title"),
    [
        ("\n\n  Fix the   board\ton phones  \nIt overflows.", "Fix the board on phones"),
        ("word " * 40, ("word " * 16).strip()[:79] + "…"),
        ("x" * 200, "x" * 79 + "…"),
    ],
)
async def test_the_title_is_his_first_line_kept_short(
    log: ActionLog, text: str, title: str
) -> None:
    github = GitHub()
    await ask(github, Claude(), log, text)
    made = github.issues_made()[0]
    assert made["title"] == title
    assert len(made["title"]) <= 80
    assert made["body"] == text


@pytest.mark.parametrize("text", ["@/etc/passwd", "--repo evil/other", "true", "42", "a=b&c=d"])
async def test_whatever_he_writes_is_sent_as_text(log: ActionLog, text: str) -> None:
    # `gh api -F` would read "@file" from disk and turn "true" into a boolean: `-f` sends text.
    github = GitHub()
    await ask(github, Claude(), log, text)
    assert github.issues_made()[0]["body"] == text
    assert github.issues_made()[0]["title"] == text


async def test_a_project_with_its_own_label_names_gets_those(log: ActionLog) -> None:
    project = PROJECT.model_copy(update={"labels": Labels(approved="listo", request="petición")})
    github = GitHub()
    github.labels = {"listo", "petici%C3%B3n"}
    await ask(github, Claude(), log, project=project)
    assert github.issues_made()[0]["labels[]"] == "listo,petición"


async def test_a_project_with_no_routine_takes_no_request(log: ActionLog) -> None:
    github, claude = GitHub(), Claude()
    with pytest.raises(ActionProblem) as problem:
        await ask(github, claude, log, project=Project(repo="o/r"))
    assert problem.value.status == 409
    assert github.calls == []
    assert claude.fired == []
    assert log.latest("ask", "o/r", 0) is None


async def test_a_label_the_repository_lacks_is_made_first(log: ActionLog) -> None:
    github = GitHub()
    github.labels = {"approved"}
    await ask(github, Claude(), log)
    assert "request" in github.labels
    made = next(call for call in github.calls if call[1] == "repos/o/r/labels")
    assert github.fields(made)["name"] == "request"


async def test_a_label_that_cannot_be_made_does_not_stop_the_request(log: ActionLog) -> None:
    github = GitHub()
    github.labels = set()
    real = github.run

    async def run(args: list[str]) -> str:
        if args[1] == "repos/o/r/labels":
            github.calls.append(args)
            raise GitHubProblem("GitHub answered: Validation Failed.")
        return await real(args)

    asked = await ask_claude(PROJECT, WORDS, run=run, fire=Claude().fire, log=log, clock=Clock())
    assert asked.issue.number == 31


async def test_the_same_words_twice_in_a_moment_are_one_task(log: ActionLog) -> None:
    github, claude, clock = GitHub(), Claude(), Clock()
    await ask(github, claude, log, clock=clock)
    clock.now += dt.timedelta(seconds=20)
    with pytest.raises(ActionProblem) as problem:
        await ask(github, claude, log, clock=clock)
    assert problem.value.status == 409
    assert len(github.issues_made()) == 1
    assert claude.fired == [31]
    # Other words, or the same ones later, are another request.
    await ask(github, claude, log, "Something else.", clock=clock)
    clock.now += dt.timedelta(minutes=3)
    await ask(github, claude, log, clock=clock)
    assert len(github.issues_made()) == 3


async def test_when_github_does_not_take_it_nothing_starts_and_it_can_be_sent_again(
    log: ActionLog,
) -> None:
    github, claude = GitHub(), Claude()
    github.refuses_issues = True
    with pytest.raises(ActionProblem) as problem:
        await ask(github, claude, log)
    assert problem.value.status == 502
    assert "Issues are disabled" in problem.value.message
    assert claude.fired == []
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert written.outcome == "failed"
    github.refuses_issues = False
    asked = await ask(github, claude, log)
    assert asked.issue.number == 31


async def test_no_answer_from_github_is_a_doubt_not_a_no(log: ActionLog) -> None:
    # The issue may exist: saying "GitHub did not take it" would invite a second one.
    github, claude = GitHub(), Claude()
    github.silent = True
    with pytest.raises(ActionProblem) as problem:
        await ask(github, claude, log)
    assert problem.value.status == 502
    assert "cannot tell" in problem.value.message
    assert claude.fired == []
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert written.outcome == "unknown"
    with pytest.raises(ActionProblem) as again:
        await ask(github, claude, log)
    assert again.value.status == 409
    assert len(github.issues_made()) == 1


async def test_an_error_nobody_foresaw_is_a_doubt_too_and_is_written_down(
    log: ActionLog,
) -> None:
    github, claude = GitHub(), Claude()
    real = github.run

    async def run(args: list[str]) -> str:
        if args[1] == "repos/o/r/issues":
            raise ValueError("embedded null byte")
        return await real(args)

    with pytest.raises(ActionProblem) as problem:
        await ask_claude(PROJECT, WORDS, run=run, fire=claude.fire, log=log, clock=Clock())
    assert problem.value.status == 502
    assert claude.fired == []
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert written.outcome == "unknown"


async def test_a_task_github_did_not_label_approved_starts_no_session(log: ActionLog) -> None:
    # Without the label it is an idea, not his go-ahead: a session must not take it for one.
    github, claude = GitHub(), Claude()
    github.drops_labels = True
    asked = await ask(github, claude, log)
    assert asked.issue.number == 31
    assert claude.fired == []
    assert asked.launched is None
    assert asked.problem is not None
    assert "approved" in asked.problem


@pytest.mark.parametrize(
    "answer",
    ["", "not json", "[]", '{"number": "x"}', '{"number": 0}', '{"number": 7, "labels": 3}'],
)
async def test_an_answer_that_is_not_an_issue_is_a_doubt_and_starts_nothing(
    log: ActionLog, answer: str
) -> None:
    github, claude = GitHub(), Claude()
    github.answer = answer
    with pytest.raises(ActionProblem) as problem:
        await ask(github, claude, log)
    assert problem.value.status == 502
    assert "board" in problem.value.message
    assert claude.fired == []
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert written.outcome == "unknown"
    # A doubt is never sent again by itself, and not by a second press either.
    with pytest.raises(ActionProblem) as again:
        await ask(github, claude, log)
    assert again.value.status == 409


async def test_an_address_that_is_not_githubs_is_not_kept(log: ActionLog) -> None:
    github = GitHub()
    github.answer = json.dumps(
        {
            "number": 31,
            "html_url": "https://evil.example/o/r/issues/31",
            "labels": [{"name": "approved"}, {"name": "request"}],
        }
    )
    asked = await ask(github, Claude(), log)
    assert asked.issue.url == "https://github.com/o/r/issues/31"


async def test_when_the_session_does_not_start_the_task_stays_and_he_is_told_why(
    log: ActionLog,
) -> None:
    github = GitHub()
    claude = Claude(ActionProblem(502, "Claude did not accept the launch (HTTP 401)."))
    asked = await ask(github, claude, log)
    assert asked.issue.number == 31
    assert asked.launched is None
    assert asked.problem == "Claude did not accept the launch (HTTP 401)."
    written = log.latest("ask", "o/r", 0)
    assert written is not None
    assert written.outcome == "done"


# Through HTTP.


class Anthropic:
    def __init__(self) -> None:
        self.sent: list[httpx.Request] = []
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(self._answer))

    def _answer(self, request: httpx.Request) -> httpx.Response:
        self.sent.append(request)
        return httpx.Response(
            200, json={"claude_code_session_id": "cse_01", "claude_code_session_url": SESSION_URL}
        )


async def nothing_on_github(repo: str) -> Snapshot:
    return Snapshot(repo=repo, issues=[], pulls=[], truncated=False)


async def keychain(service: str, account: str) -> str:
    entries = {
        "routine-fire-url": "https://api.anthropic.com/v1/claude_code/routines/trig_01/fire",
        "routine-fire-token": "a-made-up-value-for-these-tests",
    }
    return entries[account]


def app_with(github: GitHub, anthropic: Anthropic, tmp_path: Path, routine: bool = True):
    projects = tmp_path / "projects.toml"
    claude = '\n[project.claude]\nkeychain = "naia-test"\n' if routine else ""
    projects.write_text(f'[[project]]\nrepo = "o/r"\n{claude}', encoding="utf-8")
    app = create_app()
    service = OverviewService(projects, nothing_on_github, log=app.state.actions)
    app.dependency_overrides[get_overview_service] = lambda: service
    app.dependency_overrides[get_runner] = lambda: github.run
    app.dependency_overrides[get_secret_reader] = lambda: keychain
    app.dependency_overrides[get_fire_client] = lambda: anthropic.http
    return app


def http(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def owner(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-NaIA-Token": (await client.get("/api/session")).json()["token"]}


async def test_the_route_makes_the_task_and_fires_the_routine_on_it(tmp_path: Path) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path)) as client:
        response = await client.post(
            "/api/ask", json={"repo": "o/r", "text": f"  {WORDS}\n"}, headers=await owner(client)
        )
    assert response.status_code == 200
    body = response.json()
    assert body["issue"] == {"number": 31, "url": "https://github.com/o/r/issues/31"}
    assert body["launched"]["session_url"] == SESSION_URL
    assert body["problem"] is None
    assert github.issues_made()[0]["body"] == WORDS
    # What goes to Claude names the issue and a code, never his words: the session reads them
    # from GitHub, and the routine's saved prompt takes nothing else from this text.
    sent = json.loads(anthropic.sent[0].content)["text"]
    assert sent.startswith("issue=31 launch=")
    assert "week" not in sent


@pytest.mark.parametrize(
    "headers", [{}, {"Origin": "http://localhost:5173"}, {"X-NaIA-Token": "x"}]
)
async def test_the_route_takes_no_request_from_anyone_else(
    tmp_path: Path, headers: dict[str, str]
) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path)) as client:
        response = await client.post(
            "/api/ask", json={"repo": "o/r", "text": WORDS}, headers=headers
        )
    assert response.status_code == 403
    assert github.calls == []
    assert anthropic.sent == []


@pytest.mark.parametrize("text", ["", "   \n\t ", "x" * 10_001, "a\x00b", "bell\x07", "esc\x1b[2J"])
async def test_the_route_takes_words_and_not_too_many(tmp_path: Path, text: str) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path)) as client:
        response = await client.post(
            "/api/ask", json={"repo": "o/r", "text": text}, headers=await owner(client)
        )
    assert response.status_code == 422
    assert github.calls == []


async def test_the_route_keeps_his_lines_and_tabs(tmp_path: Path) -> None:
    github, anthropic = GitHub(), Anthropic()
    words = "First line.\r\n\tAn indented one.\n\nñ, 日本語 and 🙂 too."
    async with http(app_with(github, anthropic, tmp_path)) as client:
        response = await client.post(
            "/api/ask", json={"repo": "o/r", "text": words}, headers=await owner(client)
        )
    assert response.status_code == 200
    assert github.issues_made()[0]["body"] == words


async def test_the_route_takes_no_request_with_the_token_from_another_site(
    tmp_path: Path,
) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path)) as client:
        headers = {**await owner(client), "Origin": "http://localhost:3000"}
        response = await client.post(
            "/api/ask", json={"repo": "o/r", "text": WORDS}, headers=headers
        )
    assert response.status_code == 403
    assert github.calls == []


async def test_the_route_says_why_it_took_no_request(tmp_path: Path) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path, routine=False)) as client:
        headers = await owner(client)
        no_routine = await client.post(
            "/api/ask", json={"repo": "o/r", "text": WORDS}, headers=headers
        )
        not_his = await client.post(
            "/api/ask", json={"repo": "someone/else", "text": WORDS}, headers=headers
        )
    assert no_routine.status_code == 409
    assert "Claude" in no_routine.json()["detail"]
    assert not_his.status_code == 404
    assert github.calls == []


async def test_the_overview_says_which_projects_take_requests(tmp_path: Path) -> None:
    async with http(app_with(GitHub(), Anthropic(), tmp_path)) as client:
        with_routine = (await client.get("/api/overview")).json()["projects"][0]
    async with http(app_with(GitHub(), Anthropic(), tmp_path, routine=False)) as client:
        without = (await client.get("/api/overview")).json()["projects"][0]
    assert with_routine["can_ask"] is True
    assert without["can_ask"] is False


# "Show me the plan first": the request also carries the label that makes its session plan.


async def test_a_request_that_wants_the_plan_first_says_so_with_a_label(log: ActionLog) -> None:
    github, claude = GitHub(), Claude()
    github.labels = {"approved", "request", "plan-first"}
    await ask_claude(
        PROJECT, WORDS, plan=True, run=github.run, fire=claude.fire, log=log, clock=Clock()
    )
    assert github.issues_made()[0]["labels[]"] == "approved,request,plan-first"
    assert claude.fired == [31]


async def test_a_request_that_does_not_ask_for_the_plan_carries_no_such_label(
    log: ActionLog,
) -> None:
    github = GitHub()
    await ask(github, Claude(), log)
    assert github.issues_made()[0]["labels[]"] == "approved,request"
    assert not any("plan-first" in call[1] for call in github.calls)


async def test_the_plan_label_is_made_when_the_repository_lacks_it(log: ActionLog) -> None:
    github = GitHub()
    await ask_claude(
        PROJECT, WORDS, plan=True, run=github.run, fire=Claude().fire, log=log, clock=Clock()
    )
    assert "plan-first" in github.labels
    assert github.issues_made()[0]["labels[]"] == "approved,request,plan-first"


async def test_a_project_names_its_own_plan_label(log: ActionLog) -> None:
    project = PROJECT.model_copy(update={"labels": Labels(plan="plan-antes")})
    github = GitHub()
    await ask_claude(
        project, WORDS, plan=True, run=github.run, fire=Claude().fire, log=log, clock=Clock()
    )
    assert github.issues_made()[0]["labels[]"] == "approved,request,plan-antes"


async def test_the_route_passes_on_that_he_wants_the_plan_first(tmp_path: Path) -> None:
    github, anthropic = GitHub(), Anthropic()
    async with http(app_with(github, anthropic, tmp_path)) as client:
        response = await client.post(
            "/api/ask",
            json={"repo": "o/r", "text": WORDS, "plan": True},
            headers=await owner(client),
        )
    assert response.status_code == 200
    assert github.issues_made()[0]["labels[]"] == "approved,request,plan-first"


async def test_without_the_plan_label_no_session_starts_and_he_is_told(log: ActionLog) -> None:
    # He asked to see the plan first. A session started on an issue that does not say so would
    # write code unseen: better no session, and the task waiting on the board.
    github, claude = GitHub(), Claude()
    real = github.run

    async def run(args: list[str]) -> str:
        answer = await real(args)
        if args[1] == "repos/o/r/issues":
            made = json.loads(answer)
            made["labels"] = [label for label in made["labels"] if label["name"] != "plan-first"]
            return json.dumps(made)
        return answer

    asked = await ask_claude(
        PROJECT, WORDS, plan=True, run=run, fire=claude.fire, log=log, clock=Clock()
    )
    assert claude.fired == []
    assert asked.launched is None
    assert asked.problem is not None
    assert "plan-first" in asked.problem
