"""Which NaIA runs, what `main` has since, and bringing it on the owner's click and no other way."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from naia.actions import ActionLog
from naia.api.main import create_app
from naia.api.routes import get_version_service
from naia.approve import ActionProblem
from naia.version import CommandProblem, VersionService, run_command

OLD = "a" * 40
MIDDLE = "b" * 40
NEW = "c" * 40
NOWHERE = "d" * 40
START = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
VISOR = "http://localhost:5173"


class Mac:
    """Stands in for git, uv and npm on the owner's Mac: it records each command and where."""

    def __init__(self) -> None:
        self.head = OLD
        #: What `main` has that the running copy does not, newest first.
        self.newer = [(NEW, "✨ Show the week"), (MIDDLE, "🐛 Fix the board")]
        self.calls: list[tuple[str, str]] = []
        #: Commands that fail, by how they start.
        self.broken: set[str] = set()
        #: When set, they fail only while the checkout stands on this commit.
        self.broken_at: str | None = None
        self.offline = False
        #: Set to hold the first build until the test lets it go.
        self.gate: asyncio.Event | None = None
        self.restarts = 0
        self.now = START

    async def run(self, args: list[str], cwd: Path) -> str:
        line = " ".join(args)
        self.calls.append((line, cwd.name))
        here = self.broken_at is None or self.head == self.broken_at
        if here and any(line.startswith(start) for start in self.broken):
            raise CommandProblem(args[0], f"{args[0]} said no")
        match args[:2]:
            case ["git", "rev-parse"]:
                return self.head + "\n"
            case ["git", "fetch"]:
                if self.offline:
                    raise CommandProblem("git", "Could not resolve host: github.com")
            case ["git", "log"]:
                return "".join(
                    f"{sha}\x1f{title}\x1f2026-12-10T08:00:00+00:00\n" for sha, title in self.newer
                )
            case ["git", "checkout"]:
                self.head = args[-1]
            case ["npm", "run"] if self.gate is not None:
                gate, self.gate = self.gate, None
                await gate.wait()
            case _:
                pass
        return ""

    def restart(self) -> None:
        self.restarts += 1

    def clock(self) -> datetime:
        return self.now

    def ran(self, start: str) -> list[str]:
        return [line for line, _ in self.calls if line.startswith(start)]


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


def installed(mac: Mac, log: ActionLog, tmp_path: Path, *, auto: bool = False) -> VersionService:
    return VersionService(
        tmp_path / "app", log=log, run=mac.run, clock=mac.clock, restart=mac.restart, auto=auto
    )


async def settled(service: VersionService) -> None:
    """Wait for the update that is running, as the visor does by asking again."""
    if service.working is not None:
        await service.working


async def test_a_working_copy_has_nothing_to_update(log: ActionLog) -> None:
    mac = Mac()
    service = VersionService(None, log=log, run=mac.run, clock=mac.clock, restart=mac.restart)
    version = await service.version()
    assert version.installed is False
    assert version.commit is None
    assert version.newer == []
    assert mac.calls == []
    with pytest.raises(ActionProblem) as problem:
        await service.update(NEW)
    assert problem.value.status == 409
    assert mac.calls == []


async def test_it_says_which_commit_runs_and_what_main_has_since(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    version = await installed(mac, log, tmp_path).version()
    assert version.installed is True
    assert version.commit == OLD
    assert [(change.sha, change.title) for change in version.newer] == mac.newer
    assert version.update is None
    # Everything is asked of the installed copy's own checkout.
    assert {where for _, where in mac.calls} == {"app"}
    assert mac.ran("git fetch") == ["git fetch --quiet origin main"]
    assert mac.ran("git log")[0].endswith(f"{OLD}..origin/main")


async def test_a_copy_that_has_all_of_main_has_nothing_newer(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    mac.newer = []
    version = await installed(mac, log, tmp_path).version()
    assert version.newer == []


async def test_github_is_asked_again_only_after_a_while(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.version()
    mac.now += timedelta(minutes=9)
    await service.version()
    assert len(mac.ran("git fetch")) == 1
    mac.now += timedelta(minutes=2)
    await service.version()
    assert len(mac.ran("git fetch")) == 2


async def test_when_github_cannot_be_reached_it_keeps_what_it_knew(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.version()
    mac.offline = True
    mac.now += timedelta(minutes=11)
    version = await service.version()
    assert [change.sha for change in version.newer] == [NEW, MIDDLE]


async def test_a_title_that_cannot_be_read_does_not_hide_the_others(
    log: ActionLog, tmp_path: Path
) -> None:
    # Titles are written by agents: whatever one holds, it is text and nothing else.
    mac = Mac()
    mac.newer = [(NEW, "odd \x1f title\twith <b>marks</b>"), (MIDDLE, "")]
    version = await installed(mac, log, tmp_path).version()
    assert [change.sha for change in version.newer] == [NEW, MIDDLE]
    assert version.newer[0].title == "odd \x1f title\twith <b>marks</b>"


async def test_updating_brings_the_version_the_owner_saw_then_restarts(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.version()
    mac.calls.clear()
    started = await service.update(NEW)
    assert started.update is not None
    assert started.update.state == "running"
    await settled(service)
    steps = [call for call in mac.calls if not call[0].startswith(("git fetch", "git log"))]
    assert steps == [
        (f"git checkout --quiet --detach {NEW}", "app"),
        ("uv sync --frozen --no-dev", "backend"),
        ("npm ci --no-audit --no-fund", "frontend"),
        ("npm run build", "frontend"),
        (".venv/bin/python -c import naia.api.main", "backend"),
    ]
    assert mac.restarts == 1
    written = log.latest("update", "naia", 0)
    assert written is not None
    assert (written.code, written.outcome, written.detail["from"]) == (NEW, "done", OLD)


async def test_the_owner_can_stop_at_a_version_that_is_not_the_newest(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.update(MIDDLE)
    await settled(service)
    assert mac.head == MIDDLE
    assert mac.restarts == 1


@pytest.mark.parametrize("to", [NOWHERE, OLD])
async def test_a_version_main_does_not_have_since_is_refused(
    log: ActionLog, tmp_path: Path, to: str
) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    with pytest.raises(ActionProblem) as problem:
        await service.update(to)
    assert problem.value.status == 409
    assert mac.ran("git checkout") == []
    assert mac.restarts == 0
    assert log.latest("update", "naia", 0) is None


async def test_it_looks_at_main_again_before_it_updates(log: ActionLog, tmp_path: Path) -> None:
    # What the owner saw may be minutes old: the version he chose must still be on `main`.
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.version()
    mac.newer = [(NOWHERE, "main was rewritten")]
    with pytest.raises(ActionProblem):
        await service.update(NEW)
    assert len(mac.ran("git fetch")) == 2
    assert mac.ran("git checkout") == []


async def test_while_it_updates_it_says_so_and_takes_no_second_update(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    gate = mac.gate = asyncio.Event()
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await asyncio.sleep(0)
    version = await service.version()
    assert version.update is not None
    assert (version.update.state, version.update.to) == ("running", NEW)
    with pytest.raises(ActionProblem) as problem:
        await service.update(NEW)
    assert problem.value.status == 409
    assert mac.restarts == 0
    gate.set()
    await settled(service)
    assert mac.restarts == 1
    assert len(mac.ran("git checkout")) == 1


async def test_a_step_that_fails_goes_back_and_does_not_restart(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    mac.broken, mac.broken_at = {"npm ci"}, NEW
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await settled(service)
    assert mac.restarts == 0
    # Back at the commit it had, with that commit's packages and visor.
    assert mac.head == OLD
    assert mac.ran("git checkout") == [
        f"git checkout --quiet --detach {NEW}",
        f"git checkout --quiet --detach {OLD}",
    ]
    assert len(mac.ran("uv sync")) == 2
    version = await service.version()
    assert version.update is not None
    assert version.update.state == "failed"
    assert version.update.to == NEW
    assert (version.update.ended, version.update.step) == ("went_back", "visor packages")
    assert "npm said no" in version.update.output
    written = log.latest("update", "naia", 0)
    assert written is not None
    assert written.outcome == "failed"


async def test_when_going_back_fails_too_it_says_so(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    mac.broken = {"npm run build"}
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await settled(service)
    assert mac.restarts == 0
    version = await service.version()
    assert version.update is not None
    assert version.update.state == "failed"
    assert (version.update.ended, version.update.step) == ("stuck", "visor build")


async def test_a_failed_update_can_be_tried_again(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    mac.broken = {"npm ci"}
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await settled(service)
    mac.broken = set()
    await service.update(NEW)
    await settled(service)
    assert mac.restarts == 1
    assert mac.head == NEW


async def test_an_update_that_was_cut_short_shows_as_failed(log: ActionLog, tmp_path: Path) -> None:
    # NaIA stopped in the middle (the Mac was shut down): the row stays `started`.
    log.start("update", "naia", 0, NEW, START)
    mac = Mac()
    version = await installed(mac, log, tmp_path).version()
    assert version.update is not None
    assert (version.update.state, version.update.ended) == ("failed", "cut_short")
    assert version.update.to == NEW


async def test_an_update_cut_short_after_the_new_code_arrived_can_be_finished(
    log: ActionLog, tmp_path: Path
) -> None:
    # The checkout already stands on the new commit, with its packages or its visor not ready:
    # nothing is newer, and still the copy is not whole.
    log.start("update", "naia", 0, NEW, START)
    mac = Mac()
    mac.head = NEW
    mac.newer = []
    service = installed(mac, log, tmp_path)
    version = await service.version()
    assert version.update is not None
    assert (version.update.state, version.update.to) == ("failed", NEW)
    await service.update(NEW)
    await settled(service)
    assert mac.ran("npm run build") == ["npm run build"]
    assert mac.restarts == 1
    assert (await service.version()).update is None


async def test_a_failed_update_is_forgotten_once_that_version_runs(
    log: ActionLog, tmp_path: Path
) -> None:
    # The owner ran `make install` after it failed: the copy now is the version it wanted.
    action = log.start("update", "naia", 0, NEW, START)
    log.finish(action, "failed", {"from": OLD, "step": "the visor", "back": "yes"}, START)
    mac = Mac()
    mac.head = NEW
    mac.newer = []
    version = await installed(mac, log, tmp_path).version()
    assert version.update is None


async def test_the_commit_that_runs_is_the_one_it_started_at(
    log: ActionLog, tmp_path: Path
) -> None:
    # After the checkout and before the restart, the old code is still what answers.
    mac = Mac()
    gate = mac.gate = asyncio.Event()
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await asyncio.sleep(0)
    assert (await service.version()).commit == OLD
    gate.set()
    await settled(service)


async def test_a_line_git_did_not_write_as_a_commit_is_left_out(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    real = mac.run

    async def run(args: list[str], cwd: Path) -> str:
        listed = await real(args, cwd)
        if args[:2] == ["git", "log"]:
            return f"warning: something git printed\n{listed}{MIDDLE}\x1fno date\x1fyesterday\n"
        return listed

    service = VersionService(
        tmp_path / "app", log=log, run=run, clock=mac.clock, restart=mac.restart
    )
    version = await service.version()
    assert [change.sha for change in version.newer] == [NEW, MIDDLE]


async def test_a_version_that_would_not_start_is_never_started(
    log: ActionLog, tmp_path: Path
) -> None:
    # It builds, and its code does not load: restarting on it would leave no NaIA to go back from.
    mac = Mac()
    mac.broken, mac.broken_at = {".venv/bin/python -c"}, NEW
    service = installed(mac, log, tmp_path)
    await service.update(NEW)
    await settled(service)
    assert mac.restarts == 0
    assert mac.head == OLD
    version = await service.version()
    assert version.update is not None
    assert (version.update.ended, version.update.step) == ("went_back", "start check")


async def test_without_an_answer_from_github_nothing_is_updated(
    log: ActionLog, tmp_path: Path
) -> None:
    # What NaIA knew may be stale: main could have dropped that commit since.
    mac = Mac()
    service = installed(mac, log, tmp_path)
    await service.version()
    mac.offline = True
    with pytest.raises(ActionProblem) as problem:
        await service.update(NEW)
    assert problem.value.status == 409
    assert "GitHub" in problem.value.message
    assert mac.ran("git checkout") == []
    assert log.latest("update", "naia", 0) is None


async def test_a_step_that_breaks_in_an_unforeseen_way_still_goes_back(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    real = mac.run

    async def run(args: list[str], cwd: Path) -> str:
        if args[:2] == ["npm", "ci"] and mac.head == NEW:
            raise RuntimeError("the disk is full")
        return await real(args, cwd)

    service = VersionService(
        tmp_path / "app", log=log, run=run, clock=mac.clock, restart=mac.restart
    )
    await service.update(NEW)
    await settled(service)
    assert mac.restarts == 0
    assert mac.head == OLD
    version = await service.version()
    assert version.update is not None
    assert version.update.ended == "went_back"
    assert "the disk is full" in version.update.output


async def test_a_failed_update_to_a_commit_main_left_behind_is_forgotten(
    log: ActionLog, tmp_path: Path
) -> None:
    # It failed on NEW; the owner then ran `make install`, and the copy is past it.
    action = log.start("update", "naia", 0, NEW, START)
    log.finish(action, "failed", {"from": OLD, "step": "visor build", "back": "no"}, START)
    mac = Mac()
    mac.head = NOWHERE
    mac.newer = []
    version = await installed(mac, log, tmp_path).version()
    assert version.update is None


async def test_a_failed_update_stays_in_sight_while_its_commit_is_still_ahead(
    log: ActionLog, tmp_path: Path
) -> None:
    action = log.start("update", "naia", 0, MIDDLE, START)
    log.finish(action, "failed", {"from": OLD, "step": "visor build", "back": "yes"}, START)
    version = await installed(Mac(), log, tmp_path).version()
    assert version.update is not None
    assert version.update.to == MIDDLE


async def test_a_copy_that_git_cannot_read_says_nothing_and_updates_nothing(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    mac.broken = {"git rev-parse"}
    service = installed(mac, log, tmp_path)
    version = await service.version()
    assert (version.installed, version.commit, version.newer) == (True, None, [])
    with pytest.raises(ActionProblem) as problem:
        await service.update(NEW)
    assert problem.value.status == 409


async def test_each_start_of_naia_has_its_own_mark(log: ActionLog, tmp_path: Path) -> None:
    # The visor loads again when the mark changes: after a restart, even on the same commit.
    first = await installed(Mac(), log, tmp_path).version()
    second = await installed(Mac(), log, tmp_path).version()
    assert first.start
    assert first.start != second.start
    working = VersionService(None, log=log)
    assert (await working.version()).start is None


# The commands themselves, run for real: the shell stands in for git, uv and npm.


async def test_a_command_runs_where_it_is_told_and_returns_what_it_printed(
    tmp_path: Path,
) -> None:
    (tmp_path / "here.txt").write_text("")
    assert await run_command(["sh", "-c", "ls"], tmp_path) == "here.txt\n"


async def test_a_command_that_fails_carries_everything_it_printed(tmp_path: Path) -> None:
    with pytest.raises(CommandProblem) as problem:
        await run_command(["sh", "-c", "echo out; echo wrong >&2; exit 3"], tmp_path)
    assert problem.value.command == "sh"
    assert "out" in problem.value.output
    assert "wrong" in problem.value.output


async def test_a_tool_that_is_not_installed_is_a_problem_not_a_crash(tmp_path: Path) -> None:
    with pytest.raises(CommandProblem) as problem:
        await run_command(["no-such-tool-of-naia"], tmp_path)
    assert "no-such-tool-of-naia" in problem.value.output


async def test_a_step_that_takes_too_long_is_stopped_with_everything_it_started(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("naia.version.STEP_TIMEOUT", 0.3)
    mark = tmp_path / "still-running"
    # The shell starts a child that would write the mark later, as npm starts its own.
    script = f"(sleep 1; touch {mark}) & sleep 5"
    with pytest.raises(CommandProblem):
        await run_command(["sh", "-c", script], tmp_path)
    await asyncio.sleep(1.2)
    assert not mark.exists()


async def test_a_command_never_waits_for_someone_to_type(tmp_path: Path) -> None:
    # An update runs with nobody at a terminal: a tool that asks a question gets no input.
    assert await run_command(["sh", "-c", 'read answer; echo "got:$answer"'], tmp_path) == "got:\n"


# The routes.


def app_with(service: VersionService) -> FastAPI:
    app = create_app()
    app.dependency_overrides[get_version_service] = lambda: service
    return app


def http(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def owner(client: httpx.AsyncClient) -> dict[str, str]:
    token = (await client.get("/api/session")).json()["token"]
    return {"X-NaIA-Token": token, "Origin": VISOR}


async def test_the_route_says_a_working_copy_is_not_installed() -> None:
    async with http(create_app()) as client:
        response = await client.get("/api/version")
    assert response.status_code == 200
    assert response.json() == {
        "installed": False,
        "commit": None,
        "start": None,
        "newer": [],
        "update": None,
        "auto": False,
    }


async def test_the_route_shows_what_is_newer(log: ActionLog, tmp_path: Path) -> None:
    service = installed(Mac(), log, tmp_path)
    async with http(app_with(service)) as client:
        body = (await client.get("/api/version")).json()
    assert body["commit"] == OLD
    assert [change["sha"] for change in body["newer"]] == [NEW, MIDDLE]


async def test_the_route_updates_for_the_owner(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    async with http(app_with(service)) as client:
        response = await client.post("/api/update", json={"to": NEW}, headers=await owner(client))
        await settled(service)
    assert response.status_code == 202
    assert response.json()["update"]["state"] == "running"
    assert mac.restarts == 1


@pytest.mark.parametrize("headers", [{}, {"Origin": VISOR}, {"X-NaIA-Token": "guessed"}])
async def test_the_route_updates_nothing_for_anyone_else(
    log: ActionLog, tmp_path: Path, headers: dict[str, str]
) -> None:
    mac = Mac()
    async with http(app_with(installed(mac, log, tmp_path))) as client:
        response = await client.post("/api/update", json={"to": NEW}, headers=headers)
    assert response.status_code == 403
    assert mac.calls == []


async def test_the_route_updates_nothing_for_another_site(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    async with http(app_with(installed(mac, log, tmp_path))) as client:
        headers = {**await owner(client), "Origin": "http://localhost:3000"}
        response = await client.post("/api/update", json={"to": NEW}, headers=headers)
    assert response.status_code == 403
    assert mac.ran("git checkout") == []


async def test_the_route_says_why_it_did_not_update(log: ActionLog, tmp_path: Path) -> None:
    async with http(app_with(installed(Mac(), log, tmp_path))) as client:
        response = await client.post(
            "/api/update", json={"to": NOWHERE}, headers=await owner(client)
        )
    assert response.status_code == 409
    assert "main" in response.json()["detail"]


@pytest.mark.parametrize("to", ["main", "origin/main; rm -rf ~", NEW[:12], ""])
async def test_the_route_takes_a_whole_commit_and_nothing_else(
    log: ActionLog, tmp_path: Path, to: str
) -> None:
    mac = Mac()
    async with http(app_with(installed(mac, log, tmp_path))) as client:
        response = await client.post("/api/update", json={"to": to}, headers=await owner(client))
    assert response.status_code == 422
    assert mac.calls == []


# Keeping up by itself: the owner chose on 2026-12-15 that his NaIA brings main as it lands.


async def test_it_brings_the_newest_version_of_main_by_itself(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path, auto=True)
    assert (await service.version()).auto is True
    assert await service.catch_up() == NEW
    await settled(service)
    assert mac.head == NEW
    assert mac.restarts == 1
    written = log.latest("update", "naia", 0)
    assert written is not None
    assert (written.code, written.outcome) == (NEW, "done")


async def test_without_auto_it_waits_for_the_owner(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    service = installed(mac, log, tmp_path)
    assert (await service.version()).auto is False
    assert await service.catch_up() is None
    assert mac.ran("git checkout") == []


async def test_a_working_copy_never_catches_up(log: ActionLog) -> None:
    mac = Mac()
    service = VersionService(
        None, log=log, run=mac.run, clock=mac.clock, restart=mac.restart, auto=True
    )
    assert await service.catch_up() is None
    assert (await service.version()).auto is False
    assert mac.calls == []


async def test_nothing_newer_is_nothing_to_do(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    mac.newer = []
    assert await installed(mac, log, tmp_path, auto=True).catch_up() is None
    assert mac.ran("git checkout") == []


async def test_a_version_that_failed_is_not_tried_again_by_itself(
    log: ActionLog, tmp_path: Path
) -> None:
    mac = Mac()
    mac.broken = {"npm ci"}
    service = installed(mac, log, tmp_path, auto=True)
    assert await service.catch_up() == NEW
    await settled(service)
    mac.broken = set()
    mac.now += timedelta(minutes=11)
    assert await service.catch_up() is None
    assert mac.head == OLD
    # A newer commit on main (a fix, perhaps) is tried.
    mac.newer = [(NOWHERE, "🐛 Fix the build"), *mac.newer]
    mac.now += timedelta(minutes=11)
    assert await service.catch_up() == NOWHERE
    await settled(service)
    assert mac.head == NOWHERE


async def test_an_update_cut_short_is_left_to_the_owner(log: ActionLog, tmp_path: Path) -> None:
    log.start("update", "naia", 0, NEW, START)
    mac = Mac()
    assert await installed(mac, log, tmp_path, auto=True).catch_up() is None
    assert mac.ran("git checkout") == []


async def test_it_waits_while_naia_is_doing_something_for_the_owner(
    log: ActionLog, tmp_path: Path
) -> None:
    # A restart in the middle of an approval would leave it in doubt.
    log.start("approve", "o/r", 7, "abc", START)
    mac = Mac()
    service = installed(mac, log, tmp_path, auto=True)
    assert await service.catch_up() is None
    # An action that was cut short long ago is not one in progress.
    mac.now += timedelta(minutes=30)
    assert await service.catch_up() == NEW


async def test_it_does_not_start_a_second_update(log: ActionLog, tmp_path: Path) -> None:
    mac = Mac()
    mac.gate = asyncio.Event()
    service = installed(mac, log, tmp_path, auto=True)
    assert await service.catch_up() == NEW
    assert await service.catch_up() is None
    mac.gate.set()
    await settled(service)
    assert mac.ran("git checkout") == [f"git checkout --quiet --detach {NEW}"]


async def test_it_keeps_looking_for_as_long_as_naia_runs(
    log: ActionLog, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("naia.version.CHECK_EVERY", timedelta(0))
    mac = Mac()
    restarted = asyncio.Event()

    def restart() -> None:
        mac.restart()
        restarted.set()

    service = VersionService(
        tmp_path / "app", log=log, run=mac.run, clock=mac.clock, restart=restart, auto=True
    )
    keeping = asyncio.create_task(service.keep_up())
    async with asyncio.timeout(5):
        await restarted.wait()
    keeping.cancel()
    with pytest.raises(asyncio.CancelledError):
        await keeping
    assert mac.head == NEW


def test_the_installed_copy_keeps_up_unless_told_not_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from naia.settings import get_settings

    monkeypatch.setenv("NAIA_INSTALL_FOLDER", str(tmp_path / "app"))
    get_settings.cache_clear()
    try:
        assert create_app().state.version.auto is True
        monkeypatch.setenv("NAIA_AUTO_UPDATE", "false")
        get_settings.cache_clear()
        assert create_app().state.version.auto is False
    finally:
        get_settings.cache_clear()
