"""Which NaIA runs on this Mac, what `main` has since, and bringing it on the owner's click.

Only the copy that `make install` keeps running has a version to speak of (`install_folder` in
settings.py): a git checkout of `main`, apart from every working copy. NaIA looks at its `origin`
now and then and tells the visor which commits are newer.

It brings them by itself (`catch_up`, every few minutes), as the owner chose on 2026-12-15:
everything on `main` passed the checks, the reviewer and, for what he sees on screen, his own
approval. It does so only when `auto_update` is on (settings.py), never twice for a commit
whose update failed or was cut short (that one is his to look at), and never while NaIA is in
the middle of something it does for him. He can still press Update himself, at the commit he
was shown.

An update is written in the record before it starts and after it ends (actions.py), like an
approval. It changes the checkout, installs that commit's packages and builds its visor, and only
then asks to be started again. A step that fails puts the copy back as it was, when that can be
done: the visor says which of the two happened.
"""

import asyncio
import contextlib
import os
import secrets
import signal
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

import logfire
from pydantic import BaseModel

from .actions import ActionLog
from .approve import ActionProblem

#: A command, and the folder it runs in. It returns what the command printed.
Run = Callable[[list[str], Path], Awaitable[str]]

#: Seconds one step of an update gets: installing packages on a slow connection takes minutes.
STEP_TIMEOUT = 600.0
#: How often NaIA asks its origin whether `main` moved.
CHECK_EVERY = timedelta(minutes=10)
#: The most commits the visor is told about; the newest come first.
MOST = 20
#: What an update is written under in the record: it belongs to no project.
RECORD = ("update", "naia", 0)
#: An action of NaIA's older than this that never finished was cut short; a younger one may be
#: on its way, and restarting NaIA under it would leave it in doubt.
IN_FLIGHT = timedelta(minutes=10)
#: How much of a failed step's output is kept for "Details".
KEPT_OUTPUT = 2000

_SEPARATOR = "\x1f"


class CommandProblem(Exception):
    """A command of an update did not work. `output` is what it printed."""

    def __init__(self, command: str, output: str) -> None:
        super().__init__(f"{command} failed")
        self.command = command
        self.output = output


class Change(BaseModel):
    """One commit of `main` that the running copy does not have."""

    sha: str
    #: The commit's first line. An agent wrote it: text to show, nothing else.
    title: str
    at: datetime


class Update(BaseModel):
    """The update that is running, or the last one if it did not finish."""

    state: Literal["running", "failed"]
    #: The commit it was bringing.
    to: str
    #: How a failed one ended, which the visor says in the owner's language: NaIA stopped in the
    #: middle (`cut_short`), a step failed and the copy is as it was (`went_back`), or a step
    #: failed and it could not be put back (`stuck`). None while it runs.
    ended: Literal["cut_short", "went_back", "stuck"] | None
    #: The step that failed and what it printed, for "Details".
    step: str
    output: str
    at: datetime


class Version(BaseModel):
    #: False for a working copy (`make dev`): nothing else is filled, and it never updates.
    installed: bool
    #: The commit this start of NaIA runs.
    commit: str | None = None
    #: A mark of this start of NaIA. When it changes, NaIA started again, and the visor on screen
    #: may belong to the version before: it loads again.
    start: str | None = None
    #: What `main` has since, newest first.
    newer: list[Change] = []
    update: Update | None = None
    #: NaIA brings what `main` has by itself, in a few minutes (`catch_up`).
    auto: bool = False


async def run_command(args: list[str], cwd: Path) -> str:
    """Run a command of an update in `cwd`; a CommandProblem carries what it printed."""
    try:
        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            # Its own group: a step that is stopped takes what it started with it (npm's children).
            start_new_session=True,
        )
    except OSError as error:
        raise CommandProblem(args[0], f"{args[0]}: {error.strerror or error}") from error
    try:
        async with asyncio.timeout(STEP_TIMEOUT):
            output, _ = await process.communicate()
    except TimeoutError as error:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        await process.wait()
        raise CommandProblem(args[0], f"No answer in {STEP_TIMEOUT:g} seconds.") from error
    printed = output.decode(errors="replace")
    if process.returncode != 0:
        raise CommandProblem(args[0], printed)
    return printed


def restart_self() -> None:
    """Ask this process to stop. What keeps NaIA running (launchd) starts it again, on the new code."""
    os.kill(os.getpid(), signal.SIGTERM)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _steps(folder: Path, commit: str) -> list[tuple[str, list[str], Path]]:
    """What makes the copy in `folder` be `commit`: its code, its packages, its built visor."""
    return [
        ("code", ["git", "checkout", "--quiet", "--detach", commit], folder),
        ("API packages", ["uv", "sync", "--frozen", "--no-dev"], folder / "backend"),
        ("visor packages", ["npm", "ci", "--no-audit", "--no-fund"], folder / "frontend"),
        ("visor build", ["npm", "run", "build"], folder / "frontend"),
        # Last: the code must at least load. Restarting on code that does not would leave no NaIA
        # to say so, and none to go back from.
        ("start check", [".venv/bin/python", "-c", "import naia.api.main"], folder / "backend"),
    ]


class VersionService:
    """The installed copy's version. With no folder it is a working copy and answers so."""

    def __init__(
        self,
        folder: Path | None,
        *,
        log: ActionLog,
        run: Run = run_command,
        clock: Callable[[], datetime] = _utc_now,
        restart: Callable[[], None] = restart_self,
        auto: bool = False,
    ) -> None:
        self._folder = folder.expanduser() if folder is not None else None
        self._auto = auto and folder is not None
        self._log = log
        self._run = run
        self._clock = clock
        self._restart = restart
        self._commit: str | None = None
        self._newer: list[Change] = []
        self._looked: datetime | None = None
        self._starting = asyncio.Lock()
        self._start = secrets.token_hex(4)
        #: The update that is running; tests wait for it.
        self.working: asyncio.Task[None] | None = None

    @property
    def auto(self) -> bool:
        """Whether this copy brings what `main` has by itself."""
        return self._auto

    async def version(self) -> Version:
        folder = self._folder
        if folder is None:
            return Version(installed=False)
        try:
            commit = await self._running_commit(folder)
        except CommandProblem:
            # git cannot read the copy: nothing true can be said about it, and nothing is offered.
            return Version(installed=True, start=self._start)
        await self._look(folder, commit)
        return Version(
            installed=True,
            commit=commit,
            start=self._start,
            newer=self._newer,
            update=self._last_update(commit),
            auto=self._auto,
        )

    async def catch_up(self) -> str | None:
        """Start bringing the newest commit of `main` when nothing stops it; that commit, or None.

        It asks GitHub no more often than the visor does (CHECK_EVERY).
        """
        if not self._auto or self._busy():
            return None
        version = await self.version()
        if not version.newer:
            return None
        newest = version.newer[0].sha
        if version.update is not None and version.update.to == newest:
            # It failed, or was cut short, on this very commit: the owner looks at that one. A
            # newer commit (a fix, perhaps) is tried.
            return None
        if self._log.unfinished_since(self._clock() - IN_FLIGHT):
            return None
        try:
            await self.update(newest)
        except ActionProblem as problem:
            logfire.info("NaIA did not update itself: {why}", why=problem.message, to=newest)
            return None
        return newest

    async def keep_up(self) -> None:
        """Run `catch_up` every few minutes for as long as NaIA runs."""
        while True:
            await asyncio.sleep(CHECK_EVERY.total_seconds())
            try:
                await self.catch_up()
            except Exception:
                logfire.exception("NaIA could not look for a newer version")

    async def update(self, to: str) -> Version:
        """Start bringing `to`, a commit the owner was shown; a 409 says why not."""
        folder = self._folder
        if folder is None:
            raise ActionProblem(
                409, "This NaIA runs from a working copy: it is updated with git, not from here."
            )
        async with self._starting:
            if self._busy():
                raise ActionProblem(409, "NaIA is already updating.")
            try:
                commit = await self._running_commit(folder)
            except CommandProblem as problem:
                raise ActionProblem(
                    409, "NaIA cannot read its own copy with git. Run `make install` again."
                ) from problem
            # What the owner saw may be minutes old: ask `main` again before acting on it.
            if not await self._look(folder, commit, now=True):
                raise ActionProblem(
                    409, "NaIA could not ask GitHub what main has now. Try again in a moment."
                )
            if to not in {change.sha for change in self._newer} | self._unfinished(commit):
                raise ActionProblem(
                    409, "That version is not what main has now. Look again and update from there."
                )
            action = self._log.start(*RECORD, to, self._clock())
            self.working = asyncio.create_task(self._bring(folder, action, commit, to))
        return await self.version()

    def _busy(self) -> bool:
        return self.working is not None and not self.working.done()

    def _unfinished(self, commit: str) -> set[str]:
        """The running commit, when an update to it was cut short: it may be finished again.

        NaIA stopped after the new code arrived and before its packages or its visor were ready.
        Nothing is newer than that commit, and still the copy is not whole.
        """
        action = self._log.latest(*RECORD)
        cut_short = action is not None and action.outcome == "started" and action.code == commit
        return {commit} if cut_short else set()

    async def _running_commit(self, folder: Path) -> str:
        # Read once: after an update's checkout and until the restart, the old code still answers.
        if self._commit is None:
            self._commit = (await self._run(["git", "rev-parse", "HEAD"], folder)).strip()
        return self._commit

    async def _look(self, folder: Path, commit: str, *, now: bool = False) -> bool:
        """Ask the origin for `main` if it was not asked lately, and keep what it has since.

        False when it was asked and did not answer: what is kept is then what was known before.
        """
        at = self._clock()
        if not now and self._looked is not None and at - self._looked < CHECK_EVERY:
            return True
        self._looked = at
        try:
            await self._run(["git", "fetch", "--quiet", "origin", "main"], folder)
            listed = await self._run(
                [
                    "git",
                    "log",
                    "--first-parent",
                    f"--format=%H{_SEPARATOR}%s{_SEPARATOR}%cI",
                    "-n",
                    str(MOST),
                    f"{commit}..origin/main",
                ],
                folder,
            )
        except CommandProblem:
            # No network, or GitHub is down: what was known still stands.
            return False
        self._newer = [change for line in listed.splitlines() if (change := _change(line))]
        return True

    def _last_update(self, commit: str) -> Update | None:
        action = self._log.latest(*RECORD)
        if action is None or action.outcome == "done":
            return None
        if action.outcome == "started" and self._busy():
            return Update(
                state="running",
                to=action.code,
                ended=None,
                step="",
                output="",
                at=action.started_at,
            )
        ended: Literal["cut_short", "went_back", "stuck"]
        if action.outcome == "started":
            # A row that nobody is working on: NaIA stopped in the middle (the Mac shut down).
            ended = "cut_short"
        elif action.code == commit or action.code not in {change.sha for change in self._newer}:
            # It failed, and since then the copy became that version, or went past it, another
            # way (`make install`): there is nothing left of it to try again.
            return None
        else:
            ended = "went_back" if action.detail.get("back") == "yes" else "stuck"
        return Update(
            state="failed",
            to=action.code,
            ended=ended,
            step=action.detail.get("step", ""),
            output=action.detail.get("output", ""),
            at=action.finished_at or action.started_at,
        )

    async def _bring(self, folder: Path, action: int, commit: str, to: str) -> None:
        """Make the copy be `to`, then ask to be started again; put it back if a step fails."""
        try:
            try:
                await self._make(folder, to)
            except _StepFailed as failed:
                back = await self._put_back(folder, commit)
                detail = {
                    "from": commit,
                    "step": failed.step,
                    "output": failed.output[-KEPT_OUTPUT:],
                    "back": "yes" if back else "no",
                }
                self._log.finish(action, "failed", detail, self._clock())
                return
            self._log.finish(action, "done", {"from": commit}, self._clock())
        except Exception:
            # Nobody awaits this task: an error that only it holds would never be seen. The row
            # stays `started`, which the visor shows as an update that stopped in the middle.
            logfire.exception("update could not be finished", to=to)
            return
        self._restart()

    async def _make(self, folder: Path, commit: str) -> None:
        for step, args, cwd in _steps(folder, commit):
            try:
                await self._run(args, cwd)
            except CommandProblem as problem:
                raise _StepFailed(step, problem.output) from problem
            except Exception as error:
                # Anything else a step can throw (a full disk) is a failed step too.
                raise _StepFailed(step, f"{type(error).__name__}: {error}") from error

    async def _put_back(self, folder: Path, commit: str) -> bool:
        try:
            await self._make(folder, commit)
        except _StepFailed:
            return False
        return True


class _StepFailed(Exception):
    def __init__(self, step: str, output: str) -> None:
        super().__init__(step)
        self.step = step
        self.output = output


def _change(line: str) -> Change | None:
    """One line of `git log` as a change; None for a line that is not one."""
    parts = line.split(_SEPARATOR)
    if len(parts) < 3:
        return None
    sha, *title, at = parts
    try:
        return Change(sha=sha, title=_SEPARATOR.join(title), at=datetime.fromisoformat(at))
    except ValueError:
        return None
