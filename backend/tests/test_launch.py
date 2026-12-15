"""Launching an approved task in a Claude cloud session: one request, once, and a record of it."""

import asyncio
import datetime as dt
import json
from pathlib import Path

import httpx
import pytest

from naia.actions import ActionLog
from naia.api.main import create_app
from naia.api.routes import get_fire_client, get_overview_service, get_secret_reader
from naia.approve import ActionProblem
from naia.github import Issue, Snapshot
from naia.launch import fire_claude, launch_claude, read_keychain
from naia.overview import OverviewService
from naia.projects import ClaudeRoutine, Project, ProjectsProblem, load_projects

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
CREDENTIAL = "a-made-up-value-for-these-tests"
FIRE_URL = "https://api.anthropic.com/v1/claude_code/routines/trig_01/fire"
SESSION_URL = "https://claude.ai/code/session_01"
PROJECT = Project(repo="o/r", claude=ClaudeRoutine(keychain="naia-test"))


def snapshot(*labels: str, claimed: bool = False) -> Snapshot:
    issue = Issue(
        number=7,
        title="Document the thing",
        url="https://github.com/o/r/issues/7",
        labels=list(labels),
        open=True,
        claimed=claimed,
        updated_at=NOW,
        closed_at=None,
    )
    return Snapshot(repo="o/r", issues=[issue], pulls=[], truncated=False)


READY = snapshot("approved")


class World:
    """Stands in for GitHub, the Keychain and Anthropic, and records what was asked of each."""

    def __init__(
        self, given: Snapshot = READY, answer: httpx.Response | Exception | None = None
    ) -> None:
        self.given = given
        self.answer = answer or httpx.Response(
            200,
            json={
                "type": "routine_fire",
                "claude_code_session_id": "cse_01",
                "claude_code_session_url": SESSION_URL,
            },
        )
        self.secrets = {"routine-fire-url": FIRE_URL, "routine-fire-token": CREDENTIAL}
        self.read: list[tuple[str, str]] = []
        self.sent: list[httpx.Request] = []
        self.now = NOW
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(self._anthropic))

    async def fetch(self, repo: str) -> Snapshot:
        return self.given

    async def secret(self, service: str, account: str) -> str:
        # Reading the Keychain takes a moment: other requests run meanwhile.
        await asyncio.sleep(0)
        self.read.append((service, account))
        if account not in self.secrets:
            raise ActionProblem(409, f'The Keychain has no "{account}" entry for "{service}".')
        return self.secrets[account]

    def _anthropic(self, request: httpx.Request) -> httpx.Response:
        self.sent.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def clock(self) -> dt.datetime:
        return self.now


async def launch(world: World, log: ActionLog, project: Project = PROJECT, issue: int = 7):
    return await launch_claude(
        project,
        issue,
        fetch=world.fetch,
        secrets=world.secret,
        http=world.http,
        log=log,
        clock=world.clock,
        new_code=lambda: "9f2c11aa",
    )


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


def rows(log: ActionLog) -> str:
    """Everything the record holds, as text: to check what must never be in it."""
    action = log.latest("launch", "o/r", 7)
    return "" if action is None else action.model_dump_json()


async def test_it_fires_the_routine_once_with_the_issue_and_a_launch_code(log: ActionLog) -> None:
    world = World()
    launched = await launch(world, log)
    (request,) = world.sent
    assert (request.method, str(request.url)) == ("POST", FIRE_URL)
    assert request.headers["authorization"] == f"Bearer {CREDENTIAL}"
    assert request.headers["anthropic-version"] == "2026-10-21"
    assert json.loads(request.content) == {"text": "issue=7 launch=9f2c11aa"}
    assert world.read == [("naia-test", "routine-fire-url"), ("naia-test", "routine-fire-token")]
    assert (launched.at, launched.session_url, launched.outcome) == (NOW, SESSION_URL, "done")
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.code, action.outcome) == ("9f2c11aa", "done")
    assert action.detail == {
        "session_id": "cse_01",
        "session_url": SESSION_URL,
        "routine": "naia-test",
    }
    assert CREDENTIAL not in rows(log) + repr(launched)


async def test_a_second_launch_soon_after_sends_nothing(log: ActionLog) -> None:
    world = World()
    await launch(world, log)
    with pytest.raises(ActionProblem, match="launched a moment ago") as problem:
        await launch(world, log)
    assert problem.value.status == 409
    assert len(world.sent) == 1
    world.now += dt.timedelta(minutes=31)
    await launch(world, log)
    assert len(world.sent) == 2


@pytest.mark.parametrize(
    "given",
    [
        snapshot(),
        snapshot("approved", claimed=True),
        snapshot("approved", "parked"),
        Snapshot(repo="o/r", issues=[], pulls=[], truncated=False),
    ],
)
async def test_only_a_task_that_waits_to_be_started_is_launched(
    log: ActionLog, given: Snapshot
) -> None:
    world = World(given)
    with pytest.raises(ActionProblem, match="not waiting to be started") as problem:
        await launch(world, log)
    assert problem.value.status == 409
    assert (world.sent, world.read) == ([], [])
    assert log.latest("launch", "o/r", 7) is None


async def test_a_project_with_no_routine_cannot_launch(log: ActionLog) -> None:
    world = World()
    with pytest.raises(ActionProblem, match="not set up") as problem:
        await launch(world, log, project=Project(repo="o/r"))
    assert problem.value.status == 409
    assert (world.sent, world.read) == ([], [])


async def test_an_address_that_is_not_anthropics_never_gets_the_token(log: ActionLog) -> None:
    world = World()
    world.secrets["routine-fire-url"] = "https://api.anthropic.com.evil.example/fire"
    with pytest.raises(ActionProblem, match="not an address of Anthropic") as problem:
        await launch(world, log)
    assert problem.value.status == 409
    assert world.sent == []
    assert world.read == [("naia-test", "routine-fire-url")]


async def test_a_keychain_with_no_entry_says_which_one(log: ActionLog) -> None:
    world = World()
    del world.secrets["routine-fire-url"]
    with pytest.raises(ActionProblem, match="routine-fire-url"):
        await launch(world, log)
    assert world.sent == []


async def test_a_refusal_is_recorded_as_failed_and_can_be_tried_again(log: ActionLog) -> None:
    world = World(
        answer=httpx.Response(401, json={"error": {"message": f"bad token {CREDENTIAL}"}})
    )
    with pytest.raises(ActionProblem, match="HTTP 401") as problem:
        await launch(world, log)
    assert problem.value.status == 502
    assert len(world.sent) == 1
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail) == (
        "failed",
        {"status": "401", "routine": "naia-test"},
    )
    assert CREDENTIAL not in rows(log) + str(problem.value)
    with pytest.raises(ActionProblem, match="HTTP 401"):
        await launch(world, log)
    assert len(world.sent) == 2


@pytest.mark.parametrize("failure", [httpx.ReadTimeout("slow"), httpx.ConnectError("no route")])
async def test_no_answer_is_unknown_and_is_never_sent_again_by_itself(
    log: ActionLog, failure: Exception
) -> None:
    world = World(answer=failure)
    with pytest.raises(ActionProblem, match=r"claude\.ai/code") as problem:
        await launch(world, log)
    assert problem.value.status == 502
    assert len(world.sent) == 1
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert action.outcome == "unknown"
    assert CREDENTIAL not in rows(log) + str(problem.value)
    with pytest.raises(ActionProblem, match="launched a moment ago"):
        await launch(world, log)
    assert len(world.sent) == 1


async def test_two_presses_at_the_same_moment_start_one_session(log: ActionLog) -> None:
    world = World()
    results = await asyncio.gather(launch(world, log), launch(world, log), return_exceptions=True)
    assert len(world.sent) == 1
    assert sorted(type(result).__name__ for result in results) == ["ActionProblem", "Launched"]


@pytest.mark.parametrize("status", [500, 504, 202, 302])
async def test_an_answer_that_is_neither_yes_nor_a_clear_no_is_unknown(
    log: ActionLog, status: int
) -> None:
    world = World(answer=httpx.Response(status, json={}))
    with pytest.raises(ActionProblem, match=r"claude\.ai/code") as problem:
        await launch(world, log)
    assert problem.value.status == 502
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail) == (
        "unknown",
        {"status": str(status), "routine": "naia-test"},
    )
    with pytest.raises(ActionProblem, match="launched a moment ago"):
        await launch(world, log)
    assert len(world.sent) == 1


@pytest.mark.parametrize(
    "address",
    [
        "https://api.anthropic.com/v1/fire\nX-Injected: 1",
        "http://api.anthropic.com/v1/fire",
        "https://api.anthropic.com@evil.example/v1/fire",
        "https://user:secret@api.anthropic.com/v1/fire",
        "not an address",
    ],
)
async def test_an_address_that_cannot_be_trusted_starts_nothing(
    log: ActionLog, address: str
) -> None:
    world = World()
    world.secrets["routine-fire-url"] = address
    with pytest.raises(ActionProblem, match="not an address of Anthropic") as problem:
        await launch(world, log)
    assert problem.value.status == 409
    assert world.sent == []
    assert log.latest("launch", "o/r", 7) is None


async def test_a_session_address_that_is_not_claudes_is_not_kept(log: ActionLog) -> None:
    answer = httpx.Response(
        200,
        json={"claude_code_session_id": "cse_01", "claude_code_session_url": "javascript:alert(1)"},
    )
    launched = await launch(World(answer=answer), log)
    assert (launched.outcome, launched.session_url) == ("done", None)


# The Keychain, through a stand-in `security` first on PATH.


def fake_security(folder: Path, body: str, monkeypatch: pytest.MonkeyPatch) -> None:
    tool = folder / "security"
    tool.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}:/usr/bin:/bin")


async def test_the_keychain_is_asked_for_one_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_security(tmp_path, 'echo "$@"', monkeypatch)
    printed = await read_keychain("naia-test", "routine-fire-url")
    assert printed == "find-generic-password -s naia-test -a routine-fire-url -w"


async def test_a_missing_entry_is_a_plain_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_security(
        tmp_path, "echo 'security: SecKeychainSearchCopyNext: not found' >&2; exit 44", monkeypatch
    )
    with pytest.raises(ActionProblem, match="routine-fire-token") as problem:
        await read_keychain("naia-test", "routine-fire-token")
    assert problem.value.status == 409


# The list of projects.


def test_a_project_names_the_keychain_entry_of_its_routine(tmp_path: Path) -> None:
    path = tmp_path / "projects.toml"
    path.write_text(
        '[[project]]\nrepo = "o/r"\n\n[project.claude]\nkeychain = "naia-spike"\n', encoding="utf-8"
    )
    (project,) = load_projects(path)
    assert project.claude == ClaudeRoutine(keychain="naia-spike")
    path.write_text(
        '[[project]]\nrepo = "o/r"\n\n[project.claude]\nkeychain = "-w evil"\n', encoding="utf-8"
    )
    with pytest.raises(ProjectsProblem):
        load_projects(path)


# Through HTTP, and what the overview then shows.


def app_with(world: World, tmp_path: Path, routine: bool = True):
    projects = tmp_path / "projects.toml"
    claude = '\n[project.claude]\nkeychain = "naia-test"\n' if routine else ""
    projects.write_text(f'[[project]]\nrepo = "o/r"\n{claude}', encoding="utf-8")
    app = create_app()
    service = OverviewService(projects, world.fetch, clock=world.clock, log=app.state.actions)
    app.dependency_overrides[get_overview_service] = lambda: service
    app.dependency_overrides[get_secret_reader] = lambda: world.secret
    app.dependency_overrides[get_fire_client] = lambda: world.http
    return app


def http(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def owner(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-NaIA-Token": (await client.get("/api/session")).json()["token"]}


async def test_the_route_launches_and_the_overview_shows_it(tmp_path: Path) -> None:
    world = World()
    async with http(app_with(world, tmp_path)) as client:
        before = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
        response = await client.post(
            "/api/launch", json={"repo": "o/r", "issue": 7}, headers=await owner(client)
        )
        after = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
    assert (before["can_launch"], before["launched"]) == (True, None)
    assert response.status_code == 200
    assert response.json() == {
        "at": "2026-12-09T15:00:00Z",
        "session_url": SESSION_URL,
        "outcome": "done",
        "engine": "claude",
    }
    assert after["launched"] == response.json()
    assert after["can_launch"] is False
    assert CREDENTIAL not in response.text


async def test_a_project_without_a_routine_offers_no_launch(tmp_path: Path) -> None:
    async with http(app_with(World(), tmp_path, routine=False)) as client:
        task = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
    assert (task["state"], task["can_launch"]) == ("ready", False)


@pytest.mark.parametrize("headers", [{}, {"X-NaIA-Token": "guessed"}])
async def test_the_route_launches_nothing_for_anyone_else(
    tmp_path: Path, headers: dict[str, str]
) -> None:
    world = World()
    async with http(app_with(world, tmp_path)) as client:
        response = await client.post(
            "/api/launch", json={"repo": "o/r", "issue": 7}, headers=headers
        )
    assert response.status_code == 403
    assert (world.sent, world.read) == ([], [])


async def test_the_route_says_why_it_did_not_launch(tmp_path: Path) -> None:
    world = World(snapshot())
    async with http(app_with(world, tmp_path)) as client:
        refused = await client.post(
            "/api/launch", json={"repo": "o/r", "issue": 7}, headers=await owner(client)
        )
        unknown = await client.post(
            "/api/launch", json={"repo": "o/x", "issue": 7}, headers=await owner(client)
        )
    assert refused.status_code == 409
    assert "not waiting to be started" in refused.json()["detail"]
    assert unknown.status_code == 404
    assert world.sent == []


async def test_the_route_launches_nothing_for_another_site(tmp_path: Path) -> None:
    world = World()
    async with http(app_with(world, tmp_path)) as client:
        headers = {**(await owner(client)), "Origin": "https://evil.example"}
        response = await client.post(
            "/api/launch", json={"repo": "o/r", "issue": 7}, headers=headers
        )
    assert response.status_code == 403
    assert (world.sent, world.read) == ([], [])


async def test_a_launch_that_was_cut_short_is_shown_as_unknown(tmp_path: Path) -> None:
    world = World()
    app = app_with(world, tmp_path)
    app.state.actions.start("launch", "o/r", 7, "c0de", NOW)
    async with http(app) as client:
        (task,) = (await client.get("/api/overview")).json()["projects"][0]["tasks"]
    assert task["launched"]["outcome"] == "unknown"
    assert task["can_launch"] is False


async def test_a_record_that_cannot_be_read_does_not_blank_the_board(tmp_path: Path) -> None:
    projects = tmp_path / "projects.toml"
    projects.write_text(
        '[[project]]\nrepo = "o/r"\n\n[project.claude]\nkeychain = "naia-test"\n', encoding="utf-8"
    )
    broken = tmp_path / "a-folder"
    broken.mkdir()
    service = OverviewService(projects, World().fetch, clock=lambda: NOW, log=ActionLog(broken))
    overview = await service.overview()
    (task,) = overview.projects[0].tasks
    assert (task.state, task.can_launch, task.launched) == ("ready", False, None)


# More than one routine: a task starts on the routine its level names.

TWO = Project(
    repo="o/r",
    claude=ClaudeRoutine(
        keychain="naia-test", levels={"light": "naia-daily", "standard": "naia-daily"}
    ),
)


@pytest.mark.parametrize(
    ("labels", "routine"),
    [
        (("approved", "level:light"), "naia-daily"),
        (("approved", "level:standard"), "naia-daily"),
        (("approved", "level:demanding"), "naia-test"),
        (("approved",), "naia-test"),
        (("approved", "level:light", "level:demanding"), "naia-test"),
    ],
)
async def test_a_task_is_launched_on_the_routine_of_its_level(
    log: ActionLog, labels: tuple[str, ...], routine: str
) -> None:
    world = World(snapshot(*labels))
    await launch(world, log, project=TWO)
    assert world.read == [(routine, "routine-fire-url"), (routine, "routine-fire-token")]
    assert len(world.sent) == 1
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    # Which routine started it is kept: it names an entry of the Keychain, never what it holds.
    assert action.detail["routine"] == routine
    assert CREDENTIAL not in rows(log)


async def test_a_request_whose_level_nobody_knows_yet_starts_on_the_main_routine(
    log: ActionLog,
) -> None:
    world = World()
    await fire_claude(
        TWO,
        7,
        secrets=world.secret,
        http=world.http,
        log=log,
        clock=world.clock,
        new_code=lambda: "9f2c11aa",
    )
    assert world.read == [("naia-test", "routine-fire-url"), ("naia-test", "routine-fire-token")]


async def test_a_level_routine_missing_from_the_keychain_is_named_and_nothing_is_sent(
    log: ActionLog,
) -> None:
    world = World(snapshot("approved", "level:light"))
    real = world.secret

    async def secret(service: str, account: str) -> str:
        if service == "naia-daily":
            raise ActionProblem(409, f'The Keychain has no "{account}" entry for "{service}".')
        return await real(service, account)

    with pytest.raises(ActionProblem, match="naia-daily") as problem:
        await launch_claude(
            TWO,
            7,
            fetch=world.fetch,
            secrets=secret,
            http=world.http,
            log=log,
            clock=world.clock,
            new_code=lambda: "9f2c11aa",
        )
    assert problem.value.status == 409
    assert world.sent == []


async def test_a_level_routine_whose_address_is_not_anthropics_is_refused_before_its_token_is_read(
    log: ActionLog,
) -> None:
    world = World(snapshot("approved", "level:light"))
    read: list[tuple[str, str]] = []

    async def secret(service: str, account: str) -> str:
        read.append((service, account))
        if (service, account) == ("naia-daily", "routine-fire-url"):
            return "https://evil.example/v1/claude_code/routines/trig_01/fire"
        return await world.secret(service, account)

    with pytest.raises(ActionProblem, match="not an address of Anthropic") as problem:
        await launch_claude(
            TWO,
            7,
            fetch=world.fetch,
            secrets=secret,
            http=world.http,
            log=log,
            clock=world.clock,
            new_code=lambda: "9f2c11aa",
        )
    assert problem.value.status == 409
    # Only the level's own address was read: not its token, and nothing of the main routine.
    assert read == [("naia-daily", "routine-fire-url")]
    assert world.sent == []


@pytest.mark.parametrize(
    ("answer", "outcome"),
    [
        (httpx.Response(401), "failed"),
        (httpx.Response(504), "unknown"),
        (httpx.ConnectTimeout("no answer"), "unknown"),
    ],
)
async def test_a_launch_that_did_not_work_still_says_which_routine_was_fired(
    log: ActionLog, answer: httpx.Response | Exception, outcome: str
) -> None:
    world = World(snapshot("approved", "level:light"), answer)
    with pytest.raises(ActionProblem):
        await launch(world, log, project=TWO)
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail["routine"]) == (outcome, "naia-daily")
