"""Launching an approved task in Codex cloud. The command is a stand-in that replays what the real
one printed in phase 0 (fixtures/codex/): the real CLI never runs here."""

import asyncio
import datetime as dt
import signal
import stat
from pathlib import Path

import httpx
import pytest

from naia import codex
from naia.actions import ActionLog
from naia.api.main import create_app
from naia.api.routes import get_codex, get_overview_service
from naia.approve import ActionProblem
from naia.codex import CodexMissing, LocalCodex, launch_codex, offers_codex, prompt, version_of
from naia.github import Issue, Snapshot
from naia.overview import OverviewService
from naia.projects import CodexSetup, Project, load_projects
from naia.settings import Settings

NOW = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.UTC)
RECORDED = Path(__file__).parent / "fixtures" / "codex"
THREAD = "00000000-0000-4000-8000-000000000001"
PROJECT = Project(repo="o/r", codex=CodexSetup())


def snapshot(*labels: str) -> Snapshot:
    issue = Issue(
        number=7,
        title="Document the thing",
        url="https://github.com/o/r/issues/7",
        labels=list(labels),
        open=True,
        claimed=False,
        updated_at=NOW,
        closed_at=None,
    )
    return Snapshot(repo="o/r", issues=[issue], pulls=[], truncated=False)


READY = snapshot("approved", "level:standard")


class Replay:
    """A started command that prints the recorded lines, then stays running (`ends=False`) or
    ends. It records the signals it got."""

    def __init__(self, lines: list[str], *, ends: bool) -> None:
        self.lines = list(lines)
        self.ends = ends
        self.signals: list[int] = []
        self.ended = asyncio.Event()

    async def line(self) -> str | None:
        if self.lines:
            return self.lines.pop(0)
        if self.ends:
            return None
        await self.ended.wait()
        return None

    def signal(self, number: int) -> None:
        self.signals.append(number)
        self.ended.set()

    async def wait(self) -> None:
        if not self.ends:
            await self.ended.wait()


class Cli:
    """Stands in for NaIA's copy of Codex."""

    def __init__(
        self,
        recorded: str | list[str] = "launch-let-go.jsonl",
        *,
        ends: bool = False,
        version: str | None = "codex-cli 0.177.4\n",
        signed_in: bool = True,
    ) -> None:
        self.lines = (
            (RECORDED / recorded).read_text().splitlines(keepends=True)
            if isinstance(recorded, str)
            else recorded
        )
        self.ends = ends
        self.printed_version = version
        self.is_signed_in = signed_in
        self.started: list[tuple[str, str]] = []
        self.running: Replay | None = None

    async def version(self) -> str:
        if self.printed_version is None:
            raise CodexMissing
        return self.printed_version

    async def signed_in(self) -> bool:
        return self.is_signed_in

    async def prepare(self, repo: str) -> None:
        return None

    async def start(self, repo: str, prompt: str) -> Replay:
        self.started.append((repo, prompt))
        self.running = Replay(self.lines, ends=self.ends)
        return self.running


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    """Seconds become hundredths: the waits behave the same."""
    monkeypatch.setattr(codex, "START_WITHIN", 0.2)
    monkeypatch.setattr(codex, "SETTLE_WITHIN", 0.05)
    monkeypatch.setattr(codex, "END_WITHIN", 0.05)


async def launch(
    cli: Cli, log: ActionLog, given: Snapshot = READY, project: Project = PROJECT, now=NOW
):
    async def fetch(repo: str) -> Snapshot:
        return given

    return await launch_codex(
        project,
        7,
        fetch=fetch,
        cli=cli,
        log=log,
        clock=lambda: now,
        new_code=lambda: "9f2c11aa",
    )


async def test_a_launch_records_the_thread_and_lets_the_process_go_without_sigint(
    log: ActionLog,
) -> None:
    cli = Cli("launch-let-go.jsonl")
    launched = await launch(cli, log)
    assert (launched.at, launched.session_url, launched.outcome, launched.engine) == (
        NOW,
        None,
        "done",
        "codex",
    )
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.code, action.outcome) == ("9f2c11aa", "done")
    assert action.detail == {"engine": "codex", "thread_id": THREAD}
    assert cli.running is not None
    assert cli.running.signals == [signal.SIGTERM]
    assert signal.SIGINT not in cli.running.signals


async def test_the_task_is_told_the_issue_and_the_code_only(log: ActionLog) -> None:
    cli = Cli()
    await launch(cli, log)
    ((repo, text),) = cli.started
    assert repo == "o/r"
    assert text == prompt(7, "9f2c11aa")
    assert "<!-- naia:claim launch=9f2c11aa engine=codex -->" in text
    assert "codex/<short-name>-7" in text
    assert "<!-- naia: engine=codex launch=9f2c11aa -->" in text
    assert "@codex" not in text


async def test_a_turn_that_starts_and_stays_quiet_is_a_launch(log: ActionLog) -> None:
    lines = (RECORDED / "launch-let-go.jsonl").read_text().splitlines(keepends=True)[:2]
    launched = await launch(Cli(lines), log)
    assert launched.outcome == "done"


async def test_no_start_in_time_is_unknown_and_blocks_a_second_press(log: ActionLog) -> None:
    cli = Cli([])
    with pytest.raises(ActionProblem) as raised:
        await launch(cli, log)
    assert raised.value.status == 502
    assert "cannot tell whether the Codex task started" in raised.value.message
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert action.outcome == "unknown"
    assert cli.running is not None
    assert cli.running.signals == [signal.SIGTERM]

    again = Cli()
    with pytest.raises(ActionProblem) as second:
        await launch(again, log, now=NOW + dt.timedelta(minutes=29))
    assert second.value.status == 409
    assert again.started == []


async def test_an_error_after_the_start_is_unknown(log: ActionLog) -> None:
    lines = [
        f'{{"type":"thread.started","thread_id":"{THREAD}"}}\n',
        '{"type":"error","message":"stream disconnected"}\n',
    ]
    with pytest.raises(ActionProblem) as raised:
        await launch(Cli(lines), log)
    assert "cannot tell" in raised.value.message
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert action.outcome == "unknown"
    assert action.detail["thread_id"] == THREAD


async def test_a_command_that_ends_before_the_turn_is_unknown(log: ActionLog) -> None:
    lines = [f'{{"type":"thread.started","thread_id":"{THREAD}"}}\n']
    with pytest.raises(ActionProblem):
        await launch(Cli(lines, ends=True), log)
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert action.outcome == "unknown"


async def test_a_model_codex_does_not_have_is_a_failed_launch_with_its_reason(
    log: ActionLog,
) -> None:
    with pytest.raises(ActionProblem) as raised:
        await launch(Cli("model-not-found.jsonl", ends=True), log)
    assert raised.value.status == 502
    assert raised.value.message.startswith("Codex did not take the task: The 'not-a-model' model")
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert action.outcome == "failed"
    assert "not supported" in action.detail["problem"]
    # A refusal started nothing: pressing again is allowed at once.
    assert (await launch(Cli(), log)).outcome == "done"


@pytest.mark.parametrize(
    ("cli", "says"),
    [
        (Cli(version=None), "is not installed on this Mac"),
        (Cli(version="codex-cli 0.174.9\n"), "is too old"),
        (Cli(version="something else\n"), "is too old"),
        (Cli(signed_in=False), "is not signed in"),
    ],
)
async def test_a_copy_that_cannot_launch_says_why_and_sends_nothing(
    cli: Cli, says: str, log: ActionLog
) -> None:
    with pytest.raises(ActionProblem) as raised:
        await launch(cli, log)
    assert raised.value.status == 409
    assert says in raised.value.message
    assert "docs/launch/README.md" in raised.value.message
    assert cli.started == []
    assert log.latest("launch", "o/r", 7) is None


@pytest.mark.parametrize(
    "labels",
    [
        ("approved", "level:demanding"),
        ("approved", "level:standard", "request"),
        ("approved", "level:light", "plan-first"),
        ("approved",),
    ],
)
async def test_codex_is_not_offered_for_what_needs_claude(
    labels: tuple[str, ...], log: ActionLog
) -> None:
    cli = Cli()
    with pytest.raises(ActionProblem) as raised:
        await launch(cli, log, given=snapshot(*labels))
    assert raised.value.status == 409
    assert "launch this one in Claude" in raised.value.message
    assert cli.started == []


async def test_a_light_task_is_launched(log: ActionLog) -> None:
    assert (await launch(Cli(), log, given=snapshot("approved", "level:light"))).outcome == "done"


async def test_a_project_without_codex_launches_nothing(log: ActionLog) -> None:
    cli = Cli()
    with pytest.raises(ActionProblem) as raised:
        await launch(cli, log, project=Project(repo="o/r"))
    assert raised.value.status == 409
    assert cli.started == []


async def test_a_task_that_is_not_ready_is_not_launched(log: ActionLog) -> None:
    cli = Cli()
    with pytest.raises(ActionProblem):
        await launch(cli, log, given=snapshot("level:standard"))
    assert cli.started == []


def test_offers_codex_only_where_the_project_has_it() -> None:
    assert offers_codex(PROJECT, "standard", owner_first=False)
    assert not offers_codex(PROJECT, "standard", owner_first=True)
    assert not offers_codex(Project(repo="o/r"), "standard", owner_first=False)
    assert not offers_codex(PROJECT, None, owner_first=False)


def test_versions_are_read_from_what_the_command_prints() -> None:
    assert version_of("codex-cli 0.177.4\n") == (0, 177, 4)
    assert version_of("codex-cli 0.179.0-alpha.3") == (0, 179, 0)
    assert version_of("") is None


def test_a_project_names_codex_with_an_empty_table(tmp_path: Path) -> None:
    listed = tmp_path / "projects.toml"
    listed.write_text('[[project]]\nrepo = "o/r"\n\n[project.codex]\n')
    (project,) = load_projects(listed)
    assert project.codex == CodexSetup()


# The real command, played by a small script: what NaIA runs, where, and with which home.


def fake_codex(tmp_path: Path, body: str) -> Settings:
    script = tmp_path / "codex"
    script.write_text("#!/bin/sh\n" + body)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return Settings(
        codex_cli=script,
        codex_home=tmp_path / "home",
        codex_folders=tmp_path / "repos",
    )


async def test_the_local_copy_runs_with_its_own_home(tmp_path: Path) -> None:
    settings = fake_codex(
        tmp_path,
        'if [ "$1" = "--version" ]; then echo "codex-cli 0.177.4"; exit 0; fi\n'
        'if [ "$1" = login ]; then echo "$CODEX_HOME"; exit 1; fi\n',
    )
    local = LocalCodex(settings)
    assert version_of(await local.version()) == (0, 177, 4)
    assert not await local.signed_in()
    assert (tmp_path / "home").is_dir()


async def test_a_missing_copy_is_missing(tmp_path: Path) -> None:
    local = LocalCodex(Settings(codex_cli=tmp_path / "nothing", codex_home=tmp_path / "home"))
    with pytest.raises(CodexMissing):
        await local.version()


async def test_the_project_folder_has_only_an_origin(tmp_path: Path) -> None:
    local = LocalCodex(fake_codex(tmp_path, "exit 0\n"))
    await local.prepare("o/r")
    await local.prepare("o/r")
    folder = tmp_path / "repos" / "o" / "r"
    process = await asyncio.create_subprocess_exec(
        "git", "-C", str(folder), "remote", "get-url", "origin", stdout=asyncio.subprocess.PIPE
    )
    output, _ = await process.communicate()
    assert output.decode().strip() == "https://github.com/o/r.git"
    assert sorted(path.name for path in folder.iterdir()) == [".git"]


async def test_the_local_copy_starts_in_the_project_folder_with_input_closed(
    tmp_path: Path,
) -> None:
    settings = fake_codex(
        tmp_path,
        'read line && echo "got input"\n'
        'echo "{\\"cwd\\":\\"$(pwd)\\",\\"args\\":\\"$*\\"}"\n'
        "exec sleep 30\n",
    )
    local = LocalCodex(settings)
    await local.prepare("o/r")
    running = await local.start("o/r", "the prompt")
    first = await running.line()
    running.signal(signal.SIGTERM)
    await running.wait()
    assert first is not None
    assert "got input" not in first
    assert f'"cwd":"{tmp_path / "repos" / "o" / "r"}"' in first
    assert '"args":"exec --cloud --json the prompt"' in first


async def test_a_command_that_cannot_be_started_is_a_failed_launch(log: ActionLog) -> None:
    class Broken(Cli):
        async def start(self, repo: str, prompt: str) -> Replay:
            raise PermissionError

    with pytest.raises(ActionProblem) as raised:
        await launch(Broken(), log)
    assert raised.value.message == "NaIA's copy of Codex could not be started."
    action = log.latest("launch", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail) == (
        "failed",
        {"engine": "codex", "problem": "PermissionError"},
    )


# Through HTTP, and what the overview and "Sessions" then show.


def app_with(cli: Cli, tmp_path: Path, given: Snapshot = READY, codex_table: bool = True):
    projects = tmp_path / "projects.toml"
    table = "\n[project.codex]\n" if codex_table else ""
    projects.write_text(f'[[project]]\nrepo = "o/r"\n{table}', encoding="utf-8")
    app = create_app()

    async def fetch(repo: str) -> Snapshot:
        return given

    service = OverviewService(projects, fetch, clock=lambda: NOW, log=app.state.actions)
    app.dependency_overrides[get_overview_service] = lambda: service
    app.dependency_overrides[get_codex] = lambda: cli
    return app


def http(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def owner(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-NaIA-Token": (await client.get("/api/session")).json()["token"]}


async def test_the_route_launches_in_codex_and_the_board_and_sessions_show_it(
    tmp_path: Path,
) -> None:
    cli = Cli()
    async with http(app_with(cli, tmp_path)) as client:
        before = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
        response = await client.post(
            "/api/launch-codex", json={"repo": "o/r", "issue": 7}, headers=await owner(client)
        )
        after = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
        (session,) = (await client.get("/api/sessions")).json()
    assert (before["can_launch"], before["can_launch_codex"]) == (False, True)
    assert response.status_code == 200
    assert response.json() == {
        "at": "2026-12-15T12:00:00Z",
        "session_url": None,
        "outcome": "done",
        "engine": "codex",
    }
    assert after["launched"] == response.json()
    assert after["can_launch_codex"] is False
    assert (session["engine"], session["session_url"], session["status"]) == (
        "codex",
        None,
        "working",
    )


@pytest.mark.parametrize(
    "labels",
    [
        ("approved", "level:demanding"),
        ("approved", "level:standard", "request"),
        ("approved", "level:light", "plan-first"),
    ],
)
async def test_the_board_offers_no_codex_and_the_route_refuses_what_needs_claude(
    tmp_path: Path, labels: tuple[str, ...]
) -> None:
    cli = Cli()
    async with http(app_with(cli, tmp_path, given=snapshot(*labels))) as client:
        task = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
        response = await client.post(
            "/api/launch-codex", json={"repo": "o/r", "issue": 7}, headers=await owner(client)
        )
    assert task["can_launch_codex"] is False
    assert response.status_code == 409
    assert cli.started == []


async def test_a_project_without_codex_offers_no_codex(tmp_path: Path) -> None:
    async with http(app_with(Cli(), tmp_path, codex_table=False)) as client:
        task = (await client.get("/api/overview")).json()["projects"][0]["tasks"][0]
    assert (task["state"], task["can_launch_codex"]) == ("ready", False)


@pytest.mark.parametrize("headers", [{}, {"X-NaIA-Token": "guessed"}])
async def test_the_codex_route_launches_nothing_for_anyone_else(
    tmp_path: Path, headers: dict[str, str]
) -> None:
    cli = Cli()
    async with http(app_with(cli, tmp_path)) as client:
        response = await client.post(
            "/api/launch-codex", json={"repo": "o/r", "issue": 7}, headers=headers
        )
    assert response.status_code == 403
    assert cli.started == []


async def test_the_engine_is_written_down_before_the_command_runs(log: ActionLog) -> None:
    """A launch NaIA was cut short in stays Codex's: the board then points to Codex, not Claude."""
    seen: list[dict[str, str]] = []

    class Watching(Cli):
        async def start(self, repo: str, prompt: str) -> Replay:
            action = log.latest("launch", "o/r", 7)
            assert action is not None
            seen.append(dict(action.detail))
            return await super().start(repo, prompt)

    await launch(Watching(), log)
    assert seen == [{"engine": "codex"}]
