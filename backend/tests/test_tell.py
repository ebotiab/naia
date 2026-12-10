"""Telling a Claude cloud session that the owner answered. The CLI is a stand-in: nothing real is sent."""

import datetime as dt
import json
import stat
from pathlib import Path

import pytest

from naia import tell
from naia.actions import ActionLog
from naia.approve import ActionProblem
from naia.projects import ClaudeRoutine, Project
from naia.settings import PREFIX, get_settings
from naia.tell import CliMissing, CliSilent, judge, message, send_to_session, tell_session

NOW = dt.datetime(2026, 12, 10, 10, 0, tzinfo=dt.UTC)
PROJECT = Project(repo="o/r", claude=ClaudeRoutine(keychain="naia-test"))
SESSION = "cse_015MWtKFqZhGTp9C5jVV6J3M"
OK = json.dumps({"ok": True, "session_id": SESSION, "url": "https://claude.ai/code/session_01"})
EXPIRED = json.dumps(
    {
        "ok": False,
        "session_id": SESSION,
        "error": "Session expired. Please run /login to sign in again.",
    }
)


class Cli:
    """Stands in for the `claude` command: it records what it was asked to send."""

    def __init__(self, prints: str = OK, raises: Exception | None = None) -> None:
        self.sent: list[tuple[str, str]] = []
        self.prints = prints
        self.raises = raises

    async def send(self, session: str, text: str) -> str:
        self.sent.append((session, text))
        if self.raises is not None:
            raise self.raises
        return self.prints


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> dt.datetime:
        return self.now


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


async def told(cli: Cli, log: ActionLog, clock: Clock | None = None, session: str | None = SESSION):
    return await tell_session(
        PROJECT, 7, 41, 42, session, send=cli.send, log=log, clock=clock or Clock()
    )


def test_the_message_names_the_issue_and_the_comment_and_carries_nobodys_words() -> None:
    assert message(7, 42) == (
        "The owner answered your question on issue #7, in comment 42. "
        "Follow the ask-the-owner skill: check that the comment is his, then go on."
    )


def test_a_plans_session_is_sent_to_the_skill_that_says_what_an_answer_to_a_plan_means() -> None:
    assert message(7, 42, "plan") == (
        "The owner answered your plan on issue #7, in comment 42. "
        "Follow the propose-a-plan skill, step 3: check that the comment is his, "
        "and build only if he approved."
    )
    assert message(7, 42, "question") == message(7, 42)


async def test_a_plans_session_gets_the_plan_message(log: ActionLog) -> None:
    cli = Cli()
    await tell_session(
        PROJECT, 7, 41, 42, SESSION, kind="plan", send=cli.send, log=log, clock=Clock()
    )
    assert cli.sent == [(SESSION, message(7, 42, "plan"))]


@pytest.mark.parametrize(
    ("printed", "outcome"),
    [
        (OK, "delivered"),
        (EXPIRED, "login"),
        ('{"ok": false, "error": "Please sign in again"}', "login"),
        ('{"ok": false, "error": "Session not found: cse_x"}', "gone"),
        (
            '{"ok": false, "error": "cloud session cse_x is archived and cannot accept new messages"}',
            "gone",
        ),
        ('{"ok": false, "error": "Rate limited"}', "refused"),
        ('{"ok": false}', "refused"),
        ('{"ok": "yes"}', "unknown"),
        ("", "unknown"),
        ("Sent to cloud session.", "unknown"),
        ("[1]", "unknown"),
        ("null", "unknown"),
    ],
)
def test_what_the_cli_printed_decides_the_outcome(printed: str, outcome: str) -> None:
    assert judge(printed)[0] == outcome


def test_the_clis_error_is_kept_short() -> None:
    _, error = judge(json.dumps({"ok": False, "error": "x" * 500}))
    assert len(error) == 200


async def test_it_sends_the_message_to_the_session_that_asked(log: ActionLog) -> None:
    cli = Cli()
    result = await told(cli, log)
    assert cli.sent == [(SESSION, message(7, 42))]
    assert (result.at, result.outcome) == (NOW, "delivered")
    action = log.latest("tell", "o/r", 7)
    assert action is not None
    assert (action.code, action.outcome, action.detail) == ("41", "done", {"told": "delivered"})


async def test_an_expired_login_is_said_and_written_down(log: ActionLog) -> None:
    result = await told(Cli(prints=EXPIRED), log)
    assert result.outcome == "login"
    action = log.latest("tell", "o/r", 7)
    assert action is not None
    assert action.outcome == "failed"
    assert action.detail == {
        "told": "login",
        "error": "Session expired. Please run /login to sign in again.",
    }


async def test_without_a_session_in_the_question_the_launch_in_the_record_is_used(
    log: ActionLog,
) -> None:
    launch = log.start("launch", "o/r", 7, "9f2c11aa", NOW - dt.timedelta(hours=2))
    log.finish(launch, "done", {"session_id": "cse_01AbCdEfGh"}, NOW - dt.timedelta(hours=2))
    cli = Cli()
    result = await told(cli, log, session=None)
    assert cli.sent == [("cse_01AbCdEfGh", message(7, 42))]
    assert result.outcome == "delivered"


@pytest.mark.parametrize("recorded", [None, "", "make it blue", "--model opus", "cse_01"])
async def test_with_no_session_it_can_name_nothing_is_sent(
    log: ActionLog, recorded: str | None
) -> None:
    if recorded is not None:
        launch = log.start("launch", "o/r", 7, "9f2c11aa", NOW)
        log.finish(launch, "done", {"session_id": recorded}, NOW)
    cli = Cli()
    result = await told(cli, log, session=None)
    assert cli.sent == []
    assert result.outcome == "no_session"
    action = log.latest("tell", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail) == ("failed", {"told": "no_session"})


async def test_a_launch_that_did_not_finish_names_no_session(log: ActionLog) -> None:
    launch = log.start("launch", "o/r", 7, "9f2c11aa", NOW)
    log.finish(launch, "unknown", {"session_id": "cse_01AbCdEfGh"}, NOW)
    cli = Cli()
    assert (await told(cli, log, session=None)).outcome == "no_session"
    assert cli.sent == []


async def test_a_session_that_is_not_an_id_is_never_sent(log: ActionLog) -> None:
    cli = Cli()
    result = await told(cli, log, session="make the heading blue")
    assert cli.sent == []
    assert result.outcome == "no_session"


@pytest.mark.parametrize(
    ("raised", "outcome", "row"),
    [
        (CliMissing(), "no_cli", "failed"),
        (CliSilent(), "unknown", "unknown"),
        (RuntimeError("boom"), "unknown", "unknown"),
    ],
)
async def test_a_cli_that_cannot_answer_leaves_no_line_half_written(
    log: ActionLog, raised: Exception, outcome: str, row: str
) -> None:
    result = await told(Cli(raises=raised), log)
    assert result.outcome == outcome
    action = log.latest("tell", "o/r", 7)
    assert action is not None
    assert (action.outcome, action.detail["told"]) == (row, outcome)


async def test_a_second_press_within_a_minute_sends_nothing(log: ActionLog) -> None:
    cli, clock = Cli(), Clock()
    await told(cli, log, clock)
    clock.now += dt.timedelta(seconds=30)
    with pytest.raises(ActionProblem, match="a moment ago") as problem:
        await told(cli, log, clock)
    assert problem.value.status == 409
    assert len(cli.sent) == 1
    clock.now += dt.timedelta(seconds=31)
    await told(cli, log, clock)
    assert len(cli.sent) == 2


async def test_another_question_of_the_same_task_is_not_the_same_press(log: ActionLog) -> None:
    cli, clock = Cli(), Clock()
    await told(cli, log, clock)
    clock.now += dt.timedelta(seconds=10)
    await tell_session(PROJECT, 7, 45, 46, SESSION, send=cli.send, log=log, clock=clock)
    assert [text for _, text in cli.sent] == [message(7, 42), message(7, 46)]


async def test_after_a_send_that_failed_he_can_try_again_at_once(log: ActionLog) -> None:
    cli, clock = Cli(prints=EXPIRED), Clock()
    await told(cli, log, clock)
    clock.now += dt.timedelta(seconds=5)
    cli.prints = OK
    assert (await told(cli, log, clock)).outcome == "delivered"


# The real sender, against a script that stands in for `claude`.


@pytest.fixture
def fake_claude(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `claude` that prints what it was given: its arguments, its folder and its input."""
    script = tmp_path / "bin" / "claude"
    script.parent.mkdir()
    script.write_text(
        "#!/bin/sh\n"
        'printf \'{"ok": true, "args": "%s", "cwd": "%s", "stdin": "%s"}\' "$*" "$(pwd -P)" "$(cat)"\n'
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv(f"{PREFIX}CLAUDE_CLI", str(script))
    get_settings.cache_clear()
    return script


def behaves(script: Path, lines: str) -> None:
    """Make the stand-in `claude` do something else."""
    script.write_text(f"#!/bin/sh\n{lines}\n")


async def test_the_real_sender_runs_claude_in_its_own_empty_folder(fake_claude: Path) -> None:
    printed = json.loads(await send_to_session(SESSION, "Hello there"))
    assert printed["args"] == f"--safe-mode -p Hello there --cloud {SESSION} --output-format json"
    folder = get_settings().tell_folder.expanduser().resolve()
    assert Path(printed["cwd"]) == folder
    assert list(folder.iterdir()) == []
    # Nothing can reach it on its input: a piped line would be sent as a message too.
    assert printed["stdin"] == ""


async def test_an_exit_code_with_an_answer_is_still_an_answer(fake_claude: Path) -> None:
    behaves(fake_claude, f"echo '{EXPIRED}'\nexit 1")
    assert judge(await send_to_session(SESSION, "Hello"))[0] == "login"


async def test_without_claude_on_this_mac_it_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(f"{PREFIX}CLAUDE_CLI", str(tmp_path / "nowhere" / "claude"))
    get_settings.cache_clear()
    with pytest.raises(CliMissing):
        await send_to_session(SESSION, "Hello")


async def test_with_no_setting_it_looks_on_the_path_and_then_in_the_usual_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(tell, "USUAL_PLACE", tmp_path / "missing" / "claude")
    with pytest.raises(CliMissing):
        await send_to_session(SESSION, "Hello")


@pytest.mark.parametrize("where", ["path", "usual"])
async def test_with_no_setting_claude_is_found_on_the_path_or_in_the_usual_place(
    fake_claude: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, where: str
) -> None:
    monkeypatch.delenv(f"{PREFIX}CLAUDE_CLI")
    get_settings.cache_clear()
    monkeypatch.setenv(
        "PATH", f"{fake_claude.parent}:/bin:/usr/bin" if where == "path" else "/bin:/usr/bin"
    )
    monkeypatch.setattr(
        tell, "USUAL_PLACE", fake_claude if where == "usual" else tmp_path / "missing" / "claude"
    )
    assert json.loads(await send_to_session(SESSION, "Hello"))["ok"] is True


async def test_a_claude_that_does_not_answer_is_stopped(
    fake_claude: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    behaves(fake_claude, "exec sleep 30")
    monkeypatch.setattr(tell, "TIMEOUT", 0.2)
    with pytest.raises(CliSilent):
        await send_to_session(SESSION, "Hello")


@pytest.mark.parametrize("session", ["make it blue", "--model", "", f"{SESSION} extra"])
async def test_the_real_sender_refuses_anything_that_is_not_a_session_id(
    fake_claude: Path, session: str
) -> None:
    with pytest.raises(ValueError, match="session"):
        await send_to_session(session, "Hello")
